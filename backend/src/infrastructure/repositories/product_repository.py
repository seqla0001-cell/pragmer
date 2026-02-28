"""Product and sales repositories."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.models import (
    MarketplaceConnectionModel,
    ProductCostModel,
    ProductModel,
    SaleModel,
)
from src.infrastructure.repositories.base import BaseRepository


class ProductRepository(BaseRepository[ProductModel]):
    """Repository for Product operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, ProductModel)

    async def get_by_organization(
        self,
        org_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ProductModel]:
        """Get products for an organization."""
        stmt = (
            select(ProductModel)
            .where(ProductModel.organization_id == org_id)
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_external_id(
        self,
        connection_id: UUID,
        external_id: str,
    ) -> ProductModel | None:
        """Get product by marketplace external ID."""
        stmt = select(ProductModel).where(
            ProductModel.connection_id == connection_id,
            ProductModel.external_id == external_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_from_connector(
        self,
        connection_id: UUID,
        org_id: UUID,
        external_id: str,
        **kwargs,
    ) -> ProductModel:
        """Create or update product from connector data."""
        existing = await self.get_by_external_id(connection_id, external_id)
        
        if existing:
            for key, value in kwargs.items():
                setattr(existing, key, value)
            await self.session.flush()
            return existing
        
        return await self.create(
            connection_id=connection_id,
            organization_id=org_id,
            external_id=external_id,
            **kwargs,
        )

    async def count_by_organization(self, org_id: UUID) -> int:
        """Count products for an organization."""
        stmt = select(func.count()).select_from(ProductModel).where(
            ProductModel.organization_id == org_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()


class ProductCostRepository(BaseRepository[ProductCostModel]):
    """Repository for ProductCost operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, ProductCostModel)

    async def get_active_cost(self, product_id: UUID) -> ProductCostModel | None:
        """Get currently active cost for a product."""
        stmt = (
            select(ProductCostModel)
            .where(
                ProductCostModel.product_id == product_id,
                ProductCostModel.effective_to.is_(None),
            )
            .order_by(ProductCostModel.effective_from.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_cost_for_date(
        self,
        product_id: UUID,
        target_date: date,
    ) -> ProductCostModel | None:
        """Get cost valid for a specific date."""
        stmt = (
            select(ProductCostModel)
            .where(
                ProductCostModel.product_id == product_id,
                ProductCostModel.effective_from <= target_date,
                (ProductCostModel.effective_to.is_(None)) | (ProductCostModel.effective_to >= target_date),
            )
            .order_by(ProductCostModel.effective_from.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def set_cost(
        self,
        product_id: UUID,
        cogs: Decimal,
        additional_costs: Decimal = Decimal("0"),
        effective_from: date | None = None,
    ) -> ProductCostModel:
        """Set new cost, closing previous one."""
        from datetime import date as date_cls
        
        if effective_from is None:
            effective_from = date_cls.today()
        
        # Close existing active cost
        active = await self.get_active_cost(product_id)
        if active:
            active.effective_to = effective_from
        
        # Create new cost
        return await self.create(
            product_id=product_id,
            cogs=cogs,
            additional_costs=additional_costs,
            effective_from=effective_from,
            effective_to=None,
        )


class SaleRepository(BaseRepository[SaleModel]):
    """Repository for Sale operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, SaleModel)

    async def get_by_product(
        self,
        product_id: UUID,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[SaleModel]:
        """Get sales for a product with optional date filter."""
        stmt = select(SaleModel).where(SaleModel.product_id == product_id)
        
        if date_from:
            stmt = stmt.where(SaleModel.sale_date >= date_from)
        if date_to:
            stmt = stmt.where(SaleModel.sale_date <= date_to)
        
        stmt = stmt.order_by(SaleModel.sale_date.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        org_id: UUID,
        date_from: date,
        date_to: date,
        limit: int = 1000,
    ) -> list[SaleModel]:
        """Get sales for an organization within date range."""
        stmt = (
            select(SaleModel)
            .join(ProductModel)
            .where(
                ProductModel.organization_id == org_id,
                SaleModel.sale_date >= date_from,
                SaleModel.sale_date <= date_to,
            )
            .order_by(SaleModel.sale_date.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_external_order(self, external_order_id: str) -> SaleModel | None:
        """Get sale by external order ID."""
        stmt = select(SaleModel).where(SaleModel.external_order_id == external_order_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class ConnectionRepository(BaseRepository[MarketplaceConnectionModel]):
    """Repository for MarketplaceConnection operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, MarketplaceConnectionModel)

    async def get_by_organization(self, org_id: UUID) -> list[MarketplaceConnectionModel]:
        """Get all connections for an organization."""
        stmt = select(MarketplaceConnectionModel).where(
            MarketplaceConnectionModel.organization_id == org_id
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_active_connections(self) -> list[MarketplaceConnectionModel]:
        """Get all active connections for sync scheduling."""
        stmt = select(MarketplaceConnectionModel).where(
            MarketplaceConnectionModel.status == "active"
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
