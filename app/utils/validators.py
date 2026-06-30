from datetime import date
from decimal import Decimal
from typing import Any

from app.exceptions import ValidationException


def ensure_non_empty_string(value: str, field_name: str) -> str:
    if not value or not value.strip():
        raise ValidationException(
            message=f"{field_name} must not be empty.",
            errors=[{"field": field_name, "message": "Value is required."}],
        )
    return value.strip()


def ensure_positive(value: Decimal | int | float, field_name: str) -> Decimal:
    decimal_value = Decimal(str(value))
    if decimal_value <= 0:
        raise ValidationException(
            message=f"{field_name} must be greater than zero.",
            errors=[{"field": field_name, "message": "Must be positive."}],
        )
    return decimal_value


def validate_date_range(
    start_date: date,
    end_date: date,
    field_prefix: str = "date",
) -> None:
    if start_date > end_date:
        raise ValidationException(
            message="Start date must be on or before end date.",
            errors=[
                {
                    "field": f"{field_prefix}_range",
                    "message": "Invalid date range.",
                }
            ],
        )


def validate_required_fields(
    data: dict[str, Any],
    required_fields: list[str],
) -> None:
    missing = [field for field in required_fields if data.get(field) in (None, "")]
    if missing:
        raise ValidationException(
            message="Required fields are missing.",
            errors=[
                {"field": field, "message": "This field is required."}
                for field in missing
            ],
        )
