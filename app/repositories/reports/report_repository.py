from sqlalchemy.orm import Session

from app.core.constants import CashFlowCategory
from app.repositories.balance_sheet_repository import BalanceSheetRepository
from app.repositories.cash_flow_repository import CashFlowRepository
from app.repositories.journal_repository import JournalRepository
from app.repositories.ledger_repository import LedgerRepository
from app.repositories.profit_and_loss_repository import ProfitAndLossRepository
from app.repositories.trial_balance_repository import TrialBalanceRepository


class ReportRepository:

    def __init__(
        self,
        journal_repository: JournalRepository,
        ledger_repository: LedgerRepository,
        trial_balance_repository: TrialBalanceRepository,
        profit_and_loss_repository: ProfitAndLossRepository,
        balance_sheet_repository: BalanceSheetRepository,
        cash_flow_repository: CashFlowRepository,
    ) -> None:
        self.journal_repository = journal_repository
        self.ledger_repository = ledger_repository
        self.trial_balance_repository = trial_balance_repository
        self.profit_and_loss_repository = profit_and_loss_repository
        self.balance_sheet_repository = balance_sheet_repository
        self.cash_flow_repository = cash_flow_repository

    def get_journal_report(self, db: Session):
        return self.journal_repository.get_all(db)

    def get_general_ledger_report(self, db: Session):
        items, _ = self.ledger_repository.get_general_ledger(db)
        return items

    def get_trial_balance_report(self, db: Session):
        return self.trial_balance_repository.get_trial_balance(db)

    def get_profit_and_loss_report(self, db: Session):
        return {
            "revenue": self.profit_and_loss_repository.get_revenue_accounts(db),
            "expenses": self.profit_and_loss_repository.get_expense_accounts(db),
        }

    def get_balance_sheet_report(self, db: Session):
        return {
            "assets": self.balance_sheet_repository.get_assets(db),
            "liabilities": self.balance_sheet_repository.get_liabilities(db),
            "equity": self.balance_sheet_repository.get_equity(db),
        }

    def get_cash_flow_report(self, db: Session):
        return {
            "operating": self.cash_flow_repository.get_by_category(
                db, CashFlowCategory.OPERATING
            ),
            "investing": self.cash_flow_repository.get_by_category(
                db, CashFlowCategory.INVESTING
            ),
            "financing": self.cash_flow_repository.get_by_category(
                db, CashFlowCategory.FINANCING
            ),
            "cash_movement": self.cash_flow_repository.get_cash_movement(db),
        }
