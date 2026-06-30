"""Phase 9 performance indexes and search optimization."""

from typing import Sequence, Union

from alembic import op

revision: str = "e6f1a2b3c4d5"
down_revision: Union[str, Sequence[str], None] = "d5e9f3a2b1c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Chart of Accounts
    op.create_index(
        "ix_chart_of_accounts_account_type",
        "chart_of_accounts",
        ["account_type"],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        "ix_chart_of_accounts_is_active",
        "chart_of_accounts",
        ["is_active"],
        unique=False,
        if_not_exists=True,
    )

    # Journal Entries
    op.create_index(
        "ix_journal_entries_entry_type",
        "journal_entries",
        ["entry_type"],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        "ix_journal_entries_status_date",
        "journal_entries",
        ["status", "journal_date"],
        unique=False,
        if_not_exists=True,
    )

    # Journal Lines
    op.create_index(
        "ix_journal_lines_journal_line_number",
        "journal_lines",
        ["journal_id", "line_number"],
        unique=False,
        if_not_exists=True,
    )

    # General Ledger – composite for running-balance lookups
    op.create_index(
        "ix_general_ledger_account_posting_date",
        "general_ledger",
        ["account_id", "posting_date", "id"],
        unique=False,
        if_not_exists=True,
    )

    # File Attachments
    op.create_index(
        "ix_file_attachments_created_at",
        "file_attachments",
        ["created_at"],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        "ix_file_attachments_mime_type",
        "file_attachments",
        ["mime_type"],
        unique=False,
        if_not_exists=True,
    )

    # Audit Logs composite for common filters
    op.create_index(
        "ix_audit_logs_action_created_at",
        "audit_logs",
        ["action", "created_at"],
        unique=False,
        if_not_exists=True,
    )

    # PostgreSQL trigram indexes for ILIKE search (Sprint 9.13)
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_chart_of_accounts_account_name_trgm
        ON chart_of_accounts USING gin (account_name gin_trgm_ops)
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_journal_entries_narration_trgm
        ON journal_entries USING gin (narration gin_trgm_ops)
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_journal_entries_narration_trgm")
    op.execute("DROP INDEX IF EXISTS ix_chart_of_accounts_account_name_trgm")

    op.drop_index("ix_audit_logs_action_created_at", table_name="audit_logs")
    op.drop_index("ix_file_attachments_mime_type", table_name="file_attachments")
    op.drop_index("ix_file_attachments_created_at", table_name="file_attachments")
    op.drop_index(
        "ix_general_ledger_account_posting_date",
        table_name="general_ledger",
    )
    op.drop_index(
        "ix_journal_lines_journal_line_number",
        table_name="journal_lines",
    )
    op.drop_index("ix_journal_entries_status_date", table_name="journal_entries")
    op.drop_index("ix_journal_entries_entry_type", table_name="journal_entries")
    op.drop_index("ix_chart_of_accounts_is_active", table_name="chart_of_accounts")
    op.drop_index(
        "ix_chart_of_accounts_account_type",
        table_name="chart_of_accounts",
    )
