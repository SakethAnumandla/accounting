"""Add expense_sync table for Bizwy expense journal tracking."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "expense_sync",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("expense_id", sa.Integer(), nullable=False),
        sa.Column("journal_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column(
            "posted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["journal_id"],
            ["journal_entries.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("expense_id"),
    )
    op.create_index(
        "ix_expense_sync_expense_id",
        "expense_sync",
        ["expense_id"],
        unique=True,
    )
    op.create_index(
        "ix_expense_sync_status",
        "expense_sync",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_expense_sync_status", table_name="expense_sync")
    op.drop_index("ix_expense_sync_expense_id", table_name="expense_sync")
    op.drop_table("expense_sync")
