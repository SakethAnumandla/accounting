from collections.abc import Callable
from typing import TypeVar

from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import AuditSpec
from app.core.logger import get_logger
from app.core.transaction import TransactionManager
from app.exceptions import AppException
from app.schemas.service_result import ServiceResult

T = TypeVar("T")


class BaseService:
    def __init__(self, audit_manager: AuditManager | None = None) -> None:
        self.audit_manager = audit_manager
        self.logger = get_logger(self.__class__.__name__)

    def _commit(self, db: Session) -> None:
        TransactionManager.commit(db)
        self.logger.debug("Transaction committed.")

    def _rollback(self, db: Session) -> None:
        TransactionManager.rollback(db)
        self.logger.debug("Transaction rolled back.")

    def _run_read(self, operation: str, handler: Callable[[], T]) -> T:
        self.logger.info("Starting read operation: %s", operation)
        try:
            result = handler()
            self.logger.info("Completed read operation: %s", operation)
            return result
        except AppException:
            self.logger.warning("Read operation failed: %s", operation)
            raise
        except Exception:
            self.logger.exception("Unexpected error in read operation: %s", operation)
            raise

    def _run_write(
        self,
        db: Session,
        *,
        operation: str,
        validate: Callable[[], None],
        process: Callable[[], T],
        audit: (
            AuditSpec
            | list[AuditSpec]
            | Callable[[T], AuditSpec | list[AuditSpec]]
            | None
        ) = None,
        message: str = "Operation completed successfully.",
    ) -> ServiceResult[T]:
        self.logger.info("Starting write operation: %s", operation)
        try:
            validate()
            result = process()
            if audit and self.audit_manager:
                resolved = audit(result) if callable(audit) else audit
                specs = resolved if isinstance(resolved, list) else [resolved]
                self.audit_manager.log_many(db, specs, result)
            self._commit(db)
            self.logger.info("Completed write operation: %s", operation)
            return ServiceResult(data=result, message=message)
        except AppException as exc:
            self._rollback(db)
            self.logger.warning(
                "Business rule violation in %s: %s",
                operation,
                exc.message,
            )
            raise
        except Exception:
            self._rollback(db)
            self.logger.exception("Write operation failed: %s", operation)
            raise
