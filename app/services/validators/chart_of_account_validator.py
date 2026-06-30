from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.constants import AccountStatus, AccountType, NormalBalance
from app.exceptions import (
    AccountNotFoundException,
    AccountNotPostableException,
    DuplicateAccountCodeException,
    InactiveAccountException,
    InactiveParentAccountException,
    InvalidParentHierarchyException,
    ParentAccountNotFoundException,
    SystemAccountProtectedException,
)
from app.exceptions.accounting_engine import (
    LockedAccountException,
    ParentAccountDeleteException,
    ParentAccountPostingException,
)
from app.models.chart_of_account import ChartOfAccount
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.schemas.chart_of_account import ChartOfAccountCreate, ChartOfAccountUpdate

_ACCOUNT_TYPE_NORMAL_BALANCE = {
    AccountType.ASSET: NormalBalance.DEBIT,
    AccountType.EXPENSE: NormalBalance.DEBIT,
    AccountType.LIABILITY: NormalBalance.CREDIT,
    AccountType.EQUITY: NormalBalance.CREDIT,
    AccountType.REVENUE: NormalBalance.CREDIT,
}


class ChartOfAccountValidator:

    def __init__(self, repository: ChartOfAccountRepository) -> None:
        self.repository = repository

    def validate_create(
        self,
        db: Session,
        account: ChartOfAccountCreate,
    ) -> None:
        if self.repository.exists(db, account_code=account.account_code):
            raise DuplicateAccountCodeException(account.account_code)

        self._validate_account_type(account.account_type, account.normal_balance)
        self._validate_parent(db, account.parent_account_id, account_id=None)

    def validate_update(
        self,
        db: Session,
        existing: ChartOfAccount,
        account_data: ChartOfAccountUpdate,
    ) -> None:
        if existing.is_system:
            raise SystemAccountProtectedException()

        update_data = account_data.model_dump(exclude_unset=True)

        account_type = update_data.get("account_type", existing.account_type)
        normal_balance = update_data.get("normal_balance", existing.normal_balance)
        self._validate_account_type(account_type, normal_balance)

        if "parent_account_id" in update_data:
            self._validate_parent(
                db,
                update_data["parent_account_id"],
                account_id=existing.id,
            )

    def validate_delete(self, db: Session, account: ChartOfAccount) -> None:
        if account.is_system:
            raise SystemAccountProtectedException()
        if self.repository.has_children(db, account.id):
            raise ParentAccountDeleteException()

    def validate_posting(self, account: ChartOfAccount) -> None:
        if account.status == AccountStatus.LOCKED:
            raise LockedAccountException(account.account_code)
        if account.status == AccountStatus.INACTIVE or not account.is_active:
            raise InactiveAccountException(account.account_code)
        if not account.allow_posting:
            raise AccountNotPostableException(account.account_code)

    def validate_for_posting(self, db: Session, account_id: int) -> ChartOfAccount:
        account = self.repository.get_by_id(db, account_id)
        if not account:
            raise AccountNotFoundException(account_id)
        if self.repository.has_children(db, account_id):
            raise ParentAccountPostingException(account.account_code)
        self.validate_posting(account)
        return account

    def get_active_account(
        self,
        db: Session,
        account_id: int,
    ) -> ChartOfAccount:
        return self.validate_for_posting(db, account_id)

    def _validate_account_type(
        self,
        account_type: AccountType,
        normal_balance: NormalBalance,
    ) -> None:
        expected = _ACCOUNT_TYPE_NORMAL_BALANCE.get(account_type)
        if expected and normal_balance != expected:
            raise InvalidParentHierarchyException(
                f"Account type {account_type.value} requires "
                f"normal balance {expected.value}."
            )

    def _validate_parent(
        self,
        db: Session,
        parent_account_id: int | None,
        account_id: int | None,
    ) -> None:
        if parent_account_id is None:
            return

        if account_id is not None and parent_account_id == account_id:
            raise InvalidParentHierarchyException(
                "Account cannot be its own parent."
            )

        parent = self.repository.get_by_id(db, parent_account_id)
        if not parent:
            raise ParentAccountNotFoundException(parent_account_id)

        if parent.status != AccountStatus.ACTIVE or not parent.is_active:
            raise InactiveParentAccountException()

        if account_id is not None:
            self._validate_no_circular_parent(db, account_id, parent_account_id)

    def _validate_no_circular_parent(
        self,
        db: Session,
        account_id: int,
        parent_id: int,
    ) -> None:
        current_id = parent_id
        visited: set[int] = set()

        while current_id is not None:
            if current_id == account_id:
                raise InvalidParentHierarchyException(
                    "Circular parent hierarchy detected."
                )
            if current_id in visited:
                break
            visited.add(current_id)
            parent = self.repository.get_by_id(db, current_id)
            if not parent:
                break
            current_id = parent.parent_account_id
