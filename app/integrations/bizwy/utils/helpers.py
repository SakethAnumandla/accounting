from collections.abc import Iterator, Mapping
from decimal import Decimal
from typing import Any


def safe_get(data: Mapping[str, Any] | None, *keys: str, default: Any = None) -> Any:
    """Traverse nested mappings without raising KeyError."""
    current: Any = data
    for key in keys:
        if not isinstance(current, Mapping) or key not in current:
            return default
        current = current[key]
    return current


def chunk_list(items: list[Any], size: int) -> Iterator[list[Any]]:
    """Yield fixed-size chunks from a list."""
    if size <= 0:
        raise ValueError("Chunk size must be greater than zero.")
    for index in range(0, len(items), size):
        yield items[index : index + size]


def normalize_string(value: Any, *, default: str = "") -> str:
    """Convert a value to a stripped string."""
    if value is None:
        return default
    return str(value).strip()


def build_reference_number(prefix: str, source_id: str | int) -> str:
    """Build a consistent external reference number."""
    return f"{prefix}-{source_id}"


def to_decimal_amount(value: Any, *, default: Decimal | None = None) -> Decimal:
    """Parse a numeric value into Decimal for journal lines."""
    if value is None:
        if default is not None:
            return default
        return Decimal("0.00")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def extract_records(payload: dict[str, Any] | list[Any]) -> list[dict[str, Any]]:
    """
    Normalize Bizwy list responses into a flat record list.
    Supports raw lists or paginated envelopes with data/items/results keys.
    """
    if isinstance(payload, list):
        return [record for record in payload if isinstance(record, dict)]

    for key in ("data", "items", "results", "records"):
        value = payload.get(key)
        if isinstance(value, list):
            return [record for record in value if isinstance(record, dict)]

    return []
