from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.api.openapi import STANDARD_RESPONSES, success_example
from app.core.config import settings
from app.db.health import check_database
from app.schemas.response import error_response, success_response

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get(
    "/",
    summary="Health check",
    description="Returns service health status and application metadata.",
    responses={
        200: {
            "description": "Service is healthy.",
            "content": {
                "application/json": {
                    "example": success_example(
                        {"status": "healthy", "service": "Accounting Engine", "version": "1.0.0"}
                    )
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def health():
    db_ok, db_status = check_database()
    return success_response(
        data={
            "status": "healthy" if db_ok else "degraded",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
            "database": db_status,
        },
        message="Service is healthy." if db_ok else "Service is running but database is unavailable.",
    )


@router.get(
    "/live",
    summary="Liveness probe",
    description="Returns 200 when the application process is running.",
    responses={200: {"description": "Process is alive."}},
)
def liveness():
    return success_response(
        data={"status": "alive"},
        message="Application is live.",
    )


@router.get(
    "/ready",
    summary="Readiness probe",
    description="Returns 200 only when the application can serve traffic (database connected).",
    responses={200: {"description": "Ready to serve traffic."}, 503: {"description": "Not ready."}},
)
def readiness():
    db_ok, db_status = check_database()
    if not db_ok:
        response = error_response(
            message="Service is not ready.",
            errors=[{"field": "database", "message": db_status}],
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=response.model_dump(),
        )

    return success_response(
        data={
            "status": "ready",
            "database": db_status,
            "environment": settings.APP_ENV,
        },
        message="Service is ready.",
    )
