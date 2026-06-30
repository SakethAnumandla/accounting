from sqlalchemy.orm import Session

from app.reports.filters import UniversalReportFilter
from app.reports.report_manager import ReportManager
from app.schemas.reports.report import ReportResponse
from app.audit.audit_manager import AuditManager
from app.services.base import BaseService


class ReportService(BaseService):

    def __init__(
        self,
        report_manager: ReportManager,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.report_manager = report_manager

    def get_journal_report(
        self,
        db: Session,
        filters: UniversalReportFilter | None = None,
    ) -> ReportResponse:
        filters = filters or UniversalReportFilter()
        return self._build_report(
            "get_journal_report",
            "Journal Report",
            lambda: self.report_manager.build_journal(db, filters),
        )

    def get_ledger_report(
        self,
        db: Session,
        filters: UniversalReportFilter | None = None,
    ) -> ReportResponse:
        filters = filters or UniversalReportFilter()
        return self._build_report(
            "get_ledger_report",
            "Ledger Report",
            lambda: self.report_manager.build_ledger(db, filters),
        )

    def get_trial_balance_report(
        self,
        db: Session,
        filters: UniversalReportFilter | None = None,
    ) -> ReportResponse:
        filters = filters or UniversalReportFilter()
        return self._build_report(
            "get_trial_balance_report",
            "Trial Balance Report",
            lambda: self.report_manager.build_trial_balance(db, filters),
        )

    def get_profit_and_loss_report(
        self,
        db: Session,
        filters: UniversalReportFilter | None = None,
    ) -> ReportResponse:
        filters = filters or UniversalReportFilter()
        return self._build_report(
            "get_profit_and_loss_report",
            "Profit & Loss Report",
            lambda: self.report_manager.build_profit_loss(db, filters),
        )

    def get_balance_sheet_report(
        self,
        db: Session,
        filters: UniversalReportFilter | None = None,
    ) -> ReportResponse:
        filters = filters or UniversalReportFilter()
        return self._build_report(
            "get_balance_sheet_report",
            "Balance Sheet Report",
            lambda: self.report_manager.build_balance_sheet(db, filters),
        )

    def get_cash_flow_report(
        self,
        db: Session,
        filters: UniversalReportFilter | None = None,
    ) -> ReportResponse:
        filters = filters or UniversalReportFilter()
        return self._build_report(
            "get_cash_flow_report",
            "Cash Flow Report",
            lambda: self.report_manager.build_cash_flow(db, filters),
        )

    def _build_report(self, operation: str, name: str, data_fn) -> ReportResponse:
        result = self._run_read(operation, data_fn)
        return ReportResponse(report_name=name, data=result.data)
