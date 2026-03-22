"""
Request log ORM model.

This table stores the request-level data that powers the first search API. For
the MVP we keep the shape intentionally practical: URL, IP, geolocation fields,
and the request timestamp needed for time-range filtering.
"""

from datetime import UTC, datetime

from sqlalchemy import DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RequestLog(Base):
    """
    Store normalized request activity for searchable URL investigations.

    Later we can enrich this table further with fields like ASN, user agent,
    method, status code, blacklist score, or bot score as the product grows.
    """

    __tablename__ = "request_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_url: Mapped[str] = mapped_column(String(500), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    __table_args__ = (
        Index("ix_request_logs_normalized_url", "normalized_url"),
        Index("ix_request_logs_ip_address", "ip_address"),
        Index("ix_request_logs_accessed_at", "accessed_at"),
        Index("ix_request_logs_url_time", "normalized_url", "accessed_at"),
    )
