"""Custom exception classes for the application."""

from typing import Any


class PragmerException(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


# ============== Domain Exceptions ==============


class DomainException(PragmerException):
    """Base exception for domain layer errors."""

    pass


class EntityNotFoundError(DomainException):
    """Raised when an entity is not found."""

    def __init__(self, entity_type: str, entity_id: str):
        super().__init__(
            message=f"{entity_type} with id '{entity_id}' not found",
            details={"entity_type": entity_type, "entity_id": entity_id},
        )


class ValidationError(DomainException):
    """Raised when domain validation fails."""

    pass


class CalculationError(DomainException):
    """Raised when a calculation cannot be performed."""

    pass


# ============== Infrastructure Exceptions ==============


class InfrastructureException(PragmerException):
    """Base exception for infrastructure layer errors."""

    pass


class DatabaseError(InfrastructureException):
    """Raised when a database operation fails."""

    pass


class ExternalAPIError(InfrastructureException):
    """Raised when an external API call fails."""

    def __init__(
        self,
        service: str,
        message: str,
        status_code: int | None = None,
        response_body: str | None = None,
    ):
        super().__init__(
            message=f"{service} API error: {message}",
            details={
                "service": service,
                "status_code": status_code,
                "response_body": response_body,
            },
        )
        self.service = service
        self.status_code = status_code


class ConnectorError(InfrastructureException):
    """Raised when a marketplace connector fails."""

    def __init__(self, marketplace: str, message: str, original_error: Exception | None = None):
        super().__init__(
            message=f"[{marketplace}] {message}",
            details={"marketplace": marketplace, "original_error": str(original_error)},
        )
        self.marketplace = marketplace
        self.original_error = original_error


# ============== Application Exceptions ==============


class ApplicationException(PragmerException):
    """Base exception for application layer errors."""

    pass


class AuthenticationError(ApplicationException):
    """Raised when authentication fails."""

    pass


class AuthorizationError(ApplicationException):
    """Raised when user doesn't have permission."""

    pass


class SyncError(ApplicationException):
    """Raised when data synchronization fails."""

    def __init__(self, connection_id: str, message: str, sync_type: str | None = None):
        super().__init__(
            message=message,
            details={"connection_id": connection_id, "sync_type": sync_type},
        )
        self.connection_id = connection_id
        self.sync_type = sync_type
