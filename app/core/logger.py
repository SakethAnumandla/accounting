import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import settings

_LOGGERS: dict[str, logging.Logger] = {}
_CONFIGURED = False

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def _ensure_log_dir() -> Path:
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def _build_file_handler(
    log_path: Path,
    level: int,
) -> RotatingFileHandler:
    handler = RotatingFileHandler(
        log_path,
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    return handler


def _configure_root_logger() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return

    log_dir = _ensure_log_dir()

    root_logger = logging.getLogger("app")
    root_logger.setLevel(settings.LOG_LEVEL)
    root_logger.propagate = False

    if not root_logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(settings.LOG_LEVEL)
        console_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

        application_handler = _build_file_handler(
            log_dir / "application.log",
            logging.DEBUG,
        )
        error_handler = _build_file_handler(
            log_dir / "error.log",
            logging.ERROR,
        )

        root_logger.addHandler(console_handler)
        root_logger.addHandler(application_handler)
        root_logger.addHandler(error_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a shared application logger for the given module."""
    _configure_root_logger()

    if name not in _LOGGERS:
        logger = logging.getLogger(name if name.startswith("app") else f"app.{name}")
        logger.setLevel(settings.LOG_LEVEL)
        _LOGGERS[name] = logger

    return _LOGGERS[name]


def get_access_logger() -> logging.Logger:
    """Return the dedicated access logger writing to access.log."""
    _ensure_log_dir()
    logger = logging.getLogger("app.access")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        access_handler = _build_file_handler(
            Path(settings.LOG_DIR) / "access.log",
            logging.INFO,
        )
        logger.addHandler(access_handler)

    return logger
