from app.exceptions.base import AppException


class ValidationException(AppException):
    """Raised when request or domain validation fails."""

    def __init__(
        self,
        message: str = "Validation failed.",
        errors: list | None = None,
    ) -> None:
        super().__init__(message, status_code=422, errors=errors)
