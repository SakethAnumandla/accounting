from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.integrations.bizwy.expense.sync_service import ExpenseSynchronizationService
from app.integrations.bizwy.order.sync_service import OrderSynchronizationService
from app.repositories.dependencies import (
    get_expense_synchronization_service,
    get_order_synchronization_service,
)
from app.schemas.expense_sync import ExpenseSyncSummaryResponse
from app.schemas.order_sync import OrderSyncSummaryResponse
from app.services.coa_seed_service import CoaSeedService

expenses_router = APIRouter(
    prefix="/api/v1/integrations/expenses",
    tags=["Bizwy Integrations"],
)

orders_router = APIRouter(
    prefix="/api/v1/integrations/orders",
    tags=["Bizwy Integrations"],
)

# Short aliases used by Bizwy / mobile clients.
expenses_alias_router = APIRouter(
    prefix="/expenses",
    tags=["Bizwy Integrations"],
)

orders_alias_router = APIRouter(
    prefix="/orders",
    tags=["Bizwy Integrations"],
)

setup_router = APIRouter(
    prefix="/setup",
    tags=["Setup"],
)


def _expense_sync(
    db: Session,
    sync_service: ExpenseSynchronizationService,
):
    result = sync_service.sync_all(db)
    summary = ExpenseSyncSummaryResponse(
        total=result.total,
        processed=result.processed,
        skipped=result.skipped,
        failed=result.failed,
        errors=result.errors,
    )
    return to_success(summary, "Expense synchronization completed.")


def _order_sync(
    db: Session,
    sync_service: OrderSynchronizationService,
):
    result = sync_service.sync_all(db)
    summary = OrderSyncSummaryResponse(
        total=result.total,
        processed=result.processed,
        skipped=result.skipped,
        failed=result.failed,
        errors=result.errors,
    )
    return to_success(summary, "Order synchronization completed.")


@expenses_router.post(
    "/sync",
    status_code=status.HTTP_200_OK,
    summary="Sync Bizwy expenses to the general ledger",
    description=(
        "Fetches expenses from Bizwy, validates and maps them to accounting "
        "events, creates journals, posts to the ledger, and records sync status."
    ),
    responses={
        200: {"description": "Sync completed with summary counts."},
        **STANDARD_RESPONSES,
    },
)
def sync_expenses(
    db: Session = Depends(get_db),
    sync_service: ExpenseSynchronizationService = Depends(
        get_expense_synchronization_service
    ),
):
    return _expense_sync(db, sync_service)


@expenses_alias_router.post(
    "/sync",
    status_code=status.HTTP_200_OK,
    summary="Sync Bizwy expenses (alias)",
    description="Alias for POST /api/v1/integrations/expenses/sync.",
    responses={
        200: {"description": "Sync completed with summary counts."},
        **STANDARD_RESPONSES,
    },
)
def sync_expenses_alias(
    db: Session = Depends(get_db),
    sync_service: ExpenseSynchronizationService = Depends(
        get_expense_synchronization_service
    ),
):
    return _expense_sync(db, sync_service)


@orders_router.post(
    "/sync",
    status_code=status.HTTP_200_OK,
    summary="Sync Bizwy orders to the general ledger",
    description=(
        "Fetches orders from Bizwy, validates and maps them to sales or refund "
        "accounting events, creates journals, posts to the ledger, and records "
        "sync status."
    ),
    responses={
        200: {"description": "Sync completed with summary counts."},
        **STANDARD_RESPONSES,
    },
)
def sync_orders(
    db: Session = Depends(get_db),
    sync_service: OrderSynchronizationService = Depends(
        get_order_synchronization_service
    ),
):
    return _order_sync(db, sync_service)


@orders_alias_router.post(
    "/sync",
    status_code=status.HTTP_200_OK,
    summary="Sync Bizwy orders (alias)",
    description="Alias for POST /api/v1/integrations/orders/sync.",
    responses={
        200: {"description": "Sync completed with summary counts."},
        **STANDARD_RESPONSES,
    },
)
def sync_orders_alias(
    db: Session = Depends(get_db),
    sync_service: OrderSynchronizationService = Depends(
        get_order_synchronization_service
    ),
):
    return _order_sync(db, sync_service)


@setup_router.post(
    "/seed-coa",
    status_code=status.HTTP_200_OK,
    summary="Seed default chart of accounts",
    description=(
        "Idempotently creates the default chart of accounts and Bizwy "
        "account mappings. Safe to call multiple times."
    ),
    responses={
        200: {"description": "Seed completed."},
        **STANDARD_RESPONSES,
    },
)
def seed_chart_of_accounts(db: Session = Depends(get_db)):
    result = CoaSeedService().seed(db)
    return to_success(
        {
            "accounts_created": result.accounts_created,
            "accounts_skipped": result.accounts_skipped,
            "mappings_created": result.mappings_created,
            "mappings_skipped": result.mappings_skipped,
            "already_seeded": result.already_seeded,
        },
        "Chart of accounts seed completed.",
    )


router = APIRouter()
router.include_router(expenses_router)
router.include_router(orders_router)
router.include_router(expenses_alias_router)
router.include_router(orders_alias_router)
router.include_router(setup_router)
