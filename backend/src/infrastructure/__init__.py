"""Infrastructure layer module exports."""

from src.infrastructure.connectors import (
    ConnectorCommissions,
    ConnectorProduct,
    ConnectorRegistry,
    ConnectorSale,
    MarketplaceConnector,
    WildberriesConnector,
)
from src.infrastructure.database import (
    Base,
    MarketplaceConnectionModel,
    OrganizationMemberModel,
    OrganizationModel,
    ProductCostModel,
    ProductModel,
    SaleModel,
    SyncLogModel,
    UserModel,
    async_session_factory,
    engine,
    get_session,
    get_session_context,
)
from src.infrastructure.repositories import (
    BaseRepository,
    ConnectionRepository,
    OrganizationMemberRepository,
    OrganizationRepository,
    ProductCostRepository,
    ProductRepository,
    SaleRepository,
    UserRepository,
)

__all__ = [
    # Database
    "Base",
    "UserModel",
    "OrganizationModel",
    "OrganizationMemberModel",
    "MarketplaceConnectionModel",
    "ProductModel",
    "ProductCostModel",
    "SaleModel",
    "SyncLogModel",
    "engine",
    "async_session_factory",
    "get_session",
    "get_session_context",
    # Repositories
    "BaseRepository",
    "UserRepository",
    "OrganizationRepository",
    "OrganizationMemberRepository",
    "ProductRepository",
    "ProductCostRepository",
    "SaleRepository",
    "ConnectionRepository",
    # Connectors
    "MarketplaceConnector",
    "ConnectorProduct",
    "ConnectorSale",
    "ConnectorCommissions",
    "ConnectorRegistry",
    "WildberriesConnector",
]
