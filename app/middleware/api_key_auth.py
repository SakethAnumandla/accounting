"""API-key authentication middleware for public deployments."""

from __future__ import annotations

import hmac
import secrets

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.schemas.response import error_response

# Paths that remain public even when API_KEY is configured.
PUBLIC_PATH_PREFIXES = (
    "/",
    "/health",
    "/metrics",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/favicon.ico",
)


def _is_public_path(path: str) -> bool:
    if path == "/":
        return True
    return any(
        path == prefix or path.startswith(f"{prefix}/")
        for prefix in PUBLIC_PATH_PREFIXES
        if prefix != "/"
    )


def _extract_api_key(request: Request) -> str | None:
    header_key = request.headers.get("x-api-key")
    if header_key:
        return header_key.strip()

    auth = request.headers.get("authorization")
    if not auth:
        return None
    scheme, _, value = auth.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    if scheme.lower() == "apikey" and value.strip():
        return value.strip()
    return None


def _keys_match(provided: str, expected: str) -> bool:
    if len(provided) != len(expected):
        # Keep compare_digest usage constant-time when lengths differ.
        secrets.compare_digest(provided, provided)
        return False
    return hmac.compare_digest(provided, expected)


class ApiKeyAuthMiddleware(BaseHTTPMiddleware):
    """
    When API_KEY is set, require X-API-Key or Authorization: Bearer <key>.

    Also accepts optional tenant headers:
    - X-Company-Id (must match COMPANY_ID when configured)
    - X-User-Id (stored on request.state for audit)
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        user_id = request.headers.get("x-user-id")
        if user_id:
            request.state.user_id = user_id

        company_header = request.headers.get("x-company-id")
        if company_header:
            request.state.company_id = company_header

        if settings.COMPANY_ID and company_header:
            if str(company_header).strip() != str(settings.COMPANY_ID).strip():
                return JSONResponse(
                    status_code=403,
                    content=error_response(
                        message="Company mismatch.",
                        errors=[
                            {
                                "field": "X-Company-Id",
                                "message": "Header does not match configured company.",
                            }
                        ],
                    ).model_dump(),
                )

        expected = (settings.API_KEY or "").strip()
        if not expected:
            return await call_next(request)

        if request.method == "OPTIONS" or _is_public_path(path):
            return await call_next(request)

        provided = _extract_api_key(request)
        if not provided or not _keys_match(provided, expected):
            return JSONResponse(
                status_code=401,
                content=error_response(
                    message="Unauthorized.",
                    errors=[
                        {
                            "field": "X-API-Key",
                            "message": "Valid API key required.",
                        }
                    ],
                ).model_dump(),
            )

        request.state.authenticated = True
        return await call_next(request)
