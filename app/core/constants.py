from enum import Enum


class AccountType(str, Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    REVENUE = "REVENUE"
    EXPENSE = "EXPENSE"


class NormalBalance(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class JournalStatus(str, Enum):
    DRAFT = "DRAFT"
    POSTED = "POSTED"
    REVERSED = "REVERSED"


class EntryType(str, Enum):
    MANUAL = "MANUAL"
    SYSTEM = "SYSTEM"


class AttachmentType(str, Enum):
    JOURNAL = "JOURNAL"
    REPORT = "REPORT"


class ReportType(str, Enum):
    JOURNAL = "JOURNAL"
    LEDGER = "LEDGER"
    TRIAL_BALANCE = "TRIAL_BALANCE"
    PROFIT_AND_LOSS = "PROFIT_AND_LOSS"
    BALANCE_SHEET = "BALANCE_SHEET"
    CASH_FLOW = "CASH_FLOW"


class AccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    LOCKED = "LOCKED"


class CashFlowCategory(str, Enum):
    OPERATING = "OPERATING"
    INVESTING = "INVESTING"
    FINANCING = "FINANCING"


class SequenceModule(str, Enum):
    JOURNAL = "JOURNAL"
    REVERSAL = "REVERSAL"
