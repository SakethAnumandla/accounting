from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import journal_reversed, ledger_reversed
from app.models.journal import JournalEntry
from app.services.accounting.reversal_engine import ReversalEngine
from app.schemas.service_result import ServiceResult
from app.services.base import BaseService


class JournalReversalService(BaseService):

    def __init__(
        self,
        reversal_engine: ReversalEngine,
        audit_manager: AuditManager,
    ) -> None:
        super().__init__(audit_manager)
        self.reversal_engine = reversal_engine

    def reverse(
        self,
        db: Session,
        journal_id: int,
    ) -> ServiceResult[JournalEntry]:
        def process() -> JournalEntry:
            return self.reversal_engine.validate_and_reverse(db, journal_id)

        return self._run_write(
            db,
            operation="reverse_journal",
            validate=lambda: None,
            process=process,
            audit=lambda result: [
                journal_reversed(journal_id, result),
                ledger_reversed(journal_id, result),
            ],
            message="Journal reversed successfully.",
        )
