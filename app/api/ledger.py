from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_paginated
from app.api.openapi import STANDARD_RESPONSES, paginated_example
from app.db.dependencies import get_db
from app.repositories.dependencies import get_ledger_service
from app.schemas.filters import LedgerFilter, ledger_filter_params
from app.schemas.ledger import LedgerResponse
from app.services.ledger_service import LedgerService

router = APIRouter(
    prefix="/ledger",
    tags=["Ledger Management"],
)


@router.get(
    "/general",
    summary="General ledger",
    description="Returns paginated general ledger entries with filtering and search.",
    responses={
        200: {
            "description": "Ledger retrieved.",
            "content": {
                "application/json": {
                    "example": paginated_example([], total_records=0)
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def get_general_ledger(
    db: Session = Depends(get_db),
    service: LedgerService = Depends(get_ledger_service),
    filters: LedgerFilter = Depends(ledger_filter_params),
):
    result = service.get_general_ledger(db, filters)
    return to_paginated(
        result,
        "Ledger retrieved successfully.",
        LedgerResponse.model_validate,
    )


@router.get(
    "/account/{account_id}",
    summary="Account ledger",
    description="Returns paginated ledger entries for a specific account.",
    responses={200: {"description": "Account ledger retrieved."}, **STANDARD_RESPONSES},
)
def get_account_ledger(
    account_id: int,
    db: Session = Depends(get_db),
    service: LedgerService = Depends(get_ledger_service),
    filters: LedgerFilter = Depends(ledger_filter_params),
):
    result = service.get_account_ledger(db, account_id, filters)
    return to_paginated(
        result,
        "Account ledger retrieved successfully.",
        LedgerResponse.model_validate,
    )


@router.get(
    "/cash",
    summary="Cash ledger",
    description="Returns paginated cash account ledger entries.",
    responses={200: {"description": "Cash ledger retrieved."}, **STANDARD_RESPONSES},
)
def get_cash_ledger(
    db: Session = Depends(get_db),
    service: LedgerService = Depends(get_ledger_service),
    filters: LedgerFilter = Depends(ledger_filter_params),
):
    result = service.get_cash_ledger(db, filters)
    return to_paginated(
        result,
        "Cash ledger retrieved successfully.",
        LedgerResponse.model_validate,
    )


@router.get(
    "/bank",
    summary="Bank ledger",
    description="Returns paginated bank account ledger entries.",
    responses={200: {"description": "Bank ledger retrieved."}, **STANDARD_RESPONSES},
)
def get_bank_ledger(
    db: Session = Depends(get_db),
    service: LedgerService = Depends(get_ledger_service),
    filters: LedgerFilter = Depends(ledger_filter_params),
):
    result = service.get_bank_ledger(db, filters)
    return to_paginated(
        result,
        "Bank ledger retrieved successfully.",
        LedgerResponse.model_validate,
    )


@router.get(
    "/gst",
    summary="GST ledger",
    description="Returns paginated GST account ledger entries.",
    responses={200: {"description": "GST ledger retrieved."}, **STANDARD_RESPONSES},
)
def get_gst_ledger(
    db: Session = Depends(get_db),
    service: LedgerService = Depends(get_ledger_service),
    filters: LedgerFilter = Depends(ledger_filter_params),
):
    result = service.get_gst_ledger(db, filters)
    return to_paginated(
        result,
        "GST ledger retrieved successfully.",
        LedgerResponse.model_validate,
    )
