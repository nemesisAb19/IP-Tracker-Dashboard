"""
Database engine and session helpers.

This module creates the SQLAlchemy engine that talks to MySQL and exposes a
session factory used throughout the backend.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


# The engine manages actual database connections under the hood.
# `pool_pre_ping=True` helps SQLAlchemy recover gracefully from stale MySQL
# connections by checking them before use.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)


# `sessionmaker` creates new ORM sessions that we can use inside API endpoints,
# services, and scripts. `autoflush=False` gives us more explicit control over
# when writes are pushed to the database session.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session per request.

    The session is always closed in the `finally` block, which prevents leaked
    connections from building up over time.
    """

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
