"""
Migrate legacy accounting-engine database schema to match current SQLAlchemy models.

Legacy databases use tables like ``journals`` (instead of ``journal_entries``),
``chart_of_accounts.company_id``, and ``general_ledger`` without ``running_balance``.
This module is idempotent and safe to run on every startup before Alembic.
"""

from __future__ import annotations

import logging
import sys

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection, Engine

from app.core.config import settings
from app.db.session import engine

logger = logging.getLogger(__name__)


def table_exists(conn: Connection, table_name: str) -> bool:
    return inspect(conn).has_table(table_name)


def column_exists(conn: Connection, table_name: str, column_name: str) -> bool:
    if not table_exists(conn, table_name):
        return False
    return column_name in {col["name"] for col in inspect(conn).get_columns(table_name)}


def is_legacy_schema(conn: Connection) -> bool:
    if table_exists(conn, "journals") and not table_exists(conn, "journal_entries"):
        return True
    if table_exists(conn, "chart_of_accounts") and column_exists(
        conn, "chart_of_accounts", "company_id"
    ):
        return True
    if table_exists(conn, "chart_of_accounts") and not column_exists(
        conn, "chart_of_accounts", "status"
    ):
        return True
    if table_exists(conn, "general_ledger") and not column_exists(
        conn, "general_ledger", "running_balance"
    ):
        return True
    if table_exists(conn, "fiscal_years") and column_exists(
        conn, "fiscal_years", "company_id"
    ):
        return True
    return False


def _create_enums(conn: Connection) -> None:
    conn.execute(
        text(
            """
            DO $$ BEGIN
                CREATE TYPE accounttype AS ENUM (
                    'ASSET', 'LIABILITY', 'EQUITY', 'REVENUE', 'EXPENSE'
                );
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            DO $$ BEGIN
                CREATE TYPE normalbalance AS ENUM ('DEBIT', 'CREDIT');
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            DO $$ BEGIN
                CREATE TYPE journalstatus AS ENUM ('DRAFT', 'POSTED', 'REVERSED');
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            DO $$ BEGIN
                CREATE TYPE entrytype AS ENUM ('MANUAL', 'SYSTEM');
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            DO $$ BEGIN
                CREATE TYPE accountstatus AS ENUM ('ACTIVE', 'INACTIVE', 'LOCKED');
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            DO $$ BEGIN
                CREATE TYPE cashflowcategory AS ENUM (
                    'OPERATING', 'INVESTING', 'FINANCING'
                );
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            """
        )
    )


