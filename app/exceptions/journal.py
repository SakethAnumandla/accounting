from app.exceptions.accounting import AccountingException
from app.exceptions.not_found import ResourceNotFoundException
from app.exceptions.validation import ValidationException


class JournalNotFoundException(ResourceNotFoundException):
    def __init__(self, journal_id: int | None = None) -> None:
        message = "Journal not found."
        if journal_id is not None:
            message = f"Journal with id {journal_id} not found."
        super().__init__(message=message)


class JournalNotBalancedException(AccountingException):
    def __init__(self) -> None:
        super().__init__(
            message="Total debit must be equal to total credit.",
            errors=[{"field": "journal_lines", "message": "Journal is not balanced."}],
        )


class JournalMinimumLinesException(ValidationException):
    def __init__(self) -> None:
        super().__init__(
            message="Journal must have at least two lines.",
            errors=[{"field": "journal_lines", "message": "Minimum two lines required."}],
        )


class JournalNotDraftException(AccountingException):
    def __init__(self, action: str = "modified") -> None:
        super().__init__(
            message=f"Only draft journals can be {action}.",
        )


class JournalAlreadyPostedException(AccountingException):
    def __init__(self) -> None:
        super().__init__(message="Journal has already been posted.")


class JournalAlreadyReversedException(AccountingException):
    def __init__(self) -> None:
        super().__init__(message="Journal has already been reversed.")


class JournalNotPostedException(AccountingException):
    def __init__(self) -> None:
        super().__init__(message="Only posted journals can be reversed.")


class InvalidJournalLineException(ValidationException):
    def __init__(self, message: str, line_number: int | None = None) -> None:
        errors = []
        if line_number is not None:
            errors.append({"field": f"line_{line_number}", "message": message})
        super().__init__(message=message, errors=errors or None)


class DuplicateJournalLineException(ValidationException):
    def __init__(self) -> None:
        super().__init__(
            message="Duplicate journal lines detected.",
            errors=[{"field": "journal_lines", "message": "Lines must be unique."}],
        )


class ZeroAmountLineException(ValidationException):
    def __init__(self, line_number: int) -> None:
        super().__init__(
            message=f"Line {line_number} must have a debit or credit amount.",
            errors=[{"field": f"line_{line_number}", "message": "Zero amount not allowed."}],
        )


class InvalidReferenceException(ValidationException):
    def __init__(self) -> None:
        super().__init__(
            message="Reference number is invalid.",
            errors=[{"field": "reference_number", "message": "Invalid reference."}],
        )
