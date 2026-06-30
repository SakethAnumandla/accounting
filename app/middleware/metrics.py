"""Prometheus metrics for API performance monitoring."""

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

try:
    from prometheus_client import Counter, Histogram, generate_latest

    PROMETHEUS_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    PROMETHEUS_AVAILABLE = False
    Counter = Histogram = generate_latest = None  # type: ignore


if PROMETHEUS_AVAILABLE:
    REQUEST_COUNT = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"],
    )

    REQUEST_LATENCY = Histogram(
        "http_request_duration_seconds",
        "HTTP request latency in seconds",
        ["method", "endpoint"],
        buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    )

    ERROR_COUNT = Counter(
        "http_errors_total",
        "Total HTTP error responses",
        ["method", "endpoint", "status"],
    )


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if not PROMETHEUS_AVAILABLE or request.url.path == "/metrics":
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start

        endpoint = (
            request.scope.get("route").path
            if request.scope.get("route")
            else request.url.path
        )
        method = request.method
        status = str(response.status_code)

        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
        REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)

        if response.status_code >= 400:
            ERROR_COUNT.labels(
                method=method,
                endpoint=endpoint,
                status=status,
            ).inc()

        return response


def metrics_response() -> Response:
    if not PROMETHEUS_AVAILABLE:
        return Response(
            content="prometheus_client is not installed",
            status_code=503,
            media_type="text/plain",
        )
    return Response(
        content=generate_latest(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
