"""Pydantic schemas for products and costs."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


# ============== Request Schemas ==============


class ProductCostRequest(BaseModel):
    """Set product cost (COGS)."""

    cogs: Decimal = Field(..., ge=0, description="Cost of goods sold per unit")
    additional_costs: Decimal = Field(default=Decimal("0"), ge=0, description="Extra costs per unit")
    effective_from: date | None = Field(default=None, description="Start date for this cost")


class ProductFilterParams(BaseModel):
    """Product list filter parameters."""

    search: str | None = None
    category: str | None = None
    has_cost: bool | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


# ============== Response Schemas ==============


class ProductCostResponse(BaseModel):
    """Product cost data."""

    id: UUID
    cogs: Decimal
    additional_costs: Decimal
    effective_from: date
    effective_to: date | None

    model_config = {"from_attributes": True}


class ProductResponse(BaseModel):
    """Product data response."""

    id: UUID
    external_id: str
    barcode: str | None
    name: str
    brand: str | None
    category: str | None
    current_price: Decimal
    updated_at: datetime | None
    current_cost: ProductCostResponse | None = None

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    """Paginated product list."""

    items: list[ProductResponse]
    total: int
    limit: int
    offset: int


class ProductWithAnalytics(BaseModel):
    """Product with calculated analytics."""

    product: ProductResponse
    total_sales: int
    total_returns: int
    revenue: Decimal
    gross_profit: Decimal
    margin_percent: Decimal
    min_break_even_price: Decimal | None = None
