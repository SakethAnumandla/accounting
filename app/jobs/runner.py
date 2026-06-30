from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Callable

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

_executor: ThreadPoolExecutor | None = None


def get_executor() -> ThreadPoolExecutor:
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(
            max_workers=4,
            thread_name_prefix="accounting-job",
        )
    return _executor


def submit_job(name: str, func: Callable[..., Any], *args, **kwargs) -> Future | None:
    if not settings.BACKGROUND_JOBS_ENABLED:
        logger.info("Background jobs disabled; running inline: %s", name)
        return None

    logger.info("Submitting background job: %s", name)
    return get_executor().submit(func, *args, **kwargs)


def shutdown_jobs() -> None:
    global _executor
    if _executor is not None:
        _executor.shutdown(wait=False, cancel_futures=True)
        _executor = None
