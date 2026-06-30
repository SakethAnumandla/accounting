from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.repositories.dependencies import get_profit_and_loss_service
from app.schemas.filters import DateRangeFilter, date_range_filter_params
from app.services.profit_and_loss_service import ProfitAndLossService

router = APIRouter(
    prefix="/profit-and-loss",
    tags=["Financial Statements"],
)


@router.get(
    "/",
    summary="Profit and loss statement",
    description="Returns the profit and loss statement for the selected date range.",
    responses={200: {"description": "Profit and loss retrieved."}, **STANDARD_RESPONSES},
)
def get_profit_and_loss(
    db: Session = Depends(get_db),
    service: ProfitAndLossService = Depends(get_profit_and_loss_service),
    filters: DateRangeFilter = Depends(date_range_filter_params),
):
    data = service.get_profit_and_loss(db, filters)
    return to_success(data, "Profit and loss retrieved successfully.")
