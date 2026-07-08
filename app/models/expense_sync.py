from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ExpenseSync(Base):
    __tablename__ = "expense_sync"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    expense_id: Mapped[int] = mapped_column(
        Integer,
        unique=True,
        nullable=False,
        index=True,
    )

    journal_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("journal_entries.id"),
        nullable=True,
    )

    settlement_journal_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("journal_entries.id"),
        nullable=True,
    )

    sync_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    journal = relationship(
        "JournalEntry",
        foreign_keys=[journal_id],
    )

    settlement_journal = relationship(
        "JournalEntry",
        foreign_keys=[settlement_journal_id],
    )
