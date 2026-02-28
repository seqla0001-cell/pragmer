"""Sync and connection status enums."""

from enum import StrEnum


class ConnectionStatus(StrEnum):
    """Marketplace connection status."""

    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"


class SyncStatus(StrEnum):
    """Sync job status."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class SyncType(StrEnum):
    """Types of data synchronization."""

    PRODUCTS = "products"
    SALES = "sales"
    COMMISSIONS = "commissions"
    FULL = "full"


class OrganizationRole(StrEnum):
    """User role within an organization."""

    OWNER = "owner"
    ADMIN = "admin"
    VIEWER = "viewer"
