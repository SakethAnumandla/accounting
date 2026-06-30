import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from app.audit.context import get_request_context
from app.audit.diff import compute_diff
from app.audit.events import AuditSpec
from app.models.audit_log import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository


class AuditService:

    def __init__(self, repository: AuditLogRepository) -> None:
        self.repository = repository

    def record(
        self,
        db: Session,
        spec: AuditSpec,
        result: Any,
    ) -> AuditLog:
        request_ctx = get_request_context()
        record_id = spec.resolve_record_id(result)

        old_values = spec.extra_old_values
        new_values = spec.extra_new_values

        if spec.snapshot and result is not None:
            after = spec.snapshot(result)
            if spec.before is not None:
                diff_old, diff_new = compute_diff(spec.before, after)
                old_values = diff_old
                new_values = diff_new
            elif spec.action in {"CREATE", "UPLOAD"}:
                new_values = after
            else:
                new_values = after
        elif spec.before is not None and spec.action == "DELETE":
            old_values = spec.before

        description = spec.resolve_description(result)
        integrity_hash = self._integrity_hash(
            module=spec.module,
            entity=spec.entity,
            record_id=record_id,
            action=spec.action,
            description=description,
            old_values=old_values,
            new_values=new_values,
            request_id=request_ctx.request_id,
        )

        log = AuditLog(
            module=spec.module,
            entity=spec.entity,
            record_id=record_id,
            action=spec.action,
            description=description,
            old_values=self._serialize(old_values),
            new_values=self._serialize(new_values),
            user_id=request_ctx.user_id,
            request_id=request_ctx.request_id,
            ip_address=request_ctx.ip_address,
            integrity_hash=integrity_hash,
        )
        return self.repository.create(db, log)

    def _serialize(self, value: Any | None) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value, default=str, sort_keys=True)

    def _integrity_hash(
        self,
        *,
        module: str,
        entity: str,
        record_id: int,
        action: str,
        description: str,
        old_values: dict | None,
        new_values: dict | None,
        request_id: str | None,
    ) -> str:
        payload = json.dumps(
            {
                "module": module,
                "entity": entity,
                "record_id": record_id,
                "action": action,
                "description": description,
                "old_values": old_values,
                "new_values": new_values,
                "request_id": request_id,
            },
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
