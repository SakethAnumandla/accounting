from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AccountMapping(Base):
    __tablename__ = "account_mappings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    sub_category: Mapped[str | None] = mapped_column(String(100), nullable=True)

    payment_mode: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)

    debit_account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chart_of_accounts.id"),
        nullable=False,
    )

    credit_account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chart_of_accounts.id"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    debit_account = relationship(
        "ChartOfAccount",
        foreign_keys=[debit_account_id],
    )

    credit_account = relationship(
        "ChartOfAccount",
        foreign_keys=[credit_account_id],
    )
