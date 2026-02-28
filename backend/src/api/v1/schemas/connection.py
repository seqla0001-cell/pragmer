"""Pydantic schemas for marketplace connections."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from src.domain.enums import ConnectionStatus, Marketplace


# ============== Request Schemas ==============


class ConnectionCreateRequest(BaseModel):
    """Create new marketplace connection."""

    marketplace: Marketplace
    api_key: str = Field(..., min_length=10, description="Marketplace API key")


class ConnectionUpdateRequest(BaseModel):
    """Update connection settings."""

    api_key: str | None = Field(default=None, min_length=10)
    status: ConnectionStatus | None = None


# ============== Response Schemas ==============


class ConnectionResponse(BaseModel):
    """Marketplace connection data."""

    id: UUID
    marketplace: Marketplace
    external_account_id: str | None
    status: ConnectionStatus
    last_sync_at: datetime | None
    created_at: datetime
    products_count: int = 0

    model_config = {"from_attributes": True}


class ConnectionListResponse(BaseModel):
    """List of connections."""

    items: list[ConnectionResponse]


class SyncStatusResponse(BaseModel):
    """Sync job status."""

    connection_id: UUID
    status: str
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None = None
