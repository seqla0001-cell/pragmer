"""Connector registry - factory for marketplace connectors."""

from src.core.exceptions import ConnectorError
from src.domain.enums import Marketplace
from src.infrastructure.connectors.base import MarketplaceConnector
from src.infrastructure.connectors.wildberries import WildberriesConnector


class ConnectorRegistry:
    """
    Factory for creating marketplace connectors.
    
    Add new marketplaces by registering them in _connectors.
    """

    _connectors: dict[Marketplace, type[MarketplaceConnector]] = {
        Marketplace.WILDBERRIES: WildberriesConnector,
        # Marketplace.OZON: OzonConnector,  # TODO: Implement
        # Marketplace.YANDEX_MARKET: YandexMarketConnector,  # TODO: Implement
    }

    @classmethod
    def get_connector(
        cls,
        marketplace: Marketplace,
        api_key: str,
    ) -> MarketplaceConnector:
        """
        Get connector instance for a marketplace.
        
        Args:
            marketplace: Target marketplace
            api_key: API key for authentication
        
        Returns:
            Configured connector instance
        
        Raises:
            ConnectorError: If marketplace is not supported
        """
        connector_class = cls._connectors.get(marketplace)
        
        if not connector_class:
            raise ConnectorError(
                marketplace=marketplace.value,
                message=f"Marketplace '{marketplace.display_name}' is not yet supported",
            )
        
        return connector_class(api_key=api_key)

    @classmethod
    def is_supported(cls, marketplace: Marketplace) -> bool:
        """Check if a marketplace is currently supported."""
        return marketplace in cls._connectors

    @classmethod
    def supported_marketplaces(cls) -> list[Marketplace]:
        """Get list of supported marketplaces."""
        return list(cls._connectors.keys())
