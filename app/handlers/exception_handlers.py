from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logger import get_logger
from app.exceptions import AppException
from app.schemas.response import error_response

logger = get_logger(__name__)


async def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    logger.warning(
        "Application exception: %s | path=%s",
        exc.message,
        request.url.path,
    )
    response = error_response(message=exc.message, errors=exc.errors)
    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(),
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    errors = [
        {
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    logger.warning(
        "Request validation failed | path=%s errors=%s",
        request.url.path,
        errors,
    )
    response = error_response(
        message="Validation failed.",
        errors=errors,
    )
    return JSONResponse(
        status_code=422,
        content=response.model_dump(),
    )


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "Request failed."
    errors = exc.detail if isinstance(exc.detail, list) else []

    if isinstance(exc.detail, dict):
        message = exc.detail.get("message", message)
        errors = exc.detail.get("errors", [])

    response = error_response(message=message, errors=errors)
    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(),
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception(
        "Unhandled exception | path=%s",
        request.url.path,
    )
    response = error_response(
        message="An unexpected error occurred.",
    )
    return JSONResponse(
        status_code=500,
        content=response.model_dump(),
    )
