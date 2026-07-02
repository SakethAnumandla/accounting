from abc import ABC, abstractmethod
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.integrations.bizwy.common.exceptions import SyncException
from app.integrations.bizwy.config import bizwy_settings
from app.integrations.bizwy.constants import SyncStatus

logger = get_logger(__name__)


class BaseSync(ABC):
    """
    Parent class for module-specific sync implementations.

    Expense, Order, and Inventory sync classes inherit from this.
    """

    module: str

    def __init__(self, batch_size: int | None = None) -> None:
        self.batch_size = batch_size or bizwy_settings.sync_batch_size
        self.logger = get_logger(self.__class__.__name__)

    def run(self, db: Session, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.logger.info(
            "Bizwy sync started: module=%s mode=%s",
            self.module,
            params.get("mode") if params else None,
        )
        result = {
            "module": self.module,
            "status": SyncStatus.PROCESSING.value,
            "processed": 0,
            "failed": 0,
            "errors": [],
        }

        try:
            records = self.fetch_records(params=params)
            total_processed = 0
            total_failed = 0
            errors: list[str] = []

            for batch in self._chunk(records, self.batch_size):
                batch_result = self.process_batch(db, batch)
                total_processed += batch_result.get("processed", 0)
                total_failed += batch_result.get("failed", 0)
                errors.extend(batch_result.get("errors", []))

            result.update(
                {
                    "status": (
                        SyncStatus.SUCCESS.value
                        if total_failed == 0
                        else SyncStatus.FAILED.value
                    ),
                    "processed": total_processed,
                    "failed": total_failed,
                    "errors": errors,
                }
            )
            self.logger.info(
                "Bizwy sync completed: module=%s records=%s",
                self.module,
                total_processed,
            )
            return result
        except Exception as exc:
            self.logger.error(
                "Bizwy sync failed: module=%s error=%s",
                self.module,
                exc,
            )
            raise SyncException(str(exc)) from exc

    @abstractmethod
    def fetch_records(self, *, params: dict[str, Any] | None = None) -> list[Any]:
        """Fetch source records from Bizwy."""

    @abstractmethod
    def process_batch(
        self,
        db: Session,
        records: list[Any],
    ) -> dict[str, Any]:
        """Map records to accounting events and process them."""

    def _chunk(self, records: list[Any], size: int) -> list[list[Any]]:
        if not records:
            return []
        return [records[index : index + size] for index in range(0, len(records), size)]
