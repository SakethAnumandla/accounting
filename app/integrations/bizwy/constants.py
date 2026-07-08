from enum import Enum


# ==============================
# Integration Modules
# ==============================

class IntegrationModule(str, Enum):
    EXPENSE = "expense"
    ORDER = "order"
    WALLET = "wallet"
    OCR = "ocr"
    DASHBOARD = "dashboard"


# ==============================
# Sync Status
# ==============================

class SyncStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    ACCRUED = "accrued"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


# ==============================
# Accounting Event Types
# ==============================

class AccountingEventType(str, Enum):
    EXPENSE_CREATED = "expense_created"
    EXPENSE_UPDATED = "expense_updated"
    EXPENSE_CANCELLED = "expense_cancelled"

    ORDER_CREATED = "order_created"
    ORDER_UPDATED = "order_updated"
    ORDER_CANCELLED = "order_cancelled"

    REFUND_CREATED = "refund_created"

    JOURNAL_CREATED = "journal_created"
    JOURNAL_POSTED = "journal_posted"


# ==============================
# Sync Mode
# ==============================

class SyncMode(str, Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    WEBHOOK = "webhook"


# ==============================
# HTTP Methods
# ==============================

class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


# ==============================
# Integration Sources
# ==============================

class IntegrationSource(str, Enum):
    BIZWY = "bizwy"


# ==============================
# Default Headers
# ==============================

DEFAULT_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
}


# ==============================
# API Endpoints
# ==============================

EXPENSE_ENDPOINT = "/expenses"

EXPENSE_DRAFTS_ENDPOINT = "/expenses/drafts"

EXPENSE_PENDING_APPROVALS_ENDPOINT = "/expenses/approvals/pending"

EXPENSE_MANUAL_ENDPOINT = "/expenses/manual"

EXPENSE_MANUAL_SCAN_ENDPOINT = "/expenses/manual/scan"

EXPENSE_UPLOAD_DRAFTS_ENDPOINT = "/expenses/upload-drafts"

OCR_BILLS_ENDPOINT = "/ocr/bills"

OCR_SCAN_ENDPOINT = "/ocr/scan"

OCR_SCAN_BATCH_ENDPOINT = "/ocr/scan-batch"

OCR_SCAN_DRAFTS_ENDPOINT = "/ocr/scan-drafts"

WALLET_BALANCE_ENDPOINT = "/wallet/balance"

WALLET_TRANSACTIONS_ENDPOINT = "/wallet/transactions"

WALLET_SUMMARY_ENDPOINT = "/wallet/summary"

POLICY_TYPES_ENDPOINT = "/policy-types"

ORDER_ENDPOINT = "/orders"

HEALTH_ENDPOINT = "/health"

CATEGORY_ENDPOINT = "/categories"

PAYMENT_MODE_ENDPOINT = "/payment-modes"

TAX_CONFIG_ENDPOINT = "/tax/config"

TAX_TYPES_ENDPOINT = "/tax/types"
