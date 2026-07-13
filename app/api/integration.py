from fastapi import APIRouter, Depends, Form, status
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.exceptions import ValidationException
from app.integrations.bizwy.config import bizwy_settings
from app.integrations.bizwy.expense.sync_service import ExpenseSynchronizationService
from app.integrations.bizwy.order.accounting_integration_service import (
    OrderAccountingIntegrationService,
)
from app.integrations.bizwy.order.service import OrderService
from app.integrations.bizwy.order.sync_service import OrderSynchronizationService
from app.repositories.dependencies import (
    get_expense_synchronization_service,
    get_order_accounting_integration_service,
    get_order_service,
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


def _create_complete_order(
    *,
    db: Session,
    loggedin_user_id: int,
    company_id: int,
    branch_id: int,
    lob_id: int,
    customer_id: int,
    executive_id: int,
    product_id: int,
    product_quantity: int,
    payment_mode_id: int,
    payment_reference: str | None,
    order_service: OrderService,
    integration_service: OrderAccountingIntegrationService,
):
    """
    Full Bizwy order flow:
    1) placeOrderNew.php flag=ADD
    2) POST /notification/api/v1/order/confirm
    3) Sync completed order into the ledger when available
    """
    from app.integrations.bizwy.common.exceptions import IntegrationException

    payload = {
        "loggedin_user_id": loggedin_user_id,
        "company_id": company_id,
        "branch_id": branch_id,
        "lob_id": lob_id,
        "customer_id": customer_id,
        "executive_id": executive_id,
        "flag": "ADD",
        "product_id": product_id,
        "product_quantity": product_quantity,
        "payment_mode_id": payment_mode_id,
        "payment_reference": payment_reference,
    }

    try:
        bizwy_result = order_service.client.create_complete_order(
            payload,
            user_id=loggedin_user_id,
            company_id=company_id,
        )
    except IntegrationException as exc:
        raise ValidationException(str(exc.message)) from exc

    remote_order_id = bizwy_result.get("order_id")
    journal_id = None
    sync_status = None
    outcome = None
    if remote_order_id is not None:
        try:
            remote = order_service.client.get_order(remote_order_id)
            sync_outcome = integration_service.sync_order(db, remote)
            outcome = sync_outcome.value
            record = integration_service.order_sync_service.get(db, remote.id)
            if record:
                journal_id = record.journal_id
                sync_status = record.sync_status
        except Exception:
            pass

    return to_success(
        {
            "error_flag": False,
            "error_message": "",
            "data": {
                "order_id": remote_order_id,
                "company_id": company_id,
                "loggedin_user_id": loggedin_user_id,
                "executive_id": executive_id,
                "branch_id": branch_id,
                "lob_id": lob_id,
                "customer_id": customer_id,
                "product_id": product_id,
                "product_quantity": product_quantity,
                "payment_mode_id": payment_mode_id,
                "journal_id": journal_id,
                "sync_status": sync_status,
                "outcome": outcome,
                "bizwy_response": bizwy_result,
            },
        },
        "Order confirmed on Bizwy.",
    )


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


@orders_router.post(
    "/manual",
    status_code=status.HTTP_200_OK,
    summary="Create and confirm a Bizwy order",
    description=(
        "Adds a product via placeOrderNew.php then confirms via "
        "/notification/api/v1/order/confirm (GenerateOrderRequest)."
    ),
    responses={
        200: {"description": "Order created and confirmed."},
        **STANDARD_RESPONSES,
    },
)
def create_order_manual(
    db: Session = Depends(get_db),
    loggedin_user_id: int = Form(None),
    company_id: int = Form(None),
    branch_id: int = Form(None),
    lob_id: int = Form(None),
    customer_id: int = Form(None),
    executive_id: int = Form(None),
    product_id: int = Form(...),
    product_quantity: int = Form(1),
    payment_mode_id: int = Form(1),
    payment_reference: str | None = Form(None),
    order_service: OrderService = Depends(get_order_service),
    integration_service: OrderAccountingIntegrationService = Depends(
        get_order_accounting_integration_service
    ),
):
    uid = (
        loggedin_user_id
        if loggedin_user_id is not None
        else bizwy_settings.user_id
    )
    return _create_complete_order(
        db=db,
        loggedin_user_id=uid,
        company_id=(
            company_id if company_id is not None else bizwy_settings.company_id
        ),
        branch_id=(
            branch_id if branch_id is not None else bizwy_settings.branch_id
        ),
        lob_id=lob_id if lob_id is not None else bizwy_settings.lob_id,
        customer_id=customer_id if customer_id is not None else uid,
        executive_id=executive_id if executive_id is not None else uid,
        product_id=product_id,
        product_quantity=product_quantity,
        payment_mode_id=payment_mode_id,
        payment_reference=payment_reference,
        order_service=order_service,
        integration_service=integration_service,
    )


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


@orders_alias_router.post(
    "/manual",
    status_code=status.HTTP_200_OK,
    summary="Create and confirm a Bizwy order (alias)",
    description="Alias for POST /api/v1/integrations/orders/manual.",
    responses={
        200: {"description": "Order created and confirmed."},
        **STANDARD_RESPONSES,
    },
)
def create_order_manual_alias(
    db: Session = Depends(get_db),
    loggedin_user_id: int = Form(None),
    company_id: int = Form(None),
    branch_id: int = Form(None),
    lob_id: int = Form(None),
    customer_id: int = Form(None),
    executive_id: int = Form(None),
    product_id: int = Form(...),
    product_quantity: int = Form(1),
    payment_mode_id: int = Form(1),
    payment_reference: str | None = Form(None),
    order_service: OrderService = Depends(get_order_service),
    integration_service: OrderAccountingIntegrationService = Depends(
        get_order_accounting_integration_service
    ),
):
    uid = (
        loggedin_user_id
        if loggedin_user_id is not None
        else bizwy_settings.user_id
    )
    return _create_complete_order(
        db=db,
        loggedin_user_id=uid,
        company_id=(
            company_id if company_id is not None else bizwy_settings.company_id
        ),
        branch_id=(
            branch_id if branch_id is not None else bizwy_settings.branch_id
        ),
        lob_id=lob_id if lob_id is not None else bizwy_settings.lob_id,
        customer_id=customer_id if customer_id is not None else uid,
        executive_id=executive_id if executive_id is not None else uid,
        product_id=product_id,
        product_quantity=product_quantity,
        payment_mode_id=payment_mode_id,
        payment_reference=payment_reference,
        order_service=order_service,
        integration_service=integration_service,
    )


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
