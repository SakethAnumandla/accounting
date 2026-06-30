import json
from typing import Any

from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.exceptions import ResourceNotFoundException
from app.models.audit_log import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository
from app.reports.exporters.csv_exporter import CsvExporter
from app.reports.exporters.excel_exporter import ExcelExporter
from app.reports.exporters.pdf_exporter import PdfExporter
from app.schemas.audit_log import AuditLogFilter, AuditLogResponse
from app.services.base import BaseService
from app.core.config import settings


class AuditLogNotFoundException(ResourceNotFoundException):
    def __init__(self, audit_id: int) -> None:
        super().__init__(message=f"Audit log with id {audit_id} not found.")


class AuditLogService(BaseService):

    def __init__(
        self,
        repository: AuditLogRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository
        self.pdf_exporter = PdfExporter()
        self.excel_exporter = ExcelExporter()
        self.csv_exporter = CsvExporter()

    def query(self, db: Session, filters: AuditLogFilter):
        def handler():
            result = self.repository.query(db, filters)
            return result.model_copy(
                update={
                    "items": [self._to_response(item) for item in result.items]
                }
            )

        return self._run_read("query_audit_logs", handler)

    def get_by_id(self, db: Session, audit_id: int) -> AuditLogResponse:
        def handler() -> AuditLogResponse:
            log = self.repository.get_by_id(db, audit_id)
            if not log:
                raise AuditLogNotFoundException(audit_id)
            return self._to_response(log)

        return self._run_read("get_audit_log", handler)

    def get_by_module(
        self,
        db: Session,
        module: str,
        filters: AuditLogFilter,
    ):
        return self._run_read(
            "get_audit_logs_by_module",
            lambda: self._paginated_response(
                self.repository.get_by_module(db, module, filters)
            ),
        )

    def get_by_entity(
        self,
        db: Session,
        entity: str,
        filters: AuditLogFilter,
    ):
        return self._run_read(
            "get_audit_logs_by_entity",
            lambda: self._paginated_response(
                self.repository.get_by_entity(db, entity, filters)
            ),
        )

    def get_by_action(
        self,
        db: Session,
        action: str,
        filters: AuditLogFilter,
    ):
        return self._run_read(
            "get_audit_logs_by_action",
            lambda: self._paginated_response(
                self.repository.get_by_action(db, action, filters)
            ),
        )

    def export_pdf(self, db: Session, filters: AuditLogFilter) -> bytes:
        rows = self._export_rows(db, filters)
        return self.pdf_exporter.export_to_bytes(
            company_name=settings.APP_NAME,
            report_title="Audit Log Export",
            period=self._period_label(filters),
            sections=[
                {
                    "heading": "Audit Trail",
                    "headers": list(rows[0].keys()) if rows else [],
                    "rows": rows,
                }
            ],
        )

    def export_excel(self, db: Session, filters: AuditLogFilter) -> bytes:
        rows = self._export_rows(db, filters)
        return self.excel_exporter.export_to_bytes(
            company_name=settings.APP_NAME,
            report_title="Audit Log Export",
            period=self._period_label(filters),
            sections=[
                {
                    "sheet_name": "Audit Logs",
                    "headers": list(rows[0].keys()) if rows else [
                        "ID",
                        "Module",
                        "Entity",
                        "Action",
                        "Description",
                        "Created At",
                    ],
                    "rows": rows,
                }
            ],
        )

    def export_csv(self, db: Session, filters: AuditLogFilter) -> bytes:
        rows = self._export_rows(db, filters)
        headers = list(rows[0].keys()) if rows else [
            "ID",
            "Module",
            "Entity",
            "Action",
            "Description",
            "Created At",
        ]
        return self.csv_exporter.export(
            title="Audit Logs",
            headers=headers,
            rows=rows,
        )

    def _export_rows(
        self,
        db: Session,
        filters: AuditLogFilter,
    ) -> list[dict[str, Any]]:
        export_filters = filters.model_copy(update={"page": 1, "page_size": 10000})
        result = self.repository.query(db, export_filters)
        return [self._export_row(item) for item in result.items]

    def _paginated_response(self, result):
        return result.model_copy(
            update={"items": [self._to_response(item) for item in result.items]}
        )

    def _to_response(self, log: AuditLog) -> AuditLogResponse:
        return AuditLogResponse(
            id=log.id,
            module=log.module,
            entity=log.entity,
            record_id=log.record_id,
            action=log.action,
            description=log.description,
            old_values=self.repository.parse_values(log.old_values),
            new_values=self.repository.parse_values(log.new_values),
            user_id=log.user_id,
            request_id=log.request_id,
            ip_address=log.ip_address,
            integrity_hash=log.integrity_hash,
            created_at=log.created_at,
        )

    def _export_row(self, log: AuditLog) -> dict[str, Any]:
        return {
            "ID": log.id,
            "Module": log.module,
            "Entity": log.entity,
            "Record ID": log.record_id,
            "Action": log.action,
            "Description": log.description,
            "Old Values": log.old_values,
            "New Values": log.new_values,
            "User ID": log.user_id,
            "Request ID": log.request_id,
            "IP Address": log.ip_address,
            "Integrity Hash": log.integrity_hash,
            "Created At": log.created_at.isoformat(),
        }

    @staticmethod
    def _period_label(filters: AuditLogFilter) -> str:
        if filters.start_date and filters.end_date:
            return f"{filters.start_date} to {filters.end_date}"
        if filters.start_date:
            return f"From {filters.start_date}"
        if filters.end_date:
            return f"Through {filters.end_date}"
        return "All dates"
