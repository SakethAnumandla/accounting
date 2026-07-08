from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.repositories.dependencies import get_balance_sheet_service
from app.schemas.filters import DateRangeFilter, date_range_filter_params
from app.services.balance_sheet_service import BalanceSheetService

router = APIRouter(
    prefix="/balance-sheet",
    tags=["Financial Statements"],
)


@router.get(
    "/",
    summary="Balance sheet",
    description=(
        "Returns the balance sheet as of end_date (or current balances if "
        "omitted). Unclosed P&L is rolled into Current Year Earnings so the "
        "accounting equation balances."
    ),
    responses={200: {"description": "Balance sheet retrieved."}, **STANDARD_RESPONSES},
)
def get_balance_sheet(
    db: Session = Depends(get_db),
    service: BalanceSheetService = Depends(get_balance_sheet_service),
    filters: DateRangeFilter = Depends(date_range_filter_params),
):
    data = service.get_balance_sheet(db, filters)
    return to_success(data, "Balance sheet retrieved successfully.")
