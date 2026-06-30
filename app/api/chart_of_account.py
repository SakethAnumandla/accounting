from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.helpers import to_paginated, to_success
from app.api.openapi import STANDARD_RESPONSES, paginated_example, success_example
from app.db.dependencies import get_db
from app.repositories.dependencies import get_chart_of_account_service
from app.schemas.chart_of_account import (
    ChartOfAccountCreate,
    ChartOfAccountResponse,
    ChartOfAccountUpdate,
)
from app.schemas.filters import ChartOfAccountListFilter, chart_of_account_filter_params
from app.services.chart_of_account_service import ChartOfAccountService

router = APIRouter(
    prefix="/chart-of-accounts",
    tags=["Chart of Accounts"],
)

ACCOUNT_EXAMPLE = {
    "id": 1,
    "account_code": "1000",
    "account_name": "Cash",
    "description": None,
    "account_type": "ASSET",
    "normal_balance": "DEBIT",
    "parent_account_id": None,
    "level": 1,
    "allow_posting": True,
    "is_active": True,
    "is_system": False,
    "status": "ACTIVE",
    "cash_flow_category": "OPERATING",
}


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create chart of account",
    description="Creates a new account in the chart of accounts.",
    responses={
        201: {
            "description": "Account created.",
            "content": {
                "application/json": {
                    "example": success_example(ACCOUNT_EXAMPLE, "Account created successfully.")
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def create_account(
    account: ChartOfAccountCreate,
    db: Session = Depends(get_db),
    service: ChartOfAccountService = Depends(get_chart_of_account_service),
):
    result = service.create(db, account)
    return to_success(
        ChartOfAccountResponse.model_validate(result.data),
        result.message,
    )


@router.get(
    "/",
    summary="List chart of accounts",
    description="Returns a paginated, filterable list of chart of accounts.",
    responses={
        200: {
            "description": "Accounts retrieved.",
            "content": {
                "application/json": {
                    "example": paginated_example([ACCOUNT_EXAMPLE], total_records=1)
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def get_accounts(
    db: Session = Depends(get_db),
    service: ChartOfAccountService = Depends(get_chart_of_account_service),
    filters: ChartOfAccountListFilter = Depends(chart_of_account_filter_params),
):
    result = service.query(db, filters)
    return to_paginated(
        result,
        "Accounts retrieved successfully.",
        ChartOfAccountResponse.model_validate,
    )


@router.get(
    "/{account_id}",
    summary="Get chart of account",
    description="Returns a single account by ID.",
    responses={
        200: {
            "description": "Account retrieved.",
            "content": {
                "application/json": {
                    "example": success_example(ACCOUNT_EXAMPLE)
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def get_account(
    account_id: int,
    db: Session = Depends(get_db),
    service: ChartOfAccountService = Depends(get_chart_of_account_service),
):
    account = service.get_by_id(db, account_id)
    return to_success(
        ChartOfAccountResponse.model_validate(account),
        "Account retrieved successfully.",
    )


@router.put(
    "/{account_id}",
    summary="Update chart of account",
    description="Updates an existing chart of account.",
    responses={200: {"description": "Account updated."}, **STANDARD_RESPONSES},
)
def update_account(
    account_id: int,
    account: ChartOfAccountUpdate,
    db: Session = Depends(get_db),
    service: ChartOfAccountService = Depends(get_chart_of_account_service),
):
    result = service.update(db, account_id, account)
    return to_success(
        ChartOfAccountResponse.model_validate(result.data),
        result.message,
    )


@router.delete(
    "/{account_id}",
    summary="Delete chart of account",
    description="Deletes a chart of account when it has no references.",
    responses={200: {"description": "Account deleted."}, **STANDARD_RESPONSES},
)
def delete_account(
    account_id: int,
    db: Session = Depends(get_db),
    service: ChartOfAccountService = Depends(get_chart_of_account_service),
):
    result = service.delete(db, account_id)
    return to_success(result.data, result.message)
