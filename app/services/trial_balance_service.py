from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions import TrialBalanceMismatchException
from app.repositories.trial_balance_repository import TrialBalanceRepository
from app.schemas.filters import DateRangeFilter
from app.schemas.trial_balance import TrialBalanceResponse
from app.audit.audit_manager import AuditManager
from app.services.base import BaseService


class TrialBalanceService(BaseService):

    def __init__(
        self,
        repository: TrialBalanceRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository

    def get_trial_balance(
        self,
        db: Session,
        filters: DateRangeFilter | None = None,
    ) -> list[TrialBalanceResponse]:
        filters = filters or DateRangeFilter()

        def handler() -> list[TrialBalanceResponse]:
            rows = self.repository.get_trial_balance(
                db,
                start_date=filters.start_date,
                end_date=filters.end_date,
            )
            result = [
                TrialBalanceResponse(
                    account_id=row.account_id,
                    account_code=row.account_code,
                    account_name=row.account_name,
                    total_debit=row.total_debit,
                    total_credit=row.total_credit,
                )
                for row in rows
            ]
            self._validate_totals(result)
            return result

        return self._run_read("get_trial_balance", handler)

    def _validate_totals(self, rows: list[TrialBalanceResponse]) -> None:
        total_debit = sum((row.total_debit for row in rows), Decimal("0.00"))
        total_credit = sum((row.total_credit for row in rows), Decimal("0.00"))
        if total_debit != total_credit:
            self.logger.warning(
                "Trial balance mismatch: debit=%s credit=%s",
                total_debit,
                total_credit,
            )
            raise TrialBalanceMismatchException(total_debit, total_credit)
