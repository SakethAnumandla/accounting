from fastapi import Depends

from app.repositories.expense_sync_repository import ExpenseSyncRepository
from app.repositories.order_sync_repository import OrderSyncRepository
from app.repositories.account_mapping_repository import AccountMappingRepository
from app.repositories.accounting_period_repository import AccountingPeriodRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.balance_sheet_repository import BalanceSheetRepository
from app.repositories.cash_flow_repository import CashFlowRepository
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.file_attachment_repository import FileAttachmentRepository
from app.repositories.fiscal_year_repository import FiscalYearRepository
from app.repositories.general_ledger_repository import GeneralLedgerRepository
from app.repositories.journal_line_repository import JournalLineRepository
from app.repositories.journal_repository import JournalRepository
from app.repositories.ledger_repository import LedgerRepository
from app.repositories.profit_and_loss_repository import ProfitAndLossRepository
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.repositories.reports.report_repository import ReportRepository
from app.repositories.system_sequence_repository import SystemSequenceRepository
from app.repositories.trial_balance_repository import TrialBalanceRepository
from app.services.account_mapping_service import AccountMappingService
from app.integrations.bizwy.expense.accounting_integration_service import (
    ExpenseAccountingIntegrationService,
)
from app.integrations.bizwy.expense.service import ExpenseService
from app.integrations.bizwy.expense.sync_service import ExpenseSynchronizationService
from app.integrations.bizwy.order.accounting_integration_service import (
    OrderAccountingIntegrationService,
)
from app.integrations.bizwy.order.service import OrderService
from app.integrations.bizwy.order.sync_service import OrderSynchronizationService
from app.services.expense_sync_service import ExpenseSyncService
from app.services.order_sync_service import OrderSyncService
from app.services.accounting.fiscal_validator import FiscalValidator
from app.services.accounting.posting_engine import PostingEngine
from app.services.accounting.reversal_engine import ReversalEngine
from app.services.accounting.running_balance_engine import RunningBalanceEngine
from app.services.accounting.sequence_service import SequenceService
from app.services.audit_log_service import AuditLogService
from app.audit.audit_manager import AuditManager
from app.audit.audit_service import AuditService
from app.services.balance_sheet_service import BalanceSheetService
from app.services.cash_flow_service import CashFlowService
from app.services.chart_of_account_service import ChartOfAccountService
from app.services.dashboard_service import DashboardService
from app.services.file_attachment_service import FileAttachmentService
from app.services.journal_posting_service import JournalPostingService
from app.services.journal_reversal_service import JournalReversalService
from app.services.journal_service import JournalService
from app.services.ledger_service import LedgerService
from app.services.profit_and_loss_service import ProfitAndLossService
from app.reports.report_manager import ReportManager
from app.services.reports.report_service import ReportService
from app.services.reports.export_service import ExportService
from app.services.trial_balance_service import TrialBalanceService


def get_audit_log_repository() -> AuditLogRepository:
    return AuditLogRepository()


def get_audit_service(
    repository: AuditLogRepository = Depends(get_audit_log_repository),
) -> AuditService:
    return AuditService(repository)


def get_audit_manager(
    audit_service: AuditService = Depends(get_audit_service),
) -> AuditManager:
    return AuditManager(audit_service)


def get_chart_of_account_repository() -> ChartOfAccountRepository:
    return ChartOfAccountRepository()


def get_journal_repository() -> JournalRepository:
    return JournalRepository()


def get_journal_line_repository() -> JournalLineRepository:
    return JournalLineRepository()


def get_general_ledger_repository() -> GeneralLedgerRepository:
    return GeneralLedgerRepository()


def get_ledger_repository() -> LedgerRepository:
    return LedgerRepository()


def get_trial_balance_repository() -> TrialBalanceRepository:
    return TrialBalanceRepository()


def get_profit_and_loss_repository() -> ProfitAndLossRepository:
    return ProfitAndLossRepository()


def get_balance_sheet_repository() -> BalanceSheetRepository:
    return BalanceSheetRepository()


def get_cash_flow_repository() -> CashFlowRepository:
    return CashFlowRepository()


def get_dashboard_repository() -> DashboardRepository:
    return DashboardRepository()


def get_system_sequence_repository() -> SystemSequenceRepository:
    return SystemSequenceRepository()


def get_fiscal_year_repository() -> FiscalYearRepository:
    return FiscalYearRepository()


def get_accounting_period_repository() -> AccountingPeriodRepository:
    return AccountingPeriodRepository()


def get_sequence_service(
    repository: SystemSequenceRepository = Depends(get_system_sequence_repository),
) -> SequenceService:
    return SequenceService(repository)


def get_fiscal_validator(
    period_repository: AccountingPeriodRepository = Depends(
        get_accounting_period_repository
    ),
    fiscal_year_repository: FiscalYearRepository = Depends(get_fiscal_year_repository),
) -> FiscalValidator:
    return FiscalValidator(period_repository, fiscal_year_repository)


