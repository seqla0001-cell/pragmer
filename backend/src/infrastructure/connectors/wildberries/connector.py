"""Wildberries API connector implementation."""

from datetime import date
from decimal import Decimal
from typing import AsyncIterator

import httpx

from src.core.exceptions import ConnectorError
from src.domain.enums import Marketplace
from src.infrastructure.connectors.base import (
    ConnectorCommissions,
    ConnectorProduct,
    ConnectorSale,
    MarketplaceConnector,
)


class WildberriesConnector(MarketplaceConnector):
    """
    Wildberries API connector.
    
    Implements the abstract connector interface for WB APIs:
    - Content API (products)
    - Statistics API (sales, orders)
    - Common API (commissions)
    """

    marketplace = Marketplace.WILDBERRIES

    # API endpoints
    BASE_URL_CONTENT = "https://content-api.wildberries.ru"
    BASE_URL_STATS = "https://statistics-api.wildberries.ru"
    BASE_URL_COMMON = "https://common-api.wildberries.ru"
    BASE_URL_SELLER = "https://seller-api.wildberries.ru"

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={"Authorization": self.api_key},
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _request(
        self,
        method: str,
        url: str,
        **kwargs,
    ) -> dict | list:
        """Make API request with error handling."""
        client = await self._get_client()
        try:
            response = await client.request(method, url, **kwargs)
            
            if response.status_code == 401:
                raise ConnectorError(
                    marketplace="wildberries",
                    message="Invalid API key",
                )
            elif response.status_code == 429:
                raise ConnectorError(
                    marketplace="wildberries",
                    message="Rate limit exceeded",
                )
            elif response.status_code >= 400:
                raise ConnectorError(
                    marketplace="wildberries",
                    message=f"API error: {response.status_code}",
                )
            
            return response.json()
        except httpx.RequestError as e:
            raise ConnectorError(
                marketplace="wildberries",
                message=f"Request failed: {e}",
                original_error=e,
            ) from e

    async def validate_credentials(self) -> bool:
        """Validate API key by fetching account info."""
        try:
            await self.get_account_info()
            return True
        except ConnectorError:
            return False

    async def get_account_info(self) -> dict:
        """Get seller account information."""
        url = f"{self.BASE_URL_SELLER}/api/v3/offices"
        result = await self._request("GET", url)
        return {"offices": result}

    async def fetch_products(self) -> AsyncIterator[ConnectorProduct]:
        """
        Fetch products from WB Content API.
        
        Uses /content/v2/get/cards/list endpoint with pagination.
        """
        url = f"{self.BASE_URL_CONTENT}/content/v2/get/cards/list"
        cursor = {"limit": 100}
        
        while True:
            body = {
                "settings": {
                    "cursor": cursor,
                    "filter": {"withPhoto": -1},
                },
            }
            
            data = await self._request("POST", url, json=body)
            cards = data.get("cards", [])
            
            if not cards:
                break
            
            for card in cards:
                yield self._map_product(card)
            
            # Pagination cursor
            cursor_data = data.get("cursor", {})
            if not cursor_data.get("nmID"):
                break
            cursor = {
                "limit": 100,
                "updatedAt": cursor_data.get("updatedAt"),
                "nmID": cursor_data.get("nmID"),
            }

    def _map_product(self, card: dict) -> ConnectorProduct:
        """Map WB card to ConnectorProduct."""
        sizes = card.get("sizes", [])
        price = Decimal("0")
        barcode = None
        
        if sizes:
            size = sizes[0]
            barcode = size.get("skus", [None])[0]
            price = Decimal(str(size.get("price", 0)))
        
        return ConnectorProduct(
            external_id=str(card.get("nmID", "")),
            barcode=barcode,
            name=card.get("title", ""),
            brand=card.get("brand", ""),
            category=card.get("subjectName", ""),
            current_price=price,
            raw_data=card,
        )

    async def fetch_sales(
        self,
        date_from: date,
        date_to: date,
    ) -> AsyncIterator[ConnectorSale]:
        """
        Fetch sales from WB Statistics API.
        
        Uses /api/v1/supplier/sales endpoint.
        """
        url = f"{self.BASE_URL_STATS}/api/v1/supplier/sales"
        
        params = {
            "dateFrom": date_from.isoformat(),
            "dateTo": date_to.isoformat(),
        }
        
        sales = await self._request("GET", url, params=params)
        
        if isinstance(sales, list):
            for sale in sales:
                yield self._map_sale(sale)

    def _map_sale(self, sale: dict) -> ConnectorSale:
        """Map WB sale to ConnectorSale."""
        is_return = sale.get("orderType", "") == "Возврат"
        
        # WB provides forPay (amount to seller) and commission separately
        total_price = Decimal(str(sale.get("totalPrice", 0)))
        for_pay = Decimal(str(sale.get("forPay", 0)))
        
        # Calculate commission from the difference
        commission = total_price - for_pay if total_price > 0 else Decimal("0")
        
        return ConnectorSale(
            external_order_id=str(sale.get("srid", "")),
            external_product_id=str(sale.get("nmId", "")),
            sale_date=date.fromisoformat(sale.get("date", "2000-01-01")[:10]),
            quantity=1,  # Each record is one unit
            sale_price=total_price,
            commission=commission,
            logistics_cost=Decimal("0"),  # Fetched separately in WB
            storage_cost=Decimal("0"),
            is_return=is_return,
            raw_data=sale,
        )

    async def fetch_commissions(self) -> ConnectorCommissions:
        """
        Fetch commission rates from WB.
        
        Uses /api/v1/tariffs/commission endpoint.
        """
        url = f"{self.BASE_URL_COMMON}/api/v1/tariffs/commission"
        
        commissions = await self._request("GET", url)
        
        category_rates: dict[str, Decimal] = {}
        default_rate = Decimal("0.15")  # Default 15%
        
        if isinstance(commissions, list):
            for item in commissions:
                subject = item.get("subjectName", "")
                rate = Decimal(str(item.get("kgvpMarketplace", 15))) / Decimal("100")
                category_rates[subject] = rate
        
        return ConnectorCommissions(
            default_rate=default_rate,
            category_rates=category_rates,
        )
