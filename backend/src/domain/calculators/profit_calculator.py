"""
Profit Calculator - Core business logic for profit and margin calculations.

This calculator is completely isolated from any data sources (WB, Ozon, etc.)
and works only with domain entities and value objects.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from src.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class SaleMetrics:
    """Result of profit calculation for a sale."""

    revenue: Money
    cogs: Money  # Cost of Goods Sold
    commission: Money
    logistics: Money
    storage: Money
    gross_profit: Money
    margin_percent: Decimal

    @property
    def total_costs(self) -> Money:
        """Total of all costs."""
        return self.cogs + self.commission + self.logistics + self.storage

    @property
    def is_profitable(self) -> bool:
        """Check if this sale is profitable."""
        return self.gross_profit.is_positive()


@dataclass(frozen=True, slots=True)
class ProductProfitSummary:
    """Aggregated profit metrics for a product over a period."""

    product_id: str
    total_sales: int
    total_returns: int
    net_sales: int
    revenue: Money
    total_cogs: Money
    total_commission: Money
    total_logistics: Money
    total_storage: Money
    gross_profit: Money
    margin_percent: Decimal
    avg_sale_price: Money

    @property
    def return_rate(self) -> Decimal:
        """Calculate return rate as percentage."""
        if self.total_sales == 0:
            return Decimal("0")
        return (Decimal(self.total_returns) / Decimal(self.total_sales) * 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )


class ProfitCalculator:
    """
    Calculator for profit and margin metrics.
    
    This is a pure domain service with no external dependencies.
    All inputs are domain entities/value objects, outputs are domain DTOs.
    """

    def calculate_sale_profit(
        self,
        sale_price: Decimal,
        quantity: int,
        cogs_per_unit: Decimal,
        commission_rate: Decimal,
        logistics_cost: Decimal,
        storage_cost: Decimal = Decimal("0"),
        currency: str = "RUB",
    ) -> SaleMetrics:
        """
        Calculate profit metrics for a single sale.
        
        Args:
            sale_price: Price per unit sold
            quantity: Number of units sold
            cogs_per_unit: Cost of goods sold per unit
            commission_rate: Marketplace commission as decimal (0.15 = 15%)
            logistics_cost: Total logistics cost for this sale
            storage_cost: Storage cost for this sale
            currency: Currency code
        
        Returns:
            SaleMetrics with calculated profit breakdown
        """
        revenue = Money(sale_price * quantity, currency)
        cogs = Money(cogs_per_unit * quantity, currency)
        commission = Money(revenue.amount * commission_rate, currency)
        logistics = Money(logistics_cost, currency)
        storage = Money(storage_cost, currency)

        gross_profit = revenue - cogs - commission - logistics - storage

        margin_percent = Decimal("0")
        if revenue.amount > 0:
            margin_percent = (gross_profit.amount / revenue.amount * 100).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

        return SaleMetrics(
            revenue=revenue.round(),
            cogs=cogs.round(),
            commission=commission.round(),
            logistics=logistics.round(),
            storage=storage.round(),
            gross_profit=gross_profit.round(),
            margin_percent=margin_percent,
        )

    def aggregate_product_metrics(
        self,
        product_id: str,
        sales_metrics: list[SaleMetrics],
        returns_count: int = 0,
    ) -> ProductProfitSummary:
        """
        Aggregate multiple sale metrics into a product summary.
        
        Args:
            product_id: ID of the product
            sales_metrics: List of individual sale metrics
            returns_count: Number of returned units
        
        Returns:
            ProductProfitSummary with aggregated metrics
        """
        if not sales_metrics:
            currency = "RUB"
            return ProductProfitSummary(
                product_id=product_id,
                total_sales=0,
                total_returns=returns_count,
                net_sales=0,
                revenue=Money.zero(currency),
                total_cogs=Money.zero(currency),
                total_commission=Money.zero(currency),
                total_logistics=Money.zero(currency),
                total_storage=Money.zero(currency),
                gross_profit=Money.zero(currency),
                margin_percent=Decimal("0"),
                avg_sale_price=Money.zero(currency),
            )

        currency = sales_metrics[0].revenue.currency
        total_sales = len(sales_metrics)

        revenue = Money.zero(currency)
        total_cogs = Money.zero(currency)
        total_commission = Money.zero(currency)
        total_logistics = Money.zero(currency)
        total_storage = Money.zero(currency)

        for metrics in sales_metrics:
            revenue = revenue + metrics.revenue
            total_cogs = total_cogs + metrics.cogs
            total_commission = total_commission + metrics.commission
            total_logistics = total_logistics + metrics.logistics
            total_storage = total_storage + metrics.storage

        gross_profit = revenue - total_cogs - total_commission - total_logistics - total_storage

        margin_percent = Decimal("0")
        if revenue.amount > 0:
            margin_percent = (gross_profit.amount / revenue.amount * 100).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

        net_sales = total_sales - returns_count
        avg_sale_price = Money.zero(currency)
        if net_sales > 0:
            avg_sale_price = revenue / net_sales

        return ProductProfitSummary(
            product_id=product_id,
            total_sales=total_sales,
            total_returns=returns_count,
            net_sales=net_sales,
            revenue=revenue.round(),
            total_cogs=total_cogs.round(),
            total_commission=total_commission.round(),
            total_logistics=total_logistics.round(),
            total_storage=total_storage.round(),
            gross_profit=gross_profit.round(),
            margin_percent=margin_percent,
            avg_sale_price=avg_sale_price.round(),
        )
