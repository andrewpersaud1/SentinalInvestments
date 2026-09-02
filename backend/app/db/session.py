from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)

# Factory that produces a new SQLAlchemy Session (unit-of-work) per request.
# Renamed locally to DbSession on import above to keep it visually distinct
# from our own app.models.session.Session (the login-session table).
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[DbSession, None, None]:
    """FastAPI dependency: one DB session per request, always closed after."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
