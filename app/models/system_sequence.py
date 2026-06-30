from datetime import datetime

from sqlalchemy import (
    DateTime,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SystemSequence(Base):
    __tablename__ = "system_sequences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    module: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    prefix: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    next_number: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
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
