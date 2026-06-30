import time

from sqlalchemy import event

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


def register_query_metrics(engine) -> None:
    """Log slow database queries for monitoring and tuning."""

    @event.listens_for(engine, "before_cursor_execute")
    def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        conn.info.setdefault("query_start_time", []).append(time.perf_counter())

    @event.listens_for(engine, "after_cursor_execute")
    def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        start_stack = conn.info.get("query_start_time")
        if not start_stack:
            return
        elapsed_ms = (time.perf_counter() - start_stack.pop()) * 1000
        if elapsed_ms >= settings.SLOW_QUERY_THRESHOLD_MS:
            logger.warning(
                "Slow query (%.2f ms): %s",
                elapsed_ms,
                _truncate_sql(statement),
            )

    @event.listens_for(engine, "handle_error")
    def handle_error(exception_context):
        conn = exception_context.connection
        if conn is not None:
            conn.info["query_start_time"] = []


def _truncate_sql(statement: str, limit: int = 500) -> str:
    normalized = " ".join(statement.split())
    if len(normalized) <= limit:
        return normalized
    return f"{normalized[:limit]}..."
