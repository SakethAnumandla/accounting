import json
import time
from threading import Lock
from typing import Any, Callable, TypeVar

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T")

_redis_client = None


def _get_redis():
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        import redis

        client = redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
        )
        client.ping()
        _redis_client = client
        return _redis_client
    except Exception as exc:
        _redis_client = None
        logger.warning("Redis unavailable, falling back to memory cache: %s", exc)
        return None


class TTLCache:
    """Thread-safe in-memory TTL cache."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = Lock()

    def get(self, key: str) -> Any | None:
        now = time.time()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at <= now:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        with self._lock:
            self._store[key] = (time.time() + ttl_seconds, value)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def get_or_set(
        self,
        key: str,
        factory: Callable[[], T],
        ttl_seconds: int,
    ) -> T:
        cached = self.get(key)
        if cached is not None:
            return cached
        value = factory()
        self.set(key, value, ttl_seconds)
        return value


_memory_cache = TTLCache()


def _redis_get(key: str) -> Any | None:
    client = _get_redis()
    if client is None:
        return None
    raw = client.get(f"cache:{key}")
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _redis_set(key: str, value: Any, ttl_seconds: int) -> None:
    client = _get_redis()
    if client is None:
        return
    client.setex(f"cache:{key}", ttl_seconds, json.dumps(value, default=str))


def _redis_delete(key: str) -> None:
    if not settings.CACHE_ENABLED or settings.CACHE_BACKEND != "redis":
        return
    client = _get_redis()
    if client is None:
        return
    try:
        client.delete(f"cache:{key}")
    except Exception as exc:
        logger.warning("Redis delete failed for key %s: %s", key, exc)


def cache_get(key: str) -> Any | None:
    if not settings.CACHE_ENABLED:
        return None
    if settings.CACHE_BACKEND == "redis":
        value = _redis_get(key)
        if value is not None:
            return value
    return _memory_cache.get(key)


def cache_set(key: str, value: Any, ttl_seconds: int) -> None:
    if not settings.CACHE_ENABLED:
        return
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    if settings.CACHE_BACKEND == "redis":
        _redis_set(key, value, ttl_seconds)
    _memory_cache.set(key, value, ttl_seconds)


def cache_delete(key: str) -> None:
    if not settings.CACHE_ENABLED:
        return
    _redis_delete(key)
    _memory_cache.delete(key)


def cache_clear() -> None:
    _memory_cache.clear()


def cached(
    key: str,
    ttl_seconds: int,
    factory: Callable[[], T],
) -> T:
    if not settings.CACHE_ENABLED:
        return factory()
    hit = cache_get(key)
    if hit is not None:
        return hit
    value = factory()
    cache_set(key, value, ttl_seconds)
    return value