def get_running_balance_engine(
    ledger_repository: GeneralLedgerRepository = Depends(get_general_ledger_repository),
    account_repository: ChartOfAccountRepository = Depends(
        get_chart_of_account_repository
    ),
) -> RunningBalanceEngine:
    return RunningBalanceEngine(ledger_repository, account_repository)


def get_posting_engine(
    journal_repository: JournalRepository = Depends(get_journal_repository),
    ledger_repository: GeneralLedgerRepository = Depends(get_general_ledger_repository),
    account_repository: ChartOfAccountRepository = Depends(
        get_chart_of_account_repository
    ),
    running_balance_engine: RunningBalanceEngine = Depends(get_running_balance_engine),
    fiscal_validator: FiscalValidator = Depends(get_fiscal_validator),
) -> PostingEngine:
    return PostingEngine(
        journal_repository,
        ledger_repository,
        account_repository,
        running_balance_engine,
        fiscal_validator,
    )


def get_reversal_engine(
    journal_repository: JournalRepository = Depends(get_journal_repository),
    journal_line_repository: JournalLineRepository = Depends(
        get_journal_line_repository
    ),
    ledger_repository: GeneralLedgerRepository = Depends(get_general_ledger_repository),
    running_balance_engine: RunningBalanceEngine = Depends(get_running_balance_engine),
    sequence_service: SequenceService = Depends(get_sequence_service),
    fiscal_validator: FiscalValidator = Depends(get_fiscal_validator),
) -> ReversalEngine:
    return ReversalEngine(
        journal_repository,
        journal_line_repository,
        ledger_repository,
        running_balance_engine,
        sequence_service,
        fiscal_validator,
    )


def get_file_attachment_repository() -> FileAttachmentRepository:
    return FileAttachmentRepository()


def get_report_query_repository(
    journal_repository: JournalRepository = Depends(get_journal_repository),
    ledger_repository: LedgerRepository = Depends(get_ledger_repository),
    trial_balance_repository: TrialBalanceRepository = Depends(
        get_trial_balance_repository
    ),
    profit_and_loss_repository: ProfitAndLossRepository = Depends(
        get_profit_and_loss_repository
    ),
    balance_sheet_repository: BalanceSheetRepository = Depends(
        get_balance_sheet_repository
    ),
    cash_flow_repository: CashFlowRepository = Depends(get_cash_flow_repository),
    fiscal_year_repository: FiscalYearRepository = Depends(get_fiscal_year_repository),
    accounting_period_repository: AccountingPeriodRepository = Depends(
        get_accounting_period_repository
    ),
) -> ReportQueryRepository:
    return ReportQueryRepository(
        journal_repository=journal_repository,
        ledger_repository=ledger_repository,
        trial_balance_repository=trial_balance_repository,
        profit_and_loss_repository=profit_and_loss_repository,
        balance_sheet_repository=balance_sheet_repository,
        cash_flow_repository=cash_flow_repository,
        fiscal_year_repository=fiscal_year_repository,
        accounting_period_repository=accounting_period_repository,
    )


def get_report_manager(
    query_repository: ReportQueryRepository = Depends(get_report_query_repository),
) -> ReportManager:
    return ReportManager(query_repository)


def get_report_repository(
    journal_repository: JournalRepository = Depends(get_journal_repository),
    ledger_repository: LedgerRepository = Depends(get_ledger_repository),
    trial_balance_repository: TrialBalanceRepository = Depends(
        get_trial_balance_repository
    ),
    profit_and_loss_repository: ProfitAndLossRepository = Depends(
        get_profit_and_loss_repository
    ),
    balance_sheet_repository: BalanceSheetRepository = Depends(
        get_balance_sheet_repository
    ),
    cash_flow_repository: CashFlowRepository = Depends(get_cash_flow_repository),
) -> ReportRepository:
    return ReportRepository(
        journal_repository=journal_repository,
        ledger_repository=ledger_repository,
        trial_balance_repository=trial_balance_repository,
        profit_and_loss_repository=profit_and_loss_repository,
        balance_sheet_repository=balance_sheet_repository,
        cash_flow_repository=cash_flow_repository,
    )


def get_account_mapping_repository() -> AccountMappingRepository:
    return AccountMappingRepository()


def get_account_mapping_service(
    repository: AccountMappingRepository = Depends(get_account_mapping_repository),
    account_repository: ChartOfAccountRepository = Depends(
        get_chart_of_account_repository
    ),
) -> AccountMappingService:
    return AccountMappingService(repository, account_repository)


def get_expense_sync_repository() -> ExpenseSyncRepository:
    return ExpenseSyncRepository()


def get_expense_sync_service(
    repository: ExpenseSyncRepository = Depends(get_expense_sync_repository),
) -> ExpenseSyncService:
    return ExpenseSyncService(repository)


def get_order_sync_repository() -> OrderSyncRepository:
    return OrderSyncRepository()


def get_order_sync_service(
    repository: OrderSyncRepository = Depends(get_order_sync_repository),
) -> OrderSyncService:
    return OrderSyncService(repository)


