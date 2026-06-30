from enum import Enum
from typing import Any

from sqlalchemy.orm import Query


class FilterOperator(str, Enum):
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    LIKE = "like"
    ILIKE = "ilike"
    IN = "in"


def build_filter(
    field: Any,
    operator: FilterOperator,
    value: Any,
) -> Any:
    if operator == FilterOperator.EQ:
        return field == value
    if operator == FilterOperator.NE:
        return field != value
    if operator == FilterOperator.GT:
        return field > value
    if operator == FilterOperator.GTE:
        return field >= value
    if operator == FilterOperator.LT:
        return field < value
    if operator == FilterOperator.LTE:
        return field <= value
    if operator == FilterOperator.LIKE:
        return field.like(value)
    if operator == FilterOperator.ILIKE:
        return field.ilike(value)
    if operator == FilterOperator.IN:
        return field.in_(value)

    raise ValueError(f"Unsupported filter operator: {operator}")


def apply_filters(
    query: Query,
    filters: list[tuple[Any, FilterOperator, Any]],
) -> Query:
    for field, operator, value in filters:
        if value is None:
            continue
        query = query.filter(build_filter(field, operator, value))
    return query
