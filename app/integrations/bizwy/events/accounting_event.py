"""
Accounting Event

Every external transaction entering the Accounting Engine
must first become an Accounting Event.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass(slots=True)
class AccountingEntry:

    account_id: int

    account_code: str

    account_name: str

    debit: Decimal = Decimal("0")

    credit: Decimal = Decimal("0")

    narration: str | None = None


@dataclass(slots=True)
class AccountingEvent:

    event_type: str

    source: str

    reference_id: str

    reference_number: str | None

    transaction_date: datetime

    currency: str

    narration: str

    entries: list[AccountingEntry] = field(default_factory=list)

    metadata: dict[str, Any] = field(default_factory=dict)
