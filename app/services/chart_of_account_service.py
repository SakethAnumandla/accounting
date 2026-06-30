from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import chart_created, chart_deleted, chart_updated
from app.audit.serializers import chart_of_account_snapshot
from app.exceptions import AccountNotFoundException, AccountReferencedException
from app.models.chart_of_account import ChartOfAccount
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.schemas.chart_of_account import ChartOfAccountCreate, ChartOfAccountUpdate
from app.schemas.service_result import ServiceResult
from app.services.base import BaseService
from app.services.validators.chart_of_account_validator import ChartOfAccountValidator


class ChartOfAccountService(BaseService):

    def __init__(
        self,
        repository: ChartOfAccountRepository,
        audit_manager: AuditManager,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository
        self.validator = ChartOfAccountValidator(repository)

    def create(
        self,
        db: Session,
        account: ChartOfAccountCreate,
    ) -> ServiceResult[ChartOfAccount]:
        return self._run_write(
            db,
            operation="create_chart_of_account",
            validate=lambda: self.validator.validate_create(db, account),
            process=lambda: self.repository.create(
                db,
                ChartOfAccount(**account.model_dump()),
            ),
            audit=chart_created,
            message="Account created successfully.",
        )

    def get_by_id(self, db: Session, account_id: int) -> ChartOfAccount:
        return self._run_read(
            "get_chart_of_account",
            lambda: self._get_account_or_raise(db, account_id),
        )

    def get_all(self, db: Session) -> list[ChartOfAccount]:
        return self._run_read(
            "list_chart_of_accounts",
            lambda: self.repository.get_all(db),
        )

    def query(self, db: Session, filters):
        return self._run_read(
            "query_chart_of_accounts",
            lambda: self.repository.query(db, filters),
        )

    def update(
        self,
        db: Session,
        account_id: int,
        account_data: ChartOfAccountUpdate,
    ) -> ServiceResult[ChartOfAccount]:
        account = self._get_account_or_raise(db, account_id)
        before = chart_of_account_snapshot(account)

        def process() -> ChartOfAccount:
            update_data = account_data.model_dump(exclude_unset=True)
            for key, value in update_data.items():
                setattr(account, key, value)
            return self.repository.update(db, account)

        return self._run_write(
            db,
            operation="update_chart_of_account",
            validate=lambda: self.validator.validate_update(db, account, account_data),
            process=process,
            audit=chart_updated(before),
            message="Account updated successfully.",
        )

    def delete(
        self,
        db: Session,
        account_id: int,
    ) -> ServiceResult[dict]:
        account = self._get_account_or_raise(db, account_id)
        before = chart_of_account_snapshot(account)

        def validate() -> None:
            self.validator.validate_delete(db, account)
            self._validate_delete_references(db, account_id)

        return self._run_write(
            db,
            operation="delete_chart_of_account",
            validate=validate,
            process=lambda: self.repository.delete(db, account) or {"id": account_id},
            audit=chart_deleted(account_id, before),
            message="Account deleted successfully.",
        )

    def _get_account_or_raise(
        self,
        db: Session,
        account_id: int,
    ) -> ChartOfAccount:
        account = self.repository.get_by_id(db, account_id)
        if not account:
            raise AccountNotFoundException(account_id)
        return account

    def _validate_delete_references(self, db: Session, account_id: int) -> None:
        if self.repository.has_references(db, account_id):
            raise AccountReferencedException()
