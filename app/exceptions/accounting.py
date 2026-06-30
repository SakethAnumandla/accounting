from app.exceptions.base import AppException


class AccountingException(AppException):
    """Raised for accounting rule violations and business logic errors."""

    def __init__(
        self,
        message: str,
        errors: list | None = None,
    ) -> None:
        super().__init__(message, status_code=400, errors=errors)
