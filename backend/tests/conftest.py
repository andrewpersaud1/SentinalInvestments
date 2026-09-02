"""Test setup: a real (embedded) Postgres instance, migrated with Alembic.

DATABASE_URL is set here, at module import time, BEFORE any `app.*` module
is imported below — app.core.config.get_settings() is @lru_cache'd, so
whichever value is in the environment the first time it's called is what
every subsequent import gets. Getting this ordering wrong is the single
most common way these tests would silently talk to the wrong database.

We use `pgserver` (real Postgres binaries, no Docker needed) rather than
SQLite specifically because the app relies on Postgres-only behavior
(native UUID columns, timezone-aware timestamps) that SQLite doesn't
faithfully emulate — a passing SQLite test here would prove nothing about
whether the app works against what it actually runs on in every environment.
"""

import atexit
import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pgserver
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import sessionmaker

_tmp_dir = tempfile.mkdtemp(prefix="sentinel_test_pg_")
_pg_server = pgserver.get_server(Path(_tmp_dir) / "pgdata", cleanup_mode="delete")
atexit.register(_pg_server.cleanup)

os.environ["DATABASE_URL"] = _pg_server.get_uri().replace("postgresql://", "postgresql+psycopg://")
os.environ["ENVIRONMENT"] = "local"

# Only safe to import app code now that DATABASE_URL is set above.
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User  # noqa: E402

BACKEND_ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="session", autouse=True)
def _migrated_schema() -> None:
    """Runs the real Alembic migrations once against the test database.

    This exercises the migration files themselves (not just the ORM models),
    so a bug in a migration is caught by the test suite instead of by
    whoever runs `alembic upgrade head` against staging first.
    """
    alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    command.upgrade(alembic_cfg, "head")


@pytest.fixture()
def db_session(_migrated_schema: None) -> Generator[DbSession, None, None]:
    """One test = one transaction, rolled back at the end.

    A single connection opens a transaction; the ORM session binds to that
    connection instead of the engine. Every write in the test happens inside
    that outer transaction, which we roll back on teardown — so tests never
    leak data into each other regardless of execution order, without paying
    the cost of re-running migrations per test.

    `join_transaction_mode="create_savepoint"` is what makes this safe even
    though our own service layer calls `db.commit()` (e.g. AuthService does,
    on every successful operation): each inner commit only closes a SAVEPOINT
    nested inside our outer transaction, instead of ending it outright — so
    the rollback below still discards everything the test did.
    """
    engine = create_engine(os.environ["DATABASE_URL"])
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.fixture()
def client(db_session: DbSession) -> Generator[TestClient, None, None]:
    """A FastAPI TestClient wired to the same rolled-back-per-test session.

    Overriding the `get_db` dependency is what makes this possible: routes
    ask FastAPI for a DB session, and in tests FastAPI hands them this one
    instead of opening a new connection to the real app engine.

    Sends X-Sentinel-Client on every request, same as the real frontend's
    apiFetch() — see test_csrf_protection.py for what happens without it.
    """

    def _override_get_db() -> Generator[DbSession, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, headers={"X-Sentinel-Client": "web"}) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def authenticated_client(client: TestClient, db_session: DbSession) -> tuple[TestClient, User]:
    """A client pre-authenticated as a fresh user, for tests that don't care
    about the login flow itself and just need "some logged-in user".
    """
    from app.core.config import get_settings
    from app.services.auth_service import AuthService

    service = AuthService(db_session)
    user = service.register(email="fixture-user@sentinel.dev", password="a-strong-fixture-password")
    _, raw_token = service.authenticate(
        email="fixture-user@sentinel.dev",
        password="a-strong-fixture-password",
        ip_address="127.0.0.1",
        user_agent="pytest",
    )
    client.cookies.set(get_settings().session_cookie_name, raw_token)
    return client, user
