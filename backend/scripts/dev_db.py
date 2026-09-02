"""Starts a local Postgres instance without Docker, for machines that don't
have Docker installed. Uses `pgserver`, which bundles real Postgres binaries
in a pip package — same database engine, no daemon to install or manage.

Usage:
    uv run python scripts/dev_db.py

Prints the DATABASE_URL to export before running alembic/uvicorn directly on
the host. The server keeps running in the background after this script exits
(cleanup_mode=None) — kill it with `pkill -f dev_pgdata` when done.

This is a local-only convenience. docker-compose.yml (with real Docker) is
the supported path for every other environment.
"""

import pathlib

import pgserver

PGDATA = pathlib.Path(__file__).parent.parent / ".devdata" / "dev_pgdata"
PGDATA.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    server = pgserver.get_server(PGDATA, cleanup_mode=None)
    uri = server.get_uri().replace("postgresql://", "postgresql+psycopg://")
    print(f"DATABASE_URL={uri}")
