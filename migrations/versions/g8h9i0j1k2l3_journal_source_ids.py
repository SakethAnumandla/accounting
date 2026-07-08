"""Add source_type and source_id to journal_entries for Bizwy correlation."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "g8h9i0j1k2l3"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "journal_entries",
        sa.Column("source_type", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "journal_entries",
        sa.Column("source_id", sa.String(length=100), nullable=True),
    )
    op.create_index(
        "ix_journal_entries_source_type",
        "journal_entries",
        ["source_type"],
        unique=False,
    )
    op.create_index(
        "ix_journal_entries_source_id",
        "journal_entries",
        ["source_id"],
        unique=False,
    )
    op.create_index(
        "ix_journal_entries_source_type_source_id",
        "journal_entries",
        ["source_type", "source_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_journal_entries_source_type_source_id",
        table_name="journal_entries",
    )
    op.drop_index("ix_journal_entries_source_id", table_name="journal_entries")
    op.drop_index("ix_journal_entries_source_type", table_name="journal_entries")
    op.drop_column("journal_entries", "source_id")
    op.drop_column("journal_entries", "source_type")
