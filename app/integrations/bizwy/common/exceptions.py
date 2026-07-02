"""
Bizwy Integration Exceptions

All exceptions raised inside the Bizwy Integration Layer
must inherit from IntegrationException.
"""


class IntegrationException(Exception):
    """Base exception for all integration errors."""

    def __init__(
        self,
        message: str,
        error_code: str = "INTEGRATION_ERROR",
    ):
        self.message = message
        self.error_code = error_code
        super().__init__(message)


class APIConnectionException(IntegrationException):
    """Raised when the Bizwy API cannot be reached."""

    def __init__(
        self,
        message: str = "Unable to connect to Bizwy API.",
    ):
        super().__init__(
            message=message,
            error_code="API_CONNECTION_ERROR",
        )


class APIRequestException(IntegrationException):
    """Raised when Bizwy API returns an unexpected response."""

    def __init__(
        self,
        message: str = "Invalid response received from Bizwy API.",
    ):
        super().__init__(
            message=message,
            error_code="API_REQUEST_ERROR",
        )


class AuthenticationException(IntegrationException):
    """Reserved for future service-to-service authentication."""

    def __init__(
        self,
        message: str = "Authentication failed.",
    ):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_ERROR",
        )


class ValidationException(IntegrationException):
    """Raised when incoming Bizwy data fails validation."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
        )


class MappingException(IntegrationException):
    """Raised when accounting account mapping fails."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="ACCOUNT_MAPPING_ERROR",
        )


class SyncException(IntegrationException):
    """Raised when synchronization fails."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="SYNC_ERROR",
        )


class DuplicateSyncException(IntegrationException):
    """Raised when a record has already been synchronized."""

    def __init__(
        self,
        message: str = "Record already synchronized.",
    ):
        super().__init__(
            message=message,
            error_code="DUPLICATE_SYNC",
        )


class EventProcessingException(IntegrationException):
    """Raised when Accounting Event processing fails."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="EVENT_PROCESSING_ERROR",
        )


class JournalCreationException(IntegrationException):
    """Raised when journal creation fails."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="JOURNAL_CREATION_ERROR",
        )


class LedgerPostingException(IntegrationException):
    """Raised when ledger posting fails."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="LEDGER_POSTING_ERROR",
        )


class ConfigurationException(IntegrationException):
    """Raised when integration configuration is invalid."""

    def __init__(
        self,
        message: str,
    ):
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
        )
