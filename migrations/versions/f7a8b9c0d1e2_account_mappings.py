"""Add account_mappings table for Bizwy integration."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f7a8b9c0d1e2"
down_revision: Union[str, Sequence[str], None] = "e6f1a2b3c4d5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "account_mappings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("sub_category", sa.String(length=100), nullable=True),
        sa.Column("payment_mode", sa.String(length=50), nullable=True),
        sa.Column("debit_account_id", sa.Integer(), nullable=False),
        sa.Column("credit_account_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(
            ["credit_account_id"],
            ["chart_of_accounts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["debit_account_id"],
            ["chart_of_accounts.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_account_mappings_source",
        "account_mappings",
        ["source"],
        unique=False,
    )
    op.create_index(
        "ix_account_mappings_category",
        "account_mappings",
        ["category"],
        unique=False,
    )
    op.create_index(
        "ix_account_mappings_payment_mode",
        "account_mappings",
        ["payment_mode"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_account_mappings_payment_mode", table_name="account_mappings")
    op.drop_index("ix_account_mappings_category", table_name="account_mappings")
    op.drop_index("ix_account_mappings_source", table_name="account_mappings")
    op.drop_table("account_mappings")
