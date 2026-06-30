"""Phase 4 accounting engine hardening schema changes."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c4d8e2f1a9b0"
down_revision: Union[str, Sequence[str], None] = "ba4c1b0f17c2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

account_status_enum = sa.Enum(
    "ACTIVE", "INACTIVE", "LOCKED", name="accountstatus"
)
cash_flow_category_enum = sa.Enum(
    "OPERATING", "INVESTING", "FINANCING", name="cashflowcategory"
)


def upgrade() -> None:
    account_status_enum.create(op.get_bind(), checkfirst=True)
    cash_flow_category_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "system_sequences",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("module", sa.String(length=50), nullable=False),
        sa.Column("prefix", sa.String(length=10), nullable=False),
        sa.Column("next_number", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("module"),
    )
    op.create_index(
        op.f("ix_system_sequences_id"), "system_sequences", ["id"], unique=False
    )

    op.create_table(
        "fiscal_years",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=20), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_closed", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_fiscal_years_id"), "fiscal_years", ["id"], unique=False)

    op.create_table(
        "accounting_periods",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fiscal_year_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=30), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("is_closed", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["fiscal_year_id"], ["fiscal_years.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_accounting_periods_fiscal_year_id"),
        "accounting_periods",
        ["fiscal_year_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_accounting_periods_id"), "accounting_periods", ["id"], unique=False
    )

    op.add_column(
        "chart_of_accounts",
        sa.Column(
            "status",
            account_status_enum,
            nullable=False,
            server_default="ACTIVE",
        ),
    )
    op.add_column(
        "chart_of_accounts",
        sa.Column(
            "cash_flow_category",
            cash_flow_category_enum,
            nullable=False,
            server_default="OPERATING",
        ),
    )

    op.add_column("audit_logs", sa.Column("entity", sa.String(length=100), nullable=True))
    op.add_column("audit_logs", sa.Column("old_value", sa.Text(), nullable=True))
    op.add_column("audit_logs", sa.Column("new_value", sa.Text(), nullable=True))

    op.execute(
        "UPDATE chart_of_accounts SET status = 'INACTIVE' WHERE is_active = false"
    )


def downgrade() -> None:
    op.drop_column("audit_logs", "new_value")
    op.drop_column("audit_logs", "old_value")
    op.drop_column("audit_logs", "entity")
    op.drop_column("chart_of_accounts", "cash_flow_category")
    op.drop_column("chart_of_accounts", "status")
    op.drop_table("accounting_periods")
    op.drop_table("fiscal_years")
    op.drop_table("system_sequences")
    cash_flow_category_enum.drop(op.get_bind(), checkfirst=True)
    account_status_enum.drop(op.get_bind(), checkfirst=True)
