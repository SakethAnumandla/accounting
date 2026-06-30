from fastapi import APIRouter

from app.api.audit_log import router as audit_log_router
from app.api.balance_sheet import router as balance_sheet_router
from app.api.cash_flow import router as cash_flow_router
from app.api.chart_of_account import router as chart_of_account_router
from app.api.dashboard import router as dashboard_router
from app.api.file_attachment import router as file_attachment_router
from app.api.health import router as health_router
from app.api.journal import router as journal_router
from app.api.ledger import router as ledger_router
from app.api.profit_and_loss import router as profit_and_loss_router
from app.api.reports.export import router as export_router
from app.api.reports.report import router as report_router
from app.api.trial_balance import router as trial_balance_router
from app.core.config import settings

api_v1_router = APIRouter(prefix=settings.API_V1_PREFIX)

api_v1_router.include_router(health_router)
api_v1_router.include_router(chart_of_account_router)
api_v1_router.include_router(journal_router)
api_v1_router.include_router(ledger_router)
api_v1_router.include_router(trial_balance_router)
api_v1_router.include_router(profit_and_loss_router)
api_v1_router.include_router(balance_sheet_router)
api_v1_router.include_router(cash_flow_router)
api_v1_router.include_router(dashboard_router)
api_v1_router.include_router(report_router)
api_v1_router.include_router(export_router)
api_v1_router.include_router(audit_log_router)
api_v1_router.include_router(file_attachment_router)
