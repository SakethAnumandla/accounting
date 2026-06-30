from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.logger import get_logger
from app.exceptions import AppException
from app.schemas.response import error_response

logger = get_logger(__name__)


class ExceptionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            return await call_next(request)
        except (AppException, StarletteHTTPException):
            raise
        except Exception:
            request_id = getattr(request.state, "request_id", "-")
            logger.exception(
                "Middleware caught unhandled exception | request_id=%s path=%s",
                request_id,
                request.url.path,
            )
            response = error_response(message="An unexpected error occurred.")
            return JSONResponse(
                status_code=500,
                content=response.model_dump(),
            )
