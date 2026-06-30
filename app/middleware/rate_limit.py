import json
import time
from collections import defaultdict
from collections.abc import Callable
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.schemas.response import error_response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app) -> None:
        super().__init__(app)
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - settings.RATE_LIMIT_WINDOW_SECONDS

        with self._lock:
            timestamps = [
                ts for ts in self._requests[client_ip] if ts >= window_start
            ]
            if len(timestamps) >= settings.RATE_LIMIT_REQUESTS:
                response = error_response(
                    message="Rate limit exceeded.",
                    errors=[
                        {
                            "field": "rate_limit",
                            "message": "Too many requests. Please try again later.",
                        }
                    ],
                )
                return JSONResponse(status_code=429, content=response.model_dump())
            timestamps.append(now)
            self._requests[client_ip] = timestamps

        return await call_next(request)
