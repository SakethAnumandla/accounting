"""Add settlement_journal_id to expense_sync for approval-based cash posting."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "expense_sync",
        sa.Column("settlement_journal_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_expense_sync_settlement_journal_id",
        "expense_sync",
        "journal_entries",
        ["settlement_journal_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_expense_sync_settlement_journal_id",
        "expense_sync",
        type_="foreignkey",
    )
    op.drop_column("expense_sync", "settlement_journal_id")
