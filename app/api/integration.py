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

expenses_router = APIRouter(
    prefix="/api/v1/integrations/expenses",
    tags=["Bizwy Integrations"],
)

orders_router = APIRouter(
    prefix="/api/v1/integrations/orders",
    tags=["Bizwy Integrations"],
)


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
    result = sync_service.sync_all(db)
    summary = ExpenseSyncSummaryResponse(
        total=result.total,
        processed=result.processed,
        skipped=result.skipped,
        failed=result.failed,
        errors=result.errors,
    )
    return to_success(summary, "Expense synchronization completed.")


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
    result = sync_service.sync_all(db)
    summary = OrderSyncSummaryResponse(
        total=result.total,
        processed=result.processed,
        skipped=result.skipped,
        failed=result.failed,
        errors=result.errors,
    )
    return to_success(summary, "Order synchronization completed.")


router = APIRouter()
router.include_router(expenses_router)
router.include_router(orders_router)
