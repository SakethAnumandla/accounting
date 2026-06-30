from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.api.reports.filters import report_filter_params
from app.db.dependencies import get_db
from app.reports.filters import UniversalReportFilter
from app.repositories.dependencies import get_report_service
from app.services.reports.report_service import ReportService

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
)


@router.get(
    "/journal",
    summary="Journal report",
    description="Generates a structured journal report for the selected filters.",
    responses={200: {"description": "Journal report generated."}, **STANDARD_RESPONSES},
)
def journal_report(
    db: Session = Depends(get_db),
    service: ReportService = Depends(get_report_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    report = service.get_journal_report(db, filters)
    return to_success(report.data, f"{report.report_name} generated successfully.")


@router.get(
    "/ledger",
    summary="Ledger report",
    description="Generates a structured ledger report for the selected filters.",
    responses={200: {"description": "Ledger report generated."}, **STANDARD_RESPONSES},
)
def ledger_report(
    db: Session = Depends(get_db),
    service: ReportService = Depends(get_report_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    report = service.get_ledger_report(db, filters)
    return to_success(report.data, f"{report.report_name} generated successfully.")


@router.get(
    "/trial-balance",
    summary="Trial balance report",
    description="Generates a structured trial balance report for the selected filters.",
    responses={200: {"description": "Trial balance report generated."}, **STANDARD_RESPONSES},
)
def trial_balance_report(
    db: Session = Depends(get_db),
    service: ReportService = Depends(get_report_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    report = service.get_trial_balance_report(db, filters)
    return to_success(report.data, f"{report.report_name} generated successfully.")


@router.get(
    "/profit-loss",
    summary="Profit and loss report",
    description="Generates a structured profit and loss report for the selected filters.",
    responses={200: {"description": "Profit and loss report generated."}, **STANDARD_RESPONSES},
)
def profit_and_loss_report(
    db: Session = Depends(get_db),
    service: ReportService = Depends(get_report_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    report = service.get_profit_and_loss_report(db, filters)
    return to_success(report.data, f"{report.report_name} generated successfully.")


@router.get(
    "/balance-sheet",
    summary="Balance sheet report",
    description="Generates a structured balance sheet report for the selected filters.",
    responses={200: {"description": "Balance sheet report generated."}, **STANDARD_RESPONSES},
)
def balance_sheet_report(
    db: Session = Depends(get_db),
    service: ReportService = Depends(get_report_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    report = service.get_balance_sheet_report(db, filters)
    return to_success(report.data, f"{report.report_name} generated successfully.")


@router.get(
    "/cash-flow",
    summary="Cash flow report",
    description="Generates a structured cash flow report for the selected filters.",
    responses={200: {"description": "Cash flow report generated."}, **STANDARD_RESPONSES},
)
def cash_flow_report(
    db: Session = Depends(get_db),
    service: ReportService = Depends(get_report_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    report = service.get_cash_flow_report(db, filters)
    return to_success(report.data, f"{report.report_name} generated successfully.")
