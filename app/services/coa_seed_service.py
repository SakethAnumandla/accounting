"""Seed a default chart of accounts and Bizwy account mappings."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.account_codes import (
    BANK_ACCOUNT_CODE,
    CASH_ACCOUNT_CODE,
    CURRENT_EARNINGS_CODE,
    RETAINED_EARNINGS_CODE,
)
from app.core.constants import (
    AccountStatus,
    AccountType,
    CashFlowCategory,
    NormalBalance,
)
from app.core.logger import get_logger
from app.models.account_mapping import AccountMapping
from app.models.chart_of_account import ChartOfAccount
from app.repositories.account_mapping_repository import AccountMappingRepository
from app.repositories.chart_of_account_repository import ChartOfAccountRepository

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class SeedAccount:
    account_code: str
    account_name: str
    account_type: AccountType
    normal_balance: NormalBalance
    cash_flow_category: CashFlowCategory = CashFlowCategory.OPERATING
    description: str | None = None
    is_system: bool = True


@dataclass(frozen=True, slots=True)
class SeedMapping:
    source: str
    category: str
    debit_code: str
    credit_code: str
    sub_category: str | None = None
    payment_mode: str | None = None


DEFAULT_ACCOUNTS: tuple[SeedAccount, ...] = (
    SeedAccount(
        CASH_ACCOUNT_CODE,
        "Cash",
        AccountType.ASSET,
        NormalBalance.DEBIT,
        description="Petty cash and cash on hand",
    ),
    SeedAccount(
        BANK_ACCOUNT_CODE,
        "Bank",
        AccountType.ASSET,
        NormalBalance.DEBIT,
        description="Bank and UPI settlement accounts",
    ),
    SeedAccount(
        "1100",
        "Accounts Receivable",
        AccountType.ASSET,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "1200",
        "Inventory",
        AccountType.ASSET,
        NormalBalance.DEBIT,
        CashFlowCategory.OPERATING,
    ),
    SeedAccount(
        "2000",
        "Accounts Payable",
        AccountType.LIABILITY,
        NormalBalance.CREDIT,
    ),
    SeedAccount(
        "2100",
        "Tax Payable",
        AccountType.LIABILITY,
        NormalBalance.CREDIT,
    ),
    SeedAccount(
        "3000",
        "Owner Equity",
        AccountType.EQUITY,
        NormalBalance.CREDIT,
        CashFlowCategory.FINANCING,
    ),
    SeedAccount(
        RETAINED_EARNINGS_CODE,
        "Retained Earnings",
        AccountType.EQUITY,
        NormalBalance.CREDIT,
        CashFlowCategory.FINANCING,
    ),
    SeedAccount(
        CURRENT_EARNINGS_CODE,
        "Current Year Earnings",
        AccountType.EQUITY,
        NormalBalance.CREDIT,
        CashFlowCategory.FINANCING,
        description="Placeholder equity account; live BS rolls P&L here",
        is_system=True,
    ),
    SeedAccount(
        "4000",
        "Sales Revenue",
        AccountType.REVENUE,
        NormalBalance.CREDIT,
    ),
    SeedAccount(
        "4100",
        "Other Income",
        AccountType.REVENUE,
        NormalBalance.CREDIT,
    ),
    SeedAccount(
        "5000",
        "Cost of Goods Sold",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "5100",
        "Operating Expense",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "5200",
        "Rent Expense",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "5300",
        "Utilities Expense",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "5400",
        "Salaries Expense",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "5500",
        "Travel Expense",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
    SeedAccount(
        "5600",
        "Office Supplies",
        AccountType.EXPENSE,
        NormalBalance.DEBIT,
    ),
)


DEFAULT_MAPPINGS: tuple[SeedMapping, ...] = (
    SeedMapping("expense", "default", "5100", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "operating", "5100", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "rent", "5200", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "utilities", "5300", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "salary", "5400", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "salaries", "5400", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "travel", "5500", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "office", "5600", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "supplies", "5600", CASH_ACCOUNT_CODE),
    # Bizwy Expense Tracker category keys
    SeedMapping("expense", "meals_entertainment", "5500", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "technology_it", "5100", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "operations_supply", "5600", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "operations", "5100", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "marketing", "5100", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "professional_services", "5100", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "transportation", "5500", CASH_ACCOUNT_CODE),
    SeedMapping("expense", "input_gst", "1200", CASH_ACCOUNT_CODE),
    # Accrual: credit side is Accounts Payable (debit unused for lookup)
    SeedMapping("expense", "accrued_expenses_payable", "5100", "2000"),
    SeedMapping(
        "expense",
        "default",
        "5100",
        BANK_ACCOUNT_CODE,
        payment_mode="bank",
    ),
    SeedMapping(
        "expense",
        "default",
        "5100",
        BANK_ACCOUNT_CODE,
        payment_mode="upi",
    ),
    SeedMapping("order", "sale", CASH_ACCOUNT_CODE, "4000"),
    SeedMapping("order", "sales", CASH_ACCOUNT_CODE, "4000"),
    SeedMapping("order", "default", CASH_ACCOUNT_CODE, "4000"),
    SeedMapping("order", "sales_revenue", CASH_ACCOUNT_CODE, "4000"),
    SeedMapping("order", "sales_return", "4000", CASH_ACCOUNT_CODE),
    SeedMapping("order", "output_gst", CASH_ACCOUNT_CODE, "2100"),
    SeedMapping(
        "order",
        "sale",
        CASH_ACCOUNT_CODE,
        "4000",
        payment_mode="cash",
    ),
    SeedMapping(
        "order",
        "sale",
        BANK_ACCOUNT_CODE,
        "4000",
        payment_mode="upi",
    ),
    SeedMapping(
        "order",
        "sale",
        BANK_ACCOUNT_CODE,
        "4000",
        payment_mode="bank",
    ),
    SeedMapping(
        "order",
        "sale",
        BANK_ACCOUNT_CODE,
        "4000",
        payment_mode="card",
    ),
    SeedMapping(
        "order",
        "sale",
        BANK_ACCOUNT_CODE,
        "4000",
        payment_mode="wallet",
    ),
    # Credit / dues sales → Accounts Receivable
    SeedMapping(
        "order",
        "sale",
        "1100",
        "4000",
        payment_mode="dues",
    ),
    SeedMapping(
        "order",
        "sale",
        "1100",
        "4000",
        payment_mode="credit",
    ),
    SeedMapping("order", "refund", "4000", CASH_ACCOUNT_CODE),
    SeedMapping("order", "cogs", "5000", "1200"),
)


@dataclass(slots=True)
class CoaSeedResult:
    accounts_created: int
    accounts_skipped: int
    mappings_created: int
    mappings_skipped: int
    already_seeded: bool


class CoaSeedService:
    def __init__(
        self,
        account_repository: ChartOfAccountRepository | None = None,
        mapping_repository: AccountMappingRepository | None = None,
    ) -> None:
        self.account_repository = account_repository or ChartOfAccountRepository()
        self.mapping_repository = mapping_repository or AccountMappingRepository()

    def seed(self, db: Session, *, force: bool = False) -> CoaSeedResult:
        existing_codes = {
            row.account_code
            for row in self.account_repository.get_all(db)
        }
        already_seeded = CASH_ACCOUNT_CODE in existing_codes

        if already_seeded and not force:
            # Still fill any missing template accounts / mappings.
            pass

        accounts_created = 0
        accounts_skipped = 0
        code_to_id: dict[str, int] = {}

        for seed in DEFAULT_ACCOUNTS:
            existing = self.account_repository.get_by_code(db, seed.account_code)
            if existing is not None:
                code_to_id[seed.account_code] = existing.id
                accounts_skipped += 1
                continue
            account = ChartOfAccount(
                account_code=seed.account_code,
                account_name=seed.account_name,
                description=seed.description,
                account_type=seed.account_type,
                normal_balance=seed.normal_balance,
                level=1,
                allow_posting=True,
                is_active=True,
                is_system=seed.is_system,
                status=AccountStatus.ACTIVE,
                cash_flow_category=seed.cash_flow_category,
            )
            created = self.account_repository.create(db, account)
            code_to_id[seed.account_code] = created.id
            accounts_created += 1

        # Refresh map for any accounts that already existed outside template.
        for row in self.account_repository.get_all(db):
            code_to_id.setdefault(row.account_code, row.id)

        mappings_created = 0
        mappings_skipped = 0
        for mapping in DEFAULT_MAPPINGS:
            debit_id = code_to_id.get(mapping.debit_code)
            credit_id = code_to_id.get(mapping.credit_code)
            if debit_id is None or credit_id is None:
                mappings_skipped += 1
                continue

            existing_mapping = self.mapping_repository.get_exact(
                db,
                source=mapping.source,
                category=mapping.category,
                sub_category=mapping.sub_category,
                payment_mode=mapping.payment_mode,
            )
            if existing_mapping is not None:
                mappings_skipped += 1
                continue

            self.mapping_repository.create(
                db,
                AccountMapping(
                    source=mapping.source,
                    category=mapping.category,
                    sub_category=mapping.sub_category,
                    payment_mode=mapping.payment_mode,
                    debit_account_id=debit_id,
                    credit_account_id=credit_id,
                    is_active=True,
                ),
            )
            mappings_created += 1

        db.commit()
        logger.info(
            "COA seed complete: accounts_created=%s mappings_created=%s",
            accounts_created,
            mappings_created,
        )
        return CoaSeedResult(
            accounts_created=accounts_created,
            accounts_skipped=accounts_skipped,
            mappings_created=mappings_created,
            mappings_skipped=mappings_skipped,
            already_seeded=already_seeded,
        )
