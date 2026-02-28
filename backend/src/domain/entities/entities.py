"""Domain entities - pure data classes representing business concepts."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from src.domain.enums import ConnectionStatus, Marketplace, OrganizationRole


@dataclass
class User:
    """User entity."""

    id: UUID
    email: str
    password_hash: str
    created_at: datetime
    is_active: bool = True


@dataclass
class Organization:
    """Organization entity - represents a seller's business."""

    id: UUID
    name: str
    created_at: datetime


@dataclass
class OrganizationMember:
    """Membership linking users to organizations."""

    id: UUID
    user_id: UUID
    organization_id: UUID
    role: OrganizationRole


@dataclass
class MarketplaceConnection:
    """Connection to a marketplace API."""

    id: UUID
    organization_id: UUID
    marketplace: Marketplace
    api_key_encrypted: str
    external_account_id: str | None
    status: ConnectionStatus
    last_sync_at: datetime | None
    created_at: datetime


@dataclass
class Product:
    """Product entity - normalized from marketplace data."""

    id: UUID
    organization_id: UUID
    connection_id: UUID
    external_id: str  # SKU, nmID, offer_id etc.
    barcode: str | None
    name: str
    brand: str | None
    category: str | None
    current_price: Decimal
    raw_data: dict = field(default_factory=dict)
    updated_at: datetime | None = None


@dataclass
class ProductCost:
    """Cost structure for a product (COGS, additional costs)."""

    id: UUID
    product_id: UUID
    cogs: Decimal  # Cost of Goods Sold
    additional_costs: Decimal  # Packaging, shipping to warehouse, etc.
    effective_from: date
    effective_to: date | None  # None = currently active


@dataclass
class Sale:
    """Sale transaction entity."""

    id: UUID
    product_id: UUID
    external_order_id: str
    sale_date: date
    quantity: int
    sale_price: Decimal
    commission: Decimal
    logistics_cost: Decimal
    storage_cost: Decimal
    is_return: bool
    raw_data: dict = field(default_factory=dict)