def _migrate_chart_of_accounts(conn: Connection) -> None:
    if not table_exists(conn, "chart_of_accounts"):
        return

    logger.info("Migrating chart_of_accounts...")

    if not column_exists(conn, "chart_of_accounts", "level"):
        conn.execute(
            text("ALTER TABLE chart_of_accounts ADD COLUMN level INTEGER NOT NULL DEFAULT 1")
        )
    if not column_exists(conn, "chart_of_accounts", "allow_posting"):
        if column_exists(conn, "chart_of_accounts", "allow_manual_entry"):
            conn.execute(
                text(
                    """
                    ALTER TABLE chart_of_accounts
                    ADD COLUMN allow_posting BOOLEAN NOT NULL DEFAULT TRUE
                    """
                )
            )
            conn.execute(
                text(
                    """
                    UPDATE chart_of_accounts
                    SET allow_posting = COALESCE(allow_manual_entry, TRUE)
                    """
                )
            )
        else:
            conn.execute(
                text(
                    """
                    ALTER TABLE chart_of_accounts
                    ADD COLUMN allow_posting BOOLEAN NOT NULL DEFAULT TRUE
                    """
                )
            )
    if not column_exists(conn, "chart_of_accounts", "status"):
        conn.execute(
            text(
                """
                ALTER TABLE chart_of_accounts
                ADD COLUMN status accountstatus NOT NULL DEFAULT 'ACTIVE'
                """
            )
        )
        conn.execute(
            text(
                """
                UPDATE chart_of_accounts
                SET status = CASE
                    WHEN COALESCE(is_active, TRUE) THEN 'ACTIVE'::accountstatus
                    ELSE 'INACTIVE'::accountstatus
                END
                """
            )
        )
    if not column_exists(conn, "chart_of_accounts", "cash_flow_category"):
        conn.execute(
            text(
                """
                ALTER TABLE chart_of_accounts
                ADD COLUMN cash_flow_category cashflowcategory NOT NULL DEFAULT 'OPERATING'
                """
            )
        )
        if column_exists(conn, "chart_of_accounts", "account_group"):
            conn.execute(
                text(
                    """
                    UPDATE chart_of_accounts
                    SET cash_flow_category = CASE
                        WHEN UPPER(account_group) LIKE '%INVEST%' THEN 'INVESTING'::cashflowcategory
                        WHEN UPPER(account_group) LIKE '%FINANC%' THEN 'FINANCING'::cashflowcategory
                        ELSE 'OPERATING'::cashflowcategory
                    END
                    """
                )
            )

    account_type_col = conn.execute(
        text(
            """
            SELECT data_type, udt_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'chart_of_accounts'
              AND column_name = 'account_type'
            """
        )
    ).mappings().first()
    if account_type_col and account_type_col["udt_name"] not in ("accounttype",):
        conn.execute(
            text(
                """
                ALTER TABLE chart_of_accounts
                ALTER COLUMN account_type TYPE accounttype
                USING UPPER(account_type::text)::accounttype
                """
            )
        )

    normal_balance_col = conn.execute(
        text(
            """
            SELECT udt_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'chart_of_accounts'
              AND column_name = 'normal_balance'
            """
        )
    ).mappings().first()
    if normal_balance_col and normal_balance_col["udt_name"] not in ("normalbalance",):
        conn.execute(
            text(
                """
                ALTER TABLE chart_of_accounts
                ALTER COLUMN normal_balance TYPE normalbalance
                USING UPPER(normal_balance::text)::normalbalance
                """
            )
        )

    for col in (
        "company_id",
        "account_group",
        "opening_balance",
        "current_balance",
        "currency_code",
        "allow_manual_entry",
    ):
        if column_exists(conn, "chart_of_accounts", col):
            conn.execute(text(f"ALTER TABLE chart_of_accounts DROP COLUMN IF EXISTS {col}"))

    conn.execute(text("DROP INDEX IF EXISTS uq_coa_company_account_code"))
    conn.execute(
        text(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS ix_chart_of_accounts_account_code
            ON chart_of_accounts (account_code)
            """
        )
    )


def _migrate_fiscal_years(conn: Connection) -> None:
    if not table_exists(conn, "fiscal_years"):
        return

    logger.info("Migrating fiscal_years...")

    if not column_exists(conn, "fiscal_years", "is_active"):
        if column_exists(conn, "fiscal_years", "is_current"):
            conn.execute(
                text(
                    """
                    ALTER TABLE fiscal_years
                    ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT FALSE
                    """
                )
            )
            conn.execute(
                text("UPDATE fiscal_years SET is_active = COALESCE(is_current, FALSE)")
            )
        else:
            conn.execute(
                text(
                    """
                    ALTER TABLE fiscal_years
                    ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT FALSE
                    """
                )
            )

    for col in ("company_id", "is_current", "closing_date"):
        if column_exists(conn, "fiscal_years", col):
            conn.execute(text(f"ALTER TABLE fiscal_years DROP COLUMN IF EXISTS {col}"))

    conn.execute(text("DROP INDEX IF EXISTS uq_fy_company_name"))
    conn.execute(text("DROP INDEX IF EXISTS uq_fy_one_current_per_company"))
    conn.execute(text("DROP INDEX IF EXISTS ix_fiscal_years_company_id"))
    conn.execute(
        text(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS fiscal_years_name_key
            ON fiscal_years (name)
            """
        )
    )


