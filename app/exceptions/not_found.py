from app.exceptions.base import AppException


class ResourceNotFoundException(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(
        self,
        message: str = "Resource not found.",
        errors: list | None = None,
    ) -> None:
        super().__init__(message, status_code=404, errors=errors)
