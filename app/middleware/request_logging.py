from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logger import get_access_logger

access_logger = get_access_logger()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = getattr(request.state, "request_id", "-")
        client_host = request.client.host if request.client else "-"

        access_logger.info(
            "request_started | request_id=%s method=%s path=%s client=%s",
            request_id,
            request.method,
            request.url.path,
            client_host,
        )

        response = await call_next(request)
        process_time = response.headers.get("X-Process-Time", "-")

        access_logger.info(
            "request_completed | request_id=%s method=%s path=%s status=%s duration=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            process_time,
        )

        return response
