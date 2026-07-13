from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.exceptions import AccountNotFoundException
from app.integrations.bizwy.common.exceptions import MappingException
from app.models.account_mapping import AccountMapping
from app.models.chart_of_account import ChartOfAccount
from app.repositories.account_mapping_repository import AccountMappingRepository
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.schemas.account_mapping import AccountMappingCreate, AccountMappingUpdate
from app.schemas.service_result import ServiceResult
from app.services.base import BaseService

EXPENSE_SOURCE = "expense"
ORDER_SOURCE = "order"
INPUT_GST_CATEGORY = "input_gst"
ACCRUED_EXPENSES_PAYABLE_CATEGORY = "accrued_expenses_payable"
OUTPUT_GST_CATEGORY = "output_gst"
SALES_REVENUE_CATEGORY = "sales_revenue"
SALES_RETURN_CATEGORY = "sales_return"


@dataclass(frozen=True)
class ResolvedExpenseAccounts:
    debit_account: ChartOfAccount
    credit_account: ChartOfAccount
    mapping: AccountMapping


@dataclass(frozen=True)
class ResolvedOrderPaymentAccount:
    account: ChartOfAccount
    mapping: AccountMapping


class AccountMappingService(BaseService):

    def __init__(
        self,
        repository: AccountMappingRepository,
        account_repository: ChartOfAccountRepository,
    ) -> None:
        super().__init__()
        self.repository = repository
        self.account_repository = account_repository

    def create(
        self,
        db: Session,
        data: AccountMappingCreate,
    ) -> ServiceResult[AccountMapping]:
        def process() -> AccountMapping:
            self._ensure_accounts_exist(db, data.debit_account_id, data.credit_account_id)
            return self.repository.create(
                db,
                AccountMapping(**data.model_dump()),
            )

        return self._run_write(
            db,
            operation="create_account_mapping",
            validate=lambda: None,
            process=process,
            message="Account mapping created successfully.",
        )

    def get_by_id(self, db: Session, mapping_id: int) -> AccountMapping:
        mapping = self.repository.get_by_id(db, mapping_id)
        if mapping is None:
            raise MappingException(f"Account mapping {mapping_id} not found.")
        return mapping

    def get_all(self, db: Session) -> list[AccountMapping]:
        return self._run_read(
            "list_account_mappings",
            lambda: self.repository.get_all_active(db),
        )

    def update(
        self,
        db: Session,
        mapping_id: int,
        data: AccountMappingUpdate,
    ) -> ServiceResult[AccountMapping]:
        mapping = self.get_by_id(db, mapping_id)

        def process() -> AccountMapping:
            update_data = data.model_dump(exclude_unset=True)
            if "debit_account_id" in update_data or "credit_account_id" in update_data:
                self._ensure_accounts_exist(
                    db,
                    update_data.get("debit_account_id", mapping.debit_account_id),
                    update_data.get("credit_account_id", mapping.credit_account_id),
                )
            for key, value in update_data.items():
                setattr(mapping, key, value)
            return self.repository.update(db, mapping)

        return self._run_write(
            db,
            operation="update_account_mapping",
            validate=lambda: None,
            process=process,
            message="Account mapping updated successfully.",
        )

    def delete(self, db: Session, mapping_id: int) -> ServiceResult[None]:
        mapping = self.get_by_id(db, mapping_id)

        def process() -> None:
            self.repository.delete(db, mapping)

        return self._run_write(
            db,
            operation="delete_account_mapping",
            validate=lambda: None,
            process=process,
            message="Account mapping deleted successfully.",
        )

    def resolve_for_expense(
        self,
        db: Session,
        *,
        category: str,
        payment_mode: str | None,
        sub_category: str | None = None,
    ) -> ResolvedExpenseAccounts:
        normalized_category = self._normalize_key(category)
        normalized_payment = (
            self._normalize_key(payment_mode) if payment_mode else None
        )
        normalized_sub = (
            self._normalize_key(sub_category) if sub_category else None
        )

        mapping = self.repository.get_by_category(
            db,
            source=EXPENSE_SOURCE,
            category=normalized_category,
            sub_category=normalized_sub,
            payment_mode=normalized_payment,
        )
        # Fall back to the seeded default expense mapping for unknown Bizwy categories.
        if mapping is None and normalized_category != "default":
            mapping = self.repository.get_by_category(
                db,
                source=EXPENSE_SOURCE,
                category="default",
                sub_category=None,
                payment_mode=normalized_payment,
            )
        if mapping is None:
            raise MappingException(
                f"No account mapping found for expense category '{category}'."
            )

        debit_account = mapping.debit_account or self.account_repository.get_by_id(
            db,
            mapping.debit_account_id,
        )
        credit_account = mapping.credit_account or self.account_repository.get_by_id(
            db,
            mapping.credit_account_id,
        )

        if debit_account is None or credit_account is None:
            raise MappingException(
                f"Mapped accounts for category '{category}' were not found."
            )

        return ResolvedExpenseAccounts(
            debit_account=debit_account,
            credit_account=credit_account,
            mapping=mapping,
        )

    def resolve_input_gst_account(
        self,
        db: Session,
    ) -> ChartOfAccount | None:
        mapping = self.repository.get_by_category(
            db,
            source=EXPENSE_SOURCE,
            category=INPUT_GST_CATEGORY,
        )
        if mapping is None:
            return None
        return mapping.debit_account or self.account_repository.get_by_id(
            db,
            mapping.debit_account_id,
        )

    def resolve_accrued_payable_account(
        self,
        db: Session,
    ) -> ChartOfAccount:
        mapping = self.repository.get_by_category(
            db,
            source=EXPENSE_SOURCE,
            category=ACCRUED_EXPENSES_PAYABLE_CATEGORY,
        )
        if mapping is None:
            raise MappingException(
                "No accrued expenses payable account mapping found."
            )

        account = mapping.credit_account or self.account_repository.get_by_id(
            db,
            mapping.credit_account_id,
        )
        if account is None:
            raise MappingException(
                "Mapped accrued expenses payable account was not found."
            )
        return account

    def resolve_payment_for_order(
        self,
        db: Session,
        *,
        payment_mode: str,
    ) -> ResolvedOrderPaymentAccount:
        normalized = self._normalize_payment_mode(payment_mode)
        mapping = self.repository.get_by_payment_mode(
            db,
            source=ORDER_SOURCE,
            payment_mode=normalized,
        )
        # Fall back to the default sale mapping (typically cash) for unknown modes.
        if mapping is None:
            mapping = self.repository.get_by_category(
                db,
                source=ORDER_SOURCE,
                category="sale",
            )
        if mapping is None:
            raise MappingException(
                f"No payment account mapping found for order payment mode "
                f"'{payment_mode}'."
            )

        account = mapping.debit_account or self.account_repository.get_by_id(
            db,
            mapping.debit_account_id,
        )
        if account is None:
            raise MappingException(
                f"Mapped payment account for mode '{payment_mode}' was not found."
            )

        return ResolvedOrderPaymentAccount(account=account, mapping=mapping)

    def resolve_sales_revenue_account(self, db: Session) -> ChartOfAccount:
        mapping = self.repository.get_by_category(
            db,
            source=ORDER_SOURCE,
            category=SALES_REVENUE_CATEGORY,
        )
        if mapping is None:
            raise MappingException("No sales revenue account mapping found.")

        account = mapping.credit_account or self.account_repository.get_by_id(
            db,
            mapping.credit_account_id,
        )
        if account is None:
            raise MappingException("Mapped sales revenue account was not found.")
        return account

    def resolve_output_gst_account(self, db: Session) -> ChartOfAccount | None:
        mapping = self.repository.get_by_category(
            db,
            source=ORDER_SOURCE,
            category=OUTPUT_GST_CATEGORY,
        )
        if mapping is None:
            return None
        return mapping.credit_account or self.account_repository.get_by_id(
            db,
            mapping.credit_account_id,
        )

    def resolve_sales_return_account(self, db: Session) -> ChartOfAccount:
        mapping = self.repository.get_by_category(
            db,
            source=ORDER_SOURCE,
            category=SALES_RETURN_CATEGORY,
        )
        if mapping is None:
            raise MappingException("No sales return account mapping found.")

        account = mapping.debit_account or self.account_repository.get_by_id(
            db,
            mapping.debit_account_id,
        )
        if account is None:
            raise MappingException("Mapped sales return account was not found.")
        return account

    def _ensure_accounts_exist(
        self,
        db: Session,
        debit_account_id: int,
        credit_account_id: int,
    ) -> None:
        for account_id in (debit_account_id, credit_account_id):
            if self.account_repository.get_by_id(db, account_id) is None:
                raise AccountNotFoundException(
                    f"Chart of account {account_id} not found."
                )

    @staticmethod
    def _normalize_key(value: str) -> str:
        return value.strip().lower().replace(" ", "_").replace("-", "_")

    @classmethod
    def _normalize_payment_mode(cls, payment_mode: str) -> str:
        normalized = cls._normalize_key(payment_mode)
        aliases = {
            "due": "dues",
            "on_credit": "dues",
            "credit_sale": "dues",
            "credit_sales": "dues",
            "receivable": "dues",
            "sundry_debtors": "dues",
            "netbanking": "bank",
            "net_banking": "bank",
            "bhim": "upi",
            "gpay": "upi",
            "googlepay": "upi",
            "google_pay": "upi",
            "paytm": "upi",
            "phonepe": "upi",
        }
        return aliases.get(normalized, normalized)
