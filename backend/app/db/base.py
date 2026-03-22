"""
Shared SQLAlchemy declarative base.

All ORM model classes should inherit from `Base` so SQLAlchemy and Alembic can
discover the full schema from one metadata object.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Root class for all ORM models.

    We keep the base class intentionally simple for now. Later we can add common
    mixins, naming conventions, or automatic timestamp helpers here.
    """

    pass
