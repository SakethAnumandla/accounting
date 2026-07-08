from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.router import api_router
from app.core.cache import cache_clear
from app.core.config import settings
from app.core.logger import get_logger
from app.exceptions import AppException
from app.handlers import (
    app_exception_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.jobs.runner import shutdown_jobs
from app.middleware import (
    ApiKeyAuthMiddleware,
    AuditContextMiddleware,
    ExceptionMiddleware,
    IdempotencyMiddleware,
    ProcessingTimeMiddleware,
    RateLimitMiddleware,
    RequestIDMiddleware,
    RequestLoggingMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.middleware.metrics import PrometheusMiddleware, metrics_response
from app.schemas.response import success_response

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)
    if settings.AUTO_SEED_COA:
        from app.db.session import SessionLocal
        from app.services.coa_seed_service import CoaSeedService

        db = SessionLocal()
        try:
            result = CoaSeedService().seed(db)
            logger.info(
                "COA seed: created=%s skipped=%s mappings_created=%s",
                result.accounts_created,
                result.accounts_skipped,
                result.mappings_created,
            )
        except Exception:
            logger.exception("COA auto-seed failed")
            db.rollback()
        finally:
            db.close()
    yield
    shutdown_jobs()
    cache_clear()
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
    description=(
        "Production-grade accounting engine REST API with standardized responses, "
        "pagination, filtering, sorting, and audit logging."
    ),
)
if "*" not in settings.TRUSTED_HOSTS:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.TRUSTED_HOSTS,
    )

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)
app.add_middleware(
    RequestSizeLimitMiddleware,
    max_body_size=settings.MAX_REQUEST_BODY_SIZE,
)
app.add_middleware(SecurityHeadersMiddleware)
if settings.METRICS_ENABLED:
    app.add_middleware(PrometheusMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(IdempotencyMiddleware)
app.add_middleware(ExceptionMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(AuditContextMiddleware)
app.add_middleware(ApiKeyAuthMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(ProcessingTimeMiddleware)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(api_router)


@app.get("/", tags=["Health"], include_in_schema=False)
def root():
    return success_response(
        data={
            "version": settings.APP_VERSION,
        },
        message="Accounting Engine API is running.",
    )


if settings.METRICS_ENABLED:

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return metrics_response()
