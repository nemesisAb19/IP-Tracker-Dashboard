"""
Create request_logs table.

This migration adds the first request-searchable dataset used by the IPicker
dashboard.
"""

from alembic import op
import sqlalchemy as sa


revision = "20260318_0002"
down_revision = "20260318_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Apply the request log schema used by the first URL investigation endpoint.
    """

    op.create_table(
        "request_logs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("normalized_url", sa.String(length=500), nullable=False),
        sa.Column("ip_address", sa.String(length=45), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("accessed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index("ix_request_logs_normalized_url", "request_logs", ["normalized_url"], unique=False)
    op.create_index("ix_request_logs_ip_address", "request_logs", ["ip_address"], unique=False)
    op.create_index("ix_request_logs_accessed_at", "request_logs", ["accessed_at"], unique=False)
    op.create_index(
        "ix_request_logs_url_time",
        "request_logs",
        ["normalized_url", "accessed_at"],
        unique=False,
    )


def downgrade() -> None:
    """
    Revert the request log schema.
    """

    op.drop_index("ix_request_logs_url_time", table_name="request_logs")
    op.drop_index("ix_request_logs_accessed_at", table_name="request_logs")
    op.drop_index("ix_request_logs_ip_address", table_name="request_logs")
    op.drop_index("ix_request_logs_normalized_url", table_name="request_logs")
    op.drop_table("request_logs")
