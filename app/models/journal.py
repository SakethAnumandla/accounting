from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import EntryType, JournalStatus
from app.db.base import Base


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    journal_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    journal_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    reference_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    source_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    source_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    narration: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[JournalStatus] = mapped_column(
        Enum(JournalStatus),
        default=JournalStatus.DRAFT,
        nullable=False,
        index=True,
    )

    entry_type: Mapped[EntryType] = mapped_column(
        Enum(EntryType),
        default=EntryType.MANUAL,
        nullable=False,
    )

    total_debit: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        default=0,
        nullable=False,
    )

    total_credit: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        default=0,
        nullable=False,
    )

    is_reversed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    reversal_of: Mapped[int | None] = mapped_column(
        ForeignKey("journal_entries.id"),
        nullable=True,
    )

    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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

    reversal_entry = relationship(
        "JournalEntry",
        remote_side=[id],
    )

    journal_lines = relationship(
        "JournalLine",
        back_populates="journal",
        cascade="all, delete-orphan",
    )
