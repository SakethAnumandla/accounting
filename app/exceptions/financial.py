from app.exceptions.accounting import AccountingException
from app.exceptions.not_found import ResourceNotFoundException
from app.exceptions.validation import ValidationException


class TrialBalanceMismatchException(AccountingException):
    def __init__(self, total_debit, total_credit) -> None:
        super().__init__(
            message="Trial balance totals do not match.",
            errors=[
                {
                    "field": "totals",
                    "message": f"Debit {total_debit} != Credit {total_credit}.",
                }
            ],
        )


class BalanceSheetMismatchException(AccountingException):
    def __init__(self, assets, liabilities_equity) -> None:
        super().__init__(
            message="Balance sheet equation does not balance.",
            errors=[
                {
                    "field": "equation",
                    "message": (
                        f"Assets {assets} != Liabilities + Equity {liabilities_equity}."
                    ),
                }
            ],
        )


class InvalidDateRangeException(ValidationException):
    def __init__(self) -> None:
        super().__init__(
            message="Start date must be on or before end date.",
            errors=[{"field": "date_range", "message": "Invalid date range."}],
        )


class AttachmentNotFoundException(ResourceNotFoundException):
    def __init__(self, attachment_id: int | None = None) -> None:
        message = "Attachment not found."
        if attachment_id is not None:
            message = f"Attachment with id {attachment_id} not found."
        super().__init__(message=message)


class InvalidFileException(ValidationException):
    def __init__(self, message: str) -> None:
        super().__init__(message=message)
