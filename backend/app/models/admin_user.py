"""
Admin user ORM model.

This is our first real database table. It gives the project a concrete schema
to migrate and leaves room for future admin management if the dashboard ever
needs restricted access.
"""

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AdminUser(Base):
    """
    Store admin accounts for the internal dashboard.

    We keep the table intentionally small for the initial setup. More fields can
    be added later if the project eventually needs access control settings.
    """

    __tablename__ = "admin_users"

    # Integer primary key for internal relations.
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Admin full name shown inside the application.
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    # Email address for a future admin identity workflow; it stays unique.
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)

    # Hashed password only; never store plain-text passwords.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # Role gives us room to distinguish normal admins from super admins later.
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="admin")

    # Soft toggle that allows disabling a user without deleting the record.
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # UTC timestamp created when the record is first inserted.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
