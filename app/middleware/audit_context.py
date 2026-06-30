from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.audit.context import RequestAuditContext, bind_request_context, reset_request_context


class AuditContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = getattr(request.state, "request_id", None)
        ip_address = request.client.host if request.client else None
        user_id = getattr(request.state, "user_id", None)

        token = bind_request_context(
            RequestAuditContext(
                request_id=request_id,
                ip_address=ip_address,
                user_id=user_id,
            )
        )
        try:
            return await call_next(request)
        finally:
            reset_request_context(token)
