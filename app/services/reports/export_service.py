from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import report_exported
from app.core.transaction import TransactionManager
from app.core.logger import get_logger
from app.reports.filters import UniversalReportFilter
from app.exceptions import ReportNotFoundException
from app.reports.report_manager import REPORT_NAMES, ReportManager


class ExportService:

    def __init__(
        self,
        report_manager: ReportManager,
        audit_manager: AuditManager,
    ) -> None:
        self.report_manager = report_manager
        self.audit_manager = audit_manager
        self.logger = get_logger(self.__class__.__name__)

    def export_pdf(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter | None = None,
    ) -> bytes:
        self._validate_report_name(report_name)
        filters = filters or UniversalReportFilter()
        self.logger.info("Exporting PDF report: %s", report_name)
        content = self.report_manager.export_pdf(db, report_name, filters)
        self.audit_manager.log(
            db,
            report_exported(report_name, "pdf"),
            {"report_name": report_name},
        )
        TransactionManager.commit(db)
        return content

    def export_excel(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter | None = None,
    ) -> bytes:
        self._validate_report_name(report_name)
        filters = filters or UniversalReportFilter()
        self.logger.info("Exporting Excel report: %s", report_name)
        content = self.report_manager.export_excel(db, report_name, filters)
        self.audit_manager.log(
            db,
            report_exported(report_name, "excel"),
            {"report_name": report_name},
        )
        TransactionManager.commit(db)
        return content

    def export_csv(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter | None = None,
    ) -> bytes:
        self._validate_report_name(report_name)
        filters = filters or UniversalReportFilter()
        self.logger.info("Exporting CSV report: %s", report_name)
        content = self.report_manager.export_csv(db, report_name, filters)
        self.audit_manager.log(
            db,
            report_exported(report_name, "csv"),
            {"report_name": report_name},
        )
        TransactionManager.commit(db)
        return content

    def stream_csv(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter | None = None,
    ):
        self._validate_report_name(report_name)
        filters = filters or UniversalReportFilter()
        self.logger.info("Streaming CSV report: %s", report_name)
        self.audit_manager.log(
            db,
            report_exported(report_name, "csv"),
            {"report_name": report_name},
        )
        TransactionManager.commit(db)
        return self.report_manager.stream_csv(db, report_name, filters)

    def _validate_report_name(self, report_name: str) -> None:
        if report_name not in REPORT_NAMES:
            raise ReportNotFoundException(report_name)
