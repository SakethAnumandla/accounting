from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import EntryType, JournalStatus


class JournalLineCreate(BaseModel):
    account_id: int
    line_number: int
    description: Optional[str] = None
    debit: Decimal = Field(default=Decimal("0.00"), ge=0)
    credit: Decimal = Field(default=Decimal("0.00"), ge=0)


class JournalLineUpdate(BaseModel):
    account_id: Optional[int] = None
    line_number: Optional[int] = None
    description: Optional[str] = None
    debit: Optional[Decimal] = Field(default=None, ge=0)
    credit: Optional[Decimal] = Field(default=None, ge=0)


class JournalCreate(BaseModel):
    journal_date: date
    reference_number: Optional[str] = None
    source_type: Optional[str] = None
    source_id: Optional[str] = None
    narration: str
    entry_type: EntryType = EntryType.MANUAL
    journal_lines: list[JournalLineCreate]


class JournalUpdate(BaseModel):
    journal_date: Optional[date] = None
    reference_number: Optional[str] = None
    source_type: Optional[str] = None
    source_id: Optional[str] = None
    narration: Optional[str] = None
    journal_lines: Optional[list[JournalLineCreate]] = None


class JournalLineResponse(BaseModel):
    id: int
    account_id: int
    line_number: int
    description: Optional[str]
    debit: Decimal
    credit: Decimal

    model_config = ConfigDict(from_attributes=True)


class JournalResponse(BaseModel):
    id: int
    journal_number: str
    journal_date: date
    reference_number: Optional[str]
    source_type: Optional[str] = None
    source_id: Optional[str] = None
    narration: str
    status: JournalStatus
    entry_type: EntryType
    total_debit: Decimal
    total_credit: Decimal
    is_reversed: bool
    posted_at: Optional[datetime]
    journal_lines: list[JournalLineResponse]

    model_config = ConfigDict(from_attributes=True)
