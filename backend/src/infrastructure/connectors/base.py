"""Abstract base connector for marketplace integrations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import AsyncIterator

from src.domain.enums import Marketplace


@dataclass
class ConnectorProduct:
    """Normalized product data from any marketplace."""

    external_id: str
    barcode: str | None
    name: str
    brand: str | None
    category: str | None
    current_price: Decimal
    raw_data: dict


@dataclass
class ConnectorSale:
    """Normalized sale data from any marketplace."""

    external_order_id: str
    external_product_id: str
    sale_date: date
    quantity: int
    sale_price: Decimal
    commission: Decimal
    logistics_cost: Decimal
    storage_cost: Decimal
    is_return: bool
    raw_data: dict


@dataclass
class ConnectorCommissions:
    """Commission rates from marketplace."""

    default_rate: Decimal
    category_rates: dict[str, Decimal]  # category -> rate


class MarketplaceConnector(ABC):
    """
    Abstract base class for marketplace integrations.
    
    Each marketplace (WB, Ozon, etc.) implements this interface.
    The connector handles API communication and data normalization.
    Business logic remains in the domain layer.
    """

    marketplace: Marketplace

    def __init__(self, api_key: str):
        self.api_key = api_key

    @abstractmethod
    async def validate_credentials(self) -> bool:
        """
        Validate API key by making a test request.
        
        Returns:
            True if credentials are valid
        
        Raises:
            ConnectorError: If validation fails
        """
        pass

    @abstractmethod
    async def get_account_info(self) -> dict:
        """
        Get account information (name, ID).
        
        Returns:
            Dict with account details
        """
        pass

    @abstractmethod
    async def fetch_products(self) -> AsyncIterator[ConnectorProduct]:
        """
        Fetch all products from marketplace.
        
        Yields:
            ConnectorProduct for each product
        """
        pass

    @abstractmethod
    async def fetch_sales(
        self,
        date_from: date,
        date_to: date,
    ) -> AsyncIterator[ConnectorSale]:
        """
        Fetch sales for a date range.
        
        Args:
            date_from: Start date (inclusive)
            date_to: End date (inclusive)
        
        Yields:
            ConnectorSale for each sale/return
        """
        pass

    @abstractmethod
    async def fetch_commissions(self) -> ConnectorCommissions:
        """
        Fetch current commission rates.
        
        Returns:
            ConnectorCommissions with rate information
        """
        pass
