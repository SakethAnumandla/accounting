from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.repositories.dependencies import get_trial_balance_service
from app.schemas.filters import DateRangeFilter, date_range_filter_params
from app.services.trial_balance_service import TrialBalanceService

router = APIRouter(
    prefix="/trial-balance",
    tags=["Trial Balance"],
)


@router.get(
    "/",
    summary="Trial balance",
    description="Returns the trial balance for the selected date range.",
    responses={200: {"description": "Trial balance retrieved."}, **STANDARD_RESPONSES},
)
def get_trial_balance(
    db: Session = Depends(get_db),
    service: TrialBalanceService = Depends(get_trial_balance_service),
    filters: DateRangeFilter = Depends(date_range_filter_params),
):
    data = service.get_trial_balance(db, filters)
    return to_success(data, "Trial balance retrieved successfully.")
