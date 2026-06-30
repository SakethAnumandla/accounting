from datetime import date, datetime
from decimal import Decimal
from typing import Any


def format_currency(value: Decimal | int | float | None) -> str:
    if value is None:
        return "0.00"
    return f"{Decimal(str(value)):,.2f}"


def format_date(value: date | datetime | None) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return value.strftime("%Y-%m-%d")


def format_report_period(
    start_date: date | None,
    end_date: date | None,
    as_of_date: date | None = None,
) -> str:
    if as_of_date:
        return f"As of {format_date(as_of_date)}"
    if start_date and end_date:
        return f"{format_date(start_date)} to {format_date(end_date)}"
    if start_date:
        return f"From {format_date(start_date)}"
    if end_date:
        return f"Through {format_date(end_date)}"
    return "All dates"


def row_to_dict(row: Any, columns: list[str]) -> dict[str, Any]:
    if hasattr(row, "_mapping"):
        return {col: row._mapping.get(col) for col in columns}
    return {col: getattr(row, col, None) for col in columns}


def sort_key_for_order(column: str, order: str):
    def _key(item):
        value = getattr(item, column, None)
        if value is None and isinstance(item, dict):
            value = item.get(column)
        return value

    return _key, order == "desc"
