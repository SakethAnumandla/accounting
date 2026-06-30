import json
import math
from datetime import date, datetime
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.repositories.base_repository import BaseRepository
from app.schemas.audit_log import AuditLogFilter
from app.utils.pagination import PaginatedResult
from app.utils.sorting import resolve_order_by


class AuditLogRepository(BaseRepository[AuditLog]):

    SORTABLE_FIELDS = {
        "created_at": AuditLog.created_at,
        "module": AuditLog.module,
        "entity": AuditLog.entity,
        "action": AuditLog.action,
        "record_id": AuditLog.record_id,
    }

    def __init__(self) -> None:
        super().__init__(AuditLog)

    def update(self, db, entity):  # type: ignore[override]
        raise RuntimeError("Audit logs are immutable.")

    def delete(self, db, entity):  # type: ignore[override]
        raise RuntimeError("Audit logs are immutable.")

    def get_all(self, db: Session) -> list[AuditLog]:
        return super().get_all(
            db,
            order_by=AuditLog.created_at.desc(),
        )

    def query(
        self,
        db: Session,
        filters: AuditLogFilter,
    ) -> PaginatedResult[Any]:
        query = self._base_query(db)

        if filters.start_date:
            query = query.filter(
                AuditLog.created_at
                >= datetime.combine(filters.start_date, datetime.min.time())
            )
        if filters.end_date:
            query = query.filter(
                AuditLog.created_at
                <= datetime.combine(filters.end_date, datetime.max.time())
            )
        if filters.module:
            query = query.filter(AuditLog.module == filters.module)
        if filters.entity:
            query = query.filter(AuditLog.entity == filters.entity)
        if filters.record_id is not None:
            query = query.filter(AuditLog.record_id == filters.record_id)
        if filters.action:
            query = query.filter(AuditLog.action == filters.action)
        if filters.request_id:
            query = query.filter(AuditLog.request_id == filters.request_id)
        if filters.user_id is not None:
            query = query.filter(AuditLog.user_id == filters.user_id)
        if filters.search:
            term = f"%{filters.search}%"
            query = query.filter(
                or_(
                    AuditLog.description.ilike(term),
                    AuditLog.module.ilike(term),
                    AuditLog.entity.ilike(term),
                    AuditLog.action.ilike(term),
                )
            )

        order_by = resolve_order_by(
            AuditLog,
            filters.sort,
            filters.order,
            default=AuditLog.created_at,
            allowed_fields=self.SORTABLE_FIELDS,
        )
        query = query.order_by(order_by)
        total = query.count()
        items = (
            query.offset(filters.offset)
            .limit(filters.page_size)
            .all()
        )
        return PaginatedResult(
            items=items,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=math.ceil(total / filters.page_size) if total else 0,
        )

    def get_by_module(
        self,
        db: Session,
        module: str,
        filters: AuditLogFilter,
    ) -> PaginatedResult[Any]:
        scoped = filters.model_copy(update={"module": module})
        return self.query(db, scoped)

    def get_by_entity(
        self,
        db: Session,
        entity: str,
        filters: AuditLogFilter,
    ) -> PaginatedResult[Any]:
        scoped = filters.model_copy(update={"entity": entity})
        return self.query(db, scoped)

    def get_by_action(
        self,
        db: Session,
        action: str,
        filters: AuditLogFilter,
    ) -> PaginatedResult[Any]:
        scoped = filters.model_copy(update={"action": action})
        return self.query(db, scoped)

    @staticmethod
    def parse_values(raw: str | None) -> dict | None:
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"value": raw}