def get_chart_of_account_service(
    repository: ChartOfAccountRepository = Depends(get_chart_of_account_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> ChartOfAccountService:
    return ChartOfAccountService(repository, audit_manager)


def get_journal_service(
    repository: JournalRepository = Depends(get_journal_repository),
    account_repository: ChartOfAccountRepository = Depends(
        get_chart_of_account_repository
    ),
    sequence_service: SequenceService = Depends(get_sequence_service),
    fiscal_validator: FiscalValidator = Depends(get_fiscal_validator),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> JournalService:
    return JournalService(
        repository,
        account_repository,
        sequence_service,
        fiscal_validator,
        audit_manager,
    )


def get_journal_posting_service(
    posting_engine: PostingEngine = Depends(get_posting_engine),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> JournalPostingService:
    return JournalPostingService(posting_engine, audit_manager)


def get_expense_service(
    mapping_service: AccountMappingService = Depends(get_account_mapping_service),
) -> ExpenseService:
    return ExpenseService(mapping_service=mapping_service)


def get_expense_accounting_integration_service(
    expense_service: ExpenseService = Depends(get_expense_service),
    journal_service: JournalService = Depends(get_journal_service),
    journal_posting_service: JournalPostingService = Depends(
        get_journal_posting_service
    ),
    expense_sync_service: ExpenseSyncService = Depends(get_expense_sync_service),
) -> ExpenseAccountingIntegrationService:
    return ExpenseAccountingIntegrationService(
        expense_service=expense_service,
        journal_service=journal_service,
        journal_posting_service=journal_posting_service,
        expense_sync_service=expense_sync_service,
    )


def get_expense_synchronization_service(
    expense_service: ExpenseService = Depends(get_expense_service),
    integration_service: ExpenseAccountingIntegrationService = Depends(
        get_expense_accounting_integration_service
    ),
) -> ExpenseSynchronizationService:
    return ExpenseSynchronizationService(
        expense_service=expense_service,
        integration_service=integration_service,
    )


def get_order_service(
    mapping_service: AccountMappingService = Depends(get_account_mapping_service),
) -> OrderService:
    return OrderService(mapping_service=mapping_service)


def get_order_accounting_integration_service(
    order_service: OrderService = Depends(get_order_service),
    journal_service: JournalService = Depends(get_journal_service),
    journal_posting_service: JournalPostingService = Depends(
        get_journal_posting_service
    ),
    order_sync_service: OrderSyncService = Depends(get_order_sync_service),
) -> OrderAccountingIntegrationService:
    return OrderAccountingIntegrationService(
        order_service=order_service,
        journal_service=journal_service,
        journal_posting_service=journal_posting_service,
        order_sync_service=order_sync_service,
    )


def get_order_synchronization_service(
    order_service: OrderService = Depends(get_order_service),
    integration_service: OrderAccountingIntegrationService = Depends(
        get_order_accounting_integration_service
    ),
) -> OrderSynchronizationService:
    return OrderSynchronizationService(
        order_service=order_service,
        integration_service=integration_service,
    )


def get_journal_reversal_service(
    reversal_engine: ReversalEngine = Depends(get_reversal_engine),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> JournalReversalService:
    return JournalReversalService(reversal_engine, audit_manager)


def get_ledger_service(
    repository: LedgerRepository = Depends(get_ledger_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> LedgerService:
    return LedgerService(repository, audit_manager)


def get_trial_balance_service(
    repository: TrialBalanceRepository = Depends(get_trial_balance_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> TrialBalanceService:
    return TrialBalanceService(repository, audit_manager)


def get_profit_and_loss_service(
    repository: ProfitAndLossRepository = Depends(get_profit_and_loss_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> ProfitAndLossService:
    return ProfitAndLossService(repository, audit_manager)


def get_balance_sheet_service(
    repository: BalanceSheetRepository = Depends(get_balance_sheet_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> BalanceSheetService:
    return BalanceSheetService(repository, audit_manager)


def get_cash_flow_service(
    repository: CashFlowRepository = Depends(get_cash_flow_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> CashFlowService:
    return CashFlowService(repository, audit_manager)


def get_dashboard_service(
    repository: DashboardRepository = Depends(get_dashboard_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> DashboardService:
    return DashboardService(repository, audit_manager)


def get_audit_log_service(
    repository: AuditLogRepository = Depends(get_audit_log_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> AuditLogService:
    return AuditLogService(repository, audit_manager)


def get_file_attachment_service(
    repository: FileAttachmentRepository = Depends(get_file_attachment_repository),
    journal_repository: JournalRepository = Depends(get_journal_repository),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> FileAttachmentService:
    return FileAttachmentService(repository, journal_repository, audit_manager)


def get_report_service(
    report_manager: ReportManager = Depends(get_report_manager),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> ReportService:
    return ReportService(report_manager, audit_manager)


def get_export_service(
    report_manager: ReportManager = Depends(get_report_manager),
    audit_manager: AuditManager = Depends(get_audit_manager),
) -> ExportService:
    return ExportService(report_manager, audit_manager)
