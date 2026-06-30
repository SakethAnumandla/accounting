from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import journal_posted, ledger_posted
from app.core.cache import cache_delete
from app.models.journal import JournalEntry
from app.services.accounting.posting_engine import PostingEngine
from app.services.dashboard_service import DASHBOARD_CACHE_KEY
from app.schemas.service_result import ServiceResult
from app.services.base import BaseService


class JournalPostingService(BaseService):

    def __init__(
        self,
        posting_engine: PostingEngine,
        audit_manager: AuditManager,
    ) -> None:
        super().__init__(audit_manager)
        self.posting_engine = posting_engine

    def post(
        self,
        db: Session,
        journal_id: int,
    ) -> ServiceResult[JournalEntry]:
        def process() -> JournalEntry:
            result = self.posting_engine.validate_and_post(db, journal_id)
            cache_delete(DASHBOARD_CACHE_KEY)
            return result

        return self._run_write(
            db,
            operation="post_journal",
            validate=lambda: None,
            process=process,
            audit=lambda result: [journal_posted(result), ledger_posted(result)],
            message="Journal posted successfully.",
        )
