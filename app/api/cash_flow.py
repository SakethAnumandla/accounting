from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.repositories.dependencies import get_cash_flow_service
from app.schemas.filters import DateRangeFilter, date_range_filter_params
from app.services.cash_flow_service import CashFlowService

router = APIRouter(
    prefix="/cash-flow",
    tags=["Financial Statements"],
)


@router.get(
    "/",
    summary="Cash flow statement",
    description="Returns the cash flow statement for the selected date range.",
    responses={200: {"description": "Cash flow retrieved."}, **STANDARD_RESPONSES},
)
def get_cash_flow(
    db: Session = Depends(get_db),
    service: CashFlowService = Depends(get_cash_flow_service),
    filters: DateRangeFilter = Depends(date_range_filter_params),
):
    data = service.get_cash_flow(db, filters)
    return to_success(data, "Cash flow retrieved successfully.")