def _migrate_journals_to_journal_entries(conn: Connection) -> None:
    if not table_exists(conn, "journals"):
        return
    if table_exists(conn, "journal_entries"):
        return

    logger.info("Migrating journals -> journal_entries...")

    conn.execute(
        text(
            """
            CREATE TABLE journal_entries (
                id SERIAL PRIMARY KEY,
                journal_number VARCHAR(30) NOT NULL UNIQUE,
                journal_date DATE NOT NULL,
                reference_number VARCHAR(100),
                narration TEXT NOT NULL,
                status journalstatus NOT NULL DEFAULT 'DRAFT',
                entry_type entrytype NOT NULL DEFAULT 'MANUAL',
                total_debit NUMERIC(18, 2) NOT NULL DEFAULT 0,
                total_credit NUMERIC(18, 2) NOT NULL DEFAULT 0,
                is_reversed BOOLEAN NOT NULL DEFAULT FALSE,
                reversal_of INTEGER REFERENCES journal_entries(id),
                posted_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_journal_entries_id ON journal_entries (id)"))
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_journal_entries_journal_date ON journal_entries (journal_date)"
        )
    )
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_journal_entries_journal_number ON journal_entries (journal_number)"
        )
    )
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_journal_entries_reference_number ON journal_entries (reference_number)"
        )
    )
    conn.execute(
        text("CREATE INDEX IF NOT EXISTS ix_journal_entries_status ON journal_entries (status)")
    )

    conn.execute(
        text(
            """
            INSERT INTO journal_entries (
                id, journal_number, journal_date, reference_number, narration,
                status, entry_type, total_debit, total_credit, is_reversed,
                reversal_of, posted_at, created_at, updated_at
            )
            SELECT
                j.id,
                j.journal_number,
                j.journal_date,
                CASE
                    WHEN j.reference_id IS NOT NULL
                    THEN j.reference_type || ':' || j.reference_id::text
                    ELSE NULL
                END,
                COALESCE(j.description, ''),
                CASE UPPER(j.status)
                    WHEN 'DRAFT' THEN 'DRAFT'::journalstatus
                    WHEN 'POSTED' THEN 'POSTED'::journalstatus
                    WHEN 'REVERSED' THEN 'REVERSED'::journalstatus
                    ELSE 'POSTED'::journalstatus
                END,
                CASE
                    WHEN j.reference_type IS NOT NULL AND j.reference_type <> ''
                    THEN 'SYSTEM'::entrytype
                    ELSE 'MANUAL'::entrytype
                END,
                j.total_debit,
                j.total_credit,
                FALSE,
                NULL,
                CASE
                    WHEN UPPER(j.status) = 'POSTED' THEN j.created_at
                    ELSE NULL
                END,
                j.created_at,
                j.updated_at
            FROM journals j
            ORDER BY j.id
            """
        )
    )
    conn.execute(
        text(
            """
            SELECT setval(
                pg_get_serial_sequence('journal_entries', 'id'),
                COALESCE((SELECT MAX(id) FROM journal_entries), 1)
            )
            """
        )
    )


def _migrate_journal_lines(conn: Connection) -> None:
    if not table_exists(conn, "journal_lines"):
        return

    logger.info("Migrating journal_lines...")

    if not column_exists(conn, "journal_lines", "is_active"):
        conn.execute(
            text(
                """
                ALTER TABLE journal_lines
                ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE
                """
            )
        )
    if not column_exists(conn, "journal_lines", "created_at"):
        conn.execute(
            text(
                """
                ALTER TABLE journal_lines
                ADD COLUMN created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                """
            )
        )

    if table_exists(conn, "journal_entries"):
        conn.execute(
            text(
                """
                ALTER TABLE journal_lines
                DROP CONSTRAINT IF EXISTS journal_lines_journal_id_fkey
                """
            )
        )
        conn.execute(
            text(
                """
                ALTER TABLE journal_lines
                ADD CONSTRAINT journal_lines_journal_id_fkey
                FOREIGN KEY (journal_id) REFERENCES journal_entries(id) ON DELETE CASCADE
                """
            )
        )


def _migrate_general_ledger(conn: Connection) -> None:
    if not table_exists(conn, "general_ledger"):
        return

    logger.info("Migrating general_ledger...")

    if not column_exists(conn, "general_ledger", "running_balance"):
        conn.execute(
            text(
                """
                ALTER TABLE general_ledger
                ADD COLUMN running_balance NUMERIC(18, 2) NOT NULL DEFAULT 0
                """
            )
        )
        conn.execute(
            text(
                """
                WITH ranked AS (
                    SELECT
                        id,
                        SUM(debit - credit) OVER (
                            PARTITION BY account_id
                            ORDER BY posting_date, id
                            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                        ) AS balance
                    FROM general_ledger
                )
                UPDATE general_ledger gl
                SET running_balance = ranked.balance
                FROM ranked
                WHERE gl.id = ranked.id
                """
            )
        )

    if table_exists(conn, "journal_entries"):
        conn.execute(
            text(
                """
                ALTER TABLE general_ledger
                DROP CONSTRAINT IF EXISTS general_ledger_journal_id_fkey
                """
            )
        )
        conn.execute(
            text(
                """
                ALTER TABLE general_ledger
                ADD CONSTRAINT general_ledger_journal_id_fkey
                FOREIGN KEY (journal_id) REFERENCES journal_entries(id)
                """
            )
        )

    if column_exists(conn, "general_ledger", "fiscal_year_id"):
        conn.execute(
            text(
                """
                ALTER TABLE general_ledger
                DROP CONSTRAINT IF EXISTS general_ledger_fiscal_year_id_fkey
                """
            )
        )
    for col in ("company_id", "fiscal_year_id", "description"):
        if column_exists(conn, "general_ledger", col):
            conn.execute(text(f"ALTER TABLE general_ledger DROP COLUMN IF EXISTS {col}"))

    conn.execute(text("DROP INDEX IF EXISTS ix_general_ledger_company_id"))
    conn.execute(text("DROP INDEX IF EXISTS ix_general_ledger_fiscal_year_id"))


def _drop_legacy_journals(conn: Connection) -> None:
    if not table_exists(conn, "journals"):
        return
    if not table_exists(conn, "journal_entries"):
        return

    logger.info("Dropping legacy journals table...")

    if table_exists(conn, "business_transactions"):
        conn.execute(
            text(
                """
                ALTER TABLE business_transactions
                DROP CONSTRAINT IF EXISTS business_transactions_journal_id_fkey
                """
            )
        )
        conn.execute(
            text(
                """
                ALTER TABLE business_transactions
                ADD CONSTRAINT business_transactions_journal_id_fkey
                FOREIGN KEY (journal_id) REFERENCES journal_entries(id)
                """
            )
        )

    conn.execute(text("DROP TABLE journals CASCADE"))


def _create_supporting_tables(conn: Connection) -> None:
    logger.info("Ensuring supporting tables exist...")

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id SERIAL PRIMARY KEY,
                module VARCHAR(100) NOT NULL,
                entity VARCHAR(100) NOT NULL,
                record_id INTEGER NOT NULL,
                action VARCHAR(100) NOT NULL,
                description TEXT NOT NULL,
                old_values TEXT,
                new_values TEXT,
                user_id INTEGER,
                request_id VARCHAR(64),
                ip_address VARCHAR(45),
                integrity_hash VARCHAR(64),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON audit_logs (action)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_logs_module ON audit_logs (module)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_logs_record_id ON audit_logs (record_id)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_logs_entity ON audit_logs (entity)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs (created_at)"))

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS file_attachments (
                id SERIAL PRIMARY KEY,
                journal_id INTEGER NOT NULL REFERENCES journal_entries(id) ON DELETE CASCADE,
                file_name VARCHAR(255) NOT NULL,
                original_name VARCHAR(255) NOT NULL,
                file_path VARCHAR(500) NOT NULL,
                file_size BIGINT NOT NULL,
                mime_type VARCHAR(100) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    conn.execute(
        text("CREATE INDEX IF NOT EXISTS ix_file_attachments_journal_id ON file_attachments (journal_id)")
    )

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS system_sequences (
                id SERIAL PRIMARY KEY,
                module VARCHAR(50) NOT NULL UNIQUE,
                prefix VARCHAR(10) NOT NULL,
                next_number INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS accounting_periods (
                id SERIAL PRIMARY KEY,
                fiscal_year_id INTEGER NOT NULL REFERENCES fiscal_years(id),
                name VARCHAR(30) NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                is_closed BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_accounting_periods_fiscal_year_id
            ON accounting_periods (fiscal_year_id)
            """
        )
    )

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS account_mappings (
                id SERIAL PRIMARY KEY,
                source VARCHAR(50) NOT NULL,
                category VARCHAR(100) NOT NULL,
                sub_category VARCHAR(100),
                payment_mode VARCHAR(50),
                debit_account_id INTEGER NOT NULL REFERENCES chart_of_accounts(id),
                credit_account_id INTEGER NOT NULL REFERENCES chart_of_accounts(id),
                is_active BOOLEAN NOT NULL DEFAULT TRUE
            )
            """
        )
    )
    conn.execute(
        text("CREATE INDEX IF NOT EXISTS ix_account_mappings_source ON account_mappings (source)")
    )
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_account_mappings_category ON account_mappings (category)"
        )
    )

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS expense_sync (
                id SERIAL PRIMARY KEY,
                expense_id INTEGER NOT NULL UNIQUE,
                journal_id INTEGER REFERENCES journal_entries(id),
                settlement_journal_id INTEGER REFERENCES journal_entries(id),
                sync_status VARCHAR(30) NOT NULL,
                synced_at TIMESTAMPTZ,
                retry_count INTEGER NOT NULL DEFAULT 0,
                error_message TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    conn.execute(
        text("CREATE INDEX IF NOT EXISTS ix_expense_sync_expense_id ON expense_sync (expense_id)")
    )
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_expense_sync_sync_status ON expense_sync (sync_status)"
        )
    )

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS order_sync (
                id SERIAL PRIMARY KEY,
                order_id INTEGER NOT NULL UNIQUE,
                journal_id INTEGER REFERENCES journal_entries(id),
                sync_status VARCHAR(30) NOT NULL,
                synced_at TIMESTAMPTZ,
                retry_count INTEGER NOT NULL DEFAULT 0,
                error_message TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    conn.execute(
        text("CREATE INDEX IF NOT EXISTS ix_order_sync_order_id ON order_sync (order_id)")
    )
    conn.execute(
        text("CREATE INDEX IF NOT EXISTS ix_order_sync_sync_status ON order_sync (sync_status)")
    )

    conn.execute(
        text(
            """
            INSERT INTO system_sequences (module, prefix, next_number)
            SELECT 'JOURNAL', 'JE', COALESCE(
                (
                    SELECT MAX(
                        NULLIF(regexp_replace(journal_number, '\\D', '', 'g'), '')::INTEGER
                    ) + 1
                    FROM journal_entries
                ),
                1
            )
            WHERE NOT EXISTS (
                SELECT 1 FROM system_sequences WHERE module = 'JOURNAL'
            )
            """
        )
    )
    conn.execute(
        text(
            """
            INSERT INTO system_sequences (module, prefix, next_number)
            SELECT 'REVERSAL', 'RV', 1
            WHERE NOT EXISTS (
                SELECT 1 FROM system_sequences WHERE module = 'REVERSAL'
            )
            """
        )
    )


def _create_performance_indexes(conn: Connection) -> None:
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_chart_of_accounts_account_type
            ON chart_of_accounts (account_type)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_chart_of_accounts_is_active
            ON chart_of_accounts (is_active)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_entries_entry_type
            ON journal_entries (entry_type)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_entries_status_date
            ON journal_entries (status, journal_date)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_lines_journal_line_number
            ON journal_lines (journal_id, line_number)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_general_ledger_account_posting_date
            ON general_ledger (account_id, posting_date, id)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_chart_of_accounts_account_name_trgm
            ON chart_of_accounts USING gin (account_name gin_trgm_ops)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_entries_narration_trgm
            ON journal_entries USING gin (narration gin_trgm_ops)
            """
        )
    )
    # Ensure Bizwy correlation columns exist on legacy-upgraded databases.
    conn.execute(
        text(
            """
            ALTER TABLE journal_entries
            ADD COLUMN IF NOT EXISTS source_type VARCHAR(50)
            """
        )
    )
    conn.execute(
        text(
            """
            ALTER TABLE journal_entries
            ADD COLUMN IF NOT EXISTS source_id VARCHAR(100)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_entries_source_type
            ON journal_entries (source_type)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_entries_source_id
            ON journal_entries (source_id)
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS ix_journal_entries_source_type_source_id
            ON journal_entries (source_type, source_id)
            """
        )
    )


def migrate_legacy_schema(db_engine: Engine | None = None) -> bool:
    """
    Transform a legacy database schema to the current application schema.

    Returns True when a legacy schema was detected and migrated, False otherwise.
    """
    db_engine = db_engine or engine
    with db_engine.begin() as conn:
        if not is_legacy_schema(conn):
            logger.info("No legacy schema detected; skipping legacy migration.")
            return False

        logger.info("Legacy schema detected; starting migration...")
        _create_enums(conn)
        _migrate_chart_of_accounts(conn)
        _migrate_fiscal_years(conn)
        _migrate_journals_to_journal_entries(conn)
        _migrate_journal_lines(conn)
        _migrate_general_ledger(conn)
        _drop_legacy_journals(conn)
        _create_supporting_tables(conn)
        _create_performance_indexes(conn)
        logger.info("Legacy schema migration completed successfully.")
        return True


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        migrated = migrate_legacy_schema()
        if migrated:
            print("LEGACY_MIGRATED=1")
            return 0
        print("LEGACY_MIGRATED=0")
        return 0
    except Exception:
        logger.exception("Legacy schema migration failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
