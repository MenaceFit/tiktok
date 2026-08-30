"""Bootstrap the database schema.

No migration framework is wired in yet (see README for the Alembic upgrade
path); for the local-first SQLite default and fresh Postgres instances,
create_all is sufficient and idempotent.
"""
from __future__ import annotations

from app.database import models  # noqa: F401  (ensure models are registered on Base)
from app.database.session import Base, engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database initialized.")
