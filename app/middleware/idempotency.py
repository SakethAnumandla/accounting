import hashlib
import json
import time
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Caches POST responses for duplicate Idempotency-Key requests."""

    def __init__(self, app) -> None:
        super().__init__(app)
        self._cache: dict[str, tuple[float, int, dict]] = {}
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method != "POST":
            return await call_next(request)

        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return await call_next(request)

        cache_key = self._build_cache_key(request, idempotency_key)
        cached = self._get_cached(cache_key)
        if cached is not None:
            status_code, payload = cached
            return JSONResponse(status_code=status_code, content=payload)

        response = await call_next(request)
        if response.status_code in {200, 201}:
            body = b""
            async for chunk in response.body_iterator:
                body += chunk
            try:
                payload = json.loads(body.decode())
            except json.JSONDecodeError:
                return Response(
                    content=body,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=response.media_type,
                )
            self._store(cache_key, response.status_code, payload)
            return JSONResponse(
                status_code=response.status_code,
                content=payload,
                headers=dict(response.headers),
            )
        return response

    def _build_cache_key(self, request: Request, idempotency_key: str) -> str:
        raw = f"{request.method}:{request.url.path}:{idempotency_key}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def _get_cached(self, cache_key: str) -> tuple[int, dict] | None:
        now = time.time()
        with self._lock:
            self._purge_expired(now)
            entry = self._cache.get(cache_key)
            if entry is None:
                return None
            _, status_code, payload = entry
            return status_code, payload

    def _store(self, cache_key: str, status_code: int, payload: dict) -> None:
        with self._lock:
            self._cache[cache_key] = (
                time.time(),
                status_code,
                payload,
            )

    def _purge_expired(self, now: float) -> None:
        ttl = settings.IDEMPOTENCY_TTL_SECONDS
        expired = [
            key
            for key, (created_at, _, _) in self._cache.items()
            if now - created_at > ttl
        ]
        for key in expired:
            del self._cache[key]
