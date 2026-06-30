from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.helpers import to_success
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.repositories.dependencies import get_dashboard_service
from app.services.dashboard_service import DashboardService

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


@router.get(
    "/",
    summary="Dashboard overview",
    description="Returns aggregated dashboard metrics and summaries.",
    responses={200: {"description": "Dashboard retrieved."}, **STANDARD_RESPONSES},
)
def get_dashboard(
    db: Session = Depends(get_db),
    service: DashboardService = Depends(get_dashboard_service),
):
    data = service.get_dashboard(db)
    return to_success(data, "Dashboard retrieved successfully.")
