from sqlalchemy.orm import Session

from app.core.cache import cached, cache_delete
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.dashboard import DashboardResponse
from app.audit.audit_manager import AuditManager
from app.core.config import settings
from app.services.base import BaseService

DASHBOARD_CACHE_KEY = "dashboard:summary"


class DashboardService(BaseService):

    def __init__(
        self,
        repository: DashboardRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository

    def get_dashboard(self, db: Session) -> DashboardResponse:
        def factory() -> DashboardResponse:
            return self._build_dashboard(db)

        result = self._run_read(
            "get_dashboard",
            lambda: cached(
                DASHBOARD_CACHE_KEY,
                settings.DASHBOARD_CACHE_TTL_SECONDS,
                factory,
            ),
        )
        if isinstance(result, dict):
            return DashboardResponse(**result)
        return result

    def invalidate_cache(self) -> None:
        cache_delete(DASHBOARD_CACHE_KEY)

    def _build_dashboard(self, db: Session) -> DashboardResponse:
        return DashboardResponse(
            total_accounts=self.repository.get_total_accounts(db),
            total_journal_entries=self.repository.get_total_journal_entries(db),
            total_posted_journals=self.repository.get_total_posted_journals(db),
            total_draft_journals=self.repository.get_total_draft_journals(db),
            pending_journals=self.repository.get_total_draft_journals(db),
            today_journals=self.repository.get_daily_journals(db),
            monthly_journals=self.repository.get_monthly_journals(db),
            yearly_journals=self.repository.get_yearly_journals(db),
            monthly_revenue=self.repository.get_monthly_revenue(db),
            monthly_expenses=self.repository.get_monthly_expenses(db),
            yearly_revenue=self.repository.get_yearly_revenue(db),
            yearly_expenses=self.repository.get_yearly_expenses(db),
            total_debit=self.repository.get_total_debit(db),
            total_credit=self.repository.get_total_credit(db),
            cash_balance=self.repository.get_cash_balance(db),
            net_profit=self.repository.get_net_profit(db),
        )
