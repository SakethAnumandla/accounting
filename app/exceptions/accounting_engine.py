from app.exceptions.accounting import AccountingException


class LockedAccountException(AccountingException):
    def __init__(self, account_code: str) -> None:
        super().__init__(
            message=f"Account '{account_code}' is locked and cannot be used.",
        )


class ParentAccountPostingException(AccountingException):
    def __init__(self, account_code: str) -> None:
        super().__init__(
            message=(
                f"Account '{account_code}' is a parent account "
                "and cannot receive postings."
            ),
        )


class ParentAccountDeleteException(AccountingException):
    def __init__(self) -> None:
        super().__init__(
            message="Cannot delete an account that has child accounts.",
        )


class ClosedPeriodException(AccountingException):
    def __init__(self, message: str = "Accounting period is closed.") -> None:
        super().__init__(message=message)


class ClosedFiscalYearException(AccountingException):
    def __init__(self) -> None:
        super().__init__(message="Fiscal year is closed.")


class ImmutableJournalException(AccountingException):
    def __init__(self, action: str = "modified") -> None:
        super().__init__(
            message=f"Posted journals are immutable and cannot be {action}.",
        )


class NegativeAmountException(AccountingException):
    def __init__(self, line_number: int) -> None:
        super().__init__(
            message=f"Line {line_number} cannot have negative amounts.",
            errors=[{"field": f"line_{line_number}", "message": "Negative not allowed."}],
        )


class EmptyJournalException(AccountingException):
    def __init__(self) -> None:
        super().__init__(message="Journal must contain at least one line.")
