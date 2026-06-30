from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GeneralLedger(Base):
    __tablename__ = "general_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    journal_id: Mapped[int] = mapped_column(
        ForeignKey("journal_entries.id"),
        nullable=False,
        index=True,
    )

    journal_line_id: Mapped[int] = mapped_column(
        ForeignKey("journal_lines.id"),
        nullable=False,
        unique=True,
        index=True,
    )

    account_id: Mapped[int] = mapped_column(
        ForeignKey("chart_of_accounts.id"),
        nullable=False,
        index=True,
    )

    posting_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    debit: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
        default=0,
    )

    credit: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
        default=0,
    )

    running_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
        default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    journal = relationship("JournalEntry")
    journal_line = relationship("JournalLine")
    account = relationship("ChartOfAccount")
