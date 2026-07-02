"""
Expense synchronization result summary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SyncExpenseOutcome(str, Enum):
    SKIPPED = "skipped"
    SUCCESS = "success"
    FAILED = "failed"


@dataclass
class ExpenseSyncResult:
    total: int = 0
    processed: int = 0
    skipped: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "total": self.total,
            "processed": self.processed,
            "skipped": self.skipped,
            "failed": self.failed,
            "errors": self.errors,
        }
