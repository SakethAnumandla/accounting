from typing import Any, Literal

from sqlalchemy import asc, desc


def resolve_order_by(
    model: Any,
    sort_field: str | None,
    order: Literal["asc", "desc"],
    *,
    default: Any,
    allowed_fields: dict[str, Any],
) -> Any:
    column = allowed_fields.get(sort_field) if sort_field else None
    if column is None:
        column = default
    return desc(column) if order == "desc" else asc(column)
