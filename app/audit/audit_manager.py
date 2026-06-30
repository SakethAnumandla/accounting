from typing import Any

from sqlalchemy.orm import Session

from app.audit.audit_service import AuditService
from app.audit.events import AuditSpec
from app.models.audit_log import AuditLog


class AuditManager:
    """Central audit API used by the application."""

    def __init__(self, audit_service: AuditService) -> None:
        self._service = audit_service

    def log(
        self,
        db: Session,
        spec: AuditSpec,
        result: Any,
    ) -> AuditLog:
        return self._service.record(db, spec, result)

    def log_many(
        self,
        db: Session,
        specs: list[AuditSpec],
        result: Any,
    ) -> list[AuditLog]:
        return [self.log(db, spec, result) for spec in specs]
