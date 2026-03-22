"""
Create admin_users table.

This is the first migration for the project and establishes the base table that
will later support dashboard authentication.
"""

from alembic import op
import sqlalchemy as sa


# Alembic identifiers for this migration file.
revision = "20260318_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Apply the schema change.

    We create the admin_users table first because it is a simple, foundational
    table with no foreign keys yet.
    """

    op.create_table(
        "admin_users",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False, server_default="admin"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # Create indexes after the table so searches and login lookups stay fast.
    op.create_index("ix_admin_users_email", "admin_users", ["email"], unique=True)
    op.create_index("ix_admin_users_id", "admin_users", ["id"], unique=False)


def downgrade() -> None:
    """
    Revert the schema change.

    Downgrades are useful in development and give us a controlled rollback path.
    """

    op.drop_index("ix_admin_users_id", table_name="admin_users")
    op.drop_index("ix_admin_users_email", table_name="admin_users")
    op.drop_table("admin_users")
