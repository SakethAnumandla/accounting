from app.exceptions.accounting import AccountingException


class DuplicateAccountCodeException(AccountingException):
    def __init__(self, account_code: str) -> None:
        super().__init__(
            message=f"Account code '{account_code}' already exists.",
            errors=[{"field": "account_code", "message": "Duplicate account code."}],
        )


from app.exceptions.not_found import ResourceNotFoundException


class AccountNotFoundException(ResourceNotFoundException):
    def __init__(self, account_id: int | None = None) -> None:
        message = "Account not found."
        if account_id is not None:
            message = f"Account with id {account_id} not found."
        super().__init__(message=message)


class ParentAccountNotFoundException(AccountingException):
    def __init__(self, parent_id: int) -> None:
        super().__init__(
            message=f"Parent account with id {parent_id} not found.",
            errors=[{"field": "parent_account_id", "message": "Parent does not exist."}],
        )


class InactiveParentAccountException(AccountingException):
    def __init__(self) -> None:
        super().__init__(
            message="Parent account must be active.",
            errors=[{"field": "parent_account_id", "message": "Parent is inactive."}],
        )


class InvalidParentHierarchyException(AccountingException):
    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            errors=[{"field": "parent_account_id", "message": message}],
        )


class AccountReferencedException(AccountingException):
    def __init__(self) -> None:
        super().__init__(
            message="Account cannot be deleted because it is referenced by transactions.",
        )


class SystemAccountProtectedException(AccountingException):
    def __init__(self) -> None:
        super().__init__(
            message="System accounts cannot be modified or deleted.",
        )


class AccountNotPostableException(AccountingException):
    def __init__(self, account_code: str) -> None:
        super().__init__(
            message=f"Account '{account_code}' does not allow posting.",
        )


class InactiveAccountException(AccountingException):
    def __init__(self, account_code: str) -> None:
        super().__init__(
            message=f"Account '{account_code}' is inactive.",
        )
