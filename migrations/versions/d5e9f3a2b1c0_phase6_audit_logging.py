"""Phase 6 production audit logging schema changes."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d5e9f3a2b1c0"
down_revision: Union[str, Sequence[str], None] = "c4d8e2f1a9b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("audit_logs", "old_value", new_column_name="old_values")
    op.alter_column("audit_logs", "new_value", new_column_name="new_values")

    op.execute(
        sa.text("UPDATE audit_logs SET entity = module WHERE entity IS NULL")
    )
    op.alter_column(
        "audit_logs",
        "entity",
        existing_type=sa.String(length=100),
        nullable=False,
    )

    op.add_column(
        "audit_logs",
        sa.Column("user_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "audit_logs",
        sa.Column("request_id", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "audit_logs",
        sa.Column("ip_address", sa.String(length=45), nullable=True),
    )
    op.add_column(
        "audit_logs",
        sa.Column("integrity_hash", sa.String(length=64), nullable=True),
    )

    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_request_id", "audit_logs", ["request_id"])
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index(
        "ix_audit_logs_module_created_at",
        "audit_logs",
        ["module", "created_at"],
    )
    op.create_index(
        "ix_audit_logs_entity_record_id",
        "audit_logs",
        ["entity", "record_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_audit_logs_entity_record_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_module_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_user_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_request_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity", table_name="audit_logs")

    op.drop_column("audit_logs", "integrity_hash")
    op.drop_column("audit_logs", "ip_address")
    op.drop_column("audit_logs", "request_id")
    op.drop_column("audit_logs", "user_id")

    op.alter_column("audit_logs", "old_values", new_column_name="old_value")
    op.alter_column("audit_logs", "new_values", new_column_name="new_value")
