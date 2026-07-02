"""Expand expense_sync table for Phase 6 synchronization engine."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "expense_sync",
        "status",
        new_column_name="sync_status",
        existing_type=sa.String(length=30),
        existing_nullable=False,
    )
    op.alter_column(
        "expense_sync",
        "posted_at",
        new_column_name="synced_at",
        existing_type=sa.DateTime(timezone=True),
        existing_nullable=False,
        nullable=True,
    )
    op.alter_column(
        "expense_sync",
        "journal_id",
        existing_type=sa.Integer(),
        nullable=True,
    )
    op.add_column(
        "expense_sync",
        sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "expense_sync",
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.add_column(
        "expense_sync",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.add_column(
        "expense_sync",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.drop_index("ix_expense_sync_status", table_name="expense_sync")
    op.create_index(
        "ix_expense_sync_sync_status",
        "expense_sync",
        ["sync_status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_expense_sync_sync_status", table_name="expense_sync")
    op.create_index(
        "ix_expense_sync_status",
        "expense_sync",
        ["sync_status"],
        unique=False,
    )
    op.drop_column("expense_sync", "updated_at")
    op.drop_column("expense_sync", "created_at")
    op.drop_column("expense_sync", "error_message")
    op.drop_column("expense_sync", "retry_count")
    op.alter_column(
        "expense_sync",
        "journal_id",
        existing_type=sa.Integer(),
        nullable=False,
    )
    op.alter_column(
        "expense_sync",
        "synced_at",
        new_column_name="posted_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=False,
    )
    op.alter_column(
        "expense_sync",
        "sync_status",
        new_column_name="status",
        existing_type=sa.String(length=30),
        existing_nullable=False,
    )
