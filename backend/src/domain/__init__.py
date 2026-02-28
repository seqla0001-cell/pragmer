"""Domain layer module - pure business logic with no external dependencies."""

from src.domain.calculators import (
    BreakEvenCalculator,
    BreakEvenResult,
    ProductProfitSummary,
    ProfitCalculator,
    SaleMetrics,
)
from src.domain.entities import (
    MarketplaceConnection,
    Organization,
    OrganizationMember,
    Product,
    ProductCost,
    Sale,
    User,
)
from src.domain.enums import (
    ConnectionStatus,
    Marketplace,
    OrganizationRole,
    SyncStatus,
    SyncType,
)
from src.domain.value_objects import CommissionRate, Margin, Money

__all__ = [
    # Entities
    "User",
    "Organization",
    "OrganizationMember",
    "MarketplaceConnection",
    "Product",
    "ProductCost",
    "Sale",
    # Enums
    "Marketplace",
    "ConnectionStatus",
    "SyncStatus",
    "SyncType",
    "OrganizationRole",
    # Value Objects
    "Money",
    "Margin",
    "CommissionRate",
    # Calculators
    "ProfitCalculator",
    "SaleMetrics",
    "ProductProfitSummary",
    "BreakEvenCalculator",
    "BreakEvenResult",
]
