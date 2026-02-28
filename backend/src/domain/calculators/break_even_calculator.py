"""
Break-even Calculator - Calculates minimum prices to avoid losses.

Pure domain logic for pricing strategy calculations.
"""

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from src.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class BreakEvenResult:
    """Result of break-even calculation."""

    min_price: Money  # Minimum price to break even
    cogs: Money
    commission_amount: Money
    logistics_estimate: Money
    target_margin: Decimal  # As percentage
    recommended_price: Money  # Price with target margin

    @property
    def markup_percent(self) -> Decimal:
        """Calculate required markup from COGS."""
        if self.cogs.is_zero():
            return Decimal("0")
        return ((self.min_price.amount - self.cogs.amount) / self.cogs.amount * 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )


class BreakEvenCalculator:
    """
    Calculator for break-even pricing.
    
    Determines minimum selling price and recommended price with target margin.
    """

    def calculate(
        self,
        cogs: Decimal,
        commission_rate: Decimal,
        avg_logistics_cost: Decimal,
        avg_storage_cost: Decimal = Decimal("0"),
        target_margin_percent: Decimal = Decimal("10"),
        currency: str = "RUB",
    ) -> BreakEvenResult:
        """
        Calculate break-even and recommended prices.
        
        Formula for break-even:
            Let P = selling price
            Costs = COGS + (P × commission_rate) + logistics + storage
            Break-even: P = Costs
            P = COGS + P × commission_rate + logistics + storage
            P - P × commission_rate = COGS + logistics + storage
            P × (1 - commission_rate) = COGS + logistics + storage
            P = (COGS + logistics + storage) / (1 - commission_rate)
        
        Args:
            cogs: Cost of goods sold per unit
            commission_rate: Marketplace commission as decimal (0.15 = 15%)
            avg_logistics_cost: Average logistics cost per unit
            avg_storage_cost: Average storage cost per unit
            target_margin_percent: Desired margin percentage (default 10%)
            currency: Currency code
        
        Returns:
            BreakEvenResult with pricing recommendations
        """
        total_fixed_costs = cogs + avg_logistics_cost + avg_storage_cost

        # Avoid division by zero if commission is 100%
        if commission_rate >= Decimal("1"):
            commission_rate = Decimal("0.99")

        # Break-even price
        divisor = Decimal("1") - commission_rate
        min_price_raw = total_fixed_costs / divisor
        min_price = min_price_raw.quantize(Decimal("0.01"), rounding=ROUND_CEILING)

        # Commission at break-even price
        commission_amount = (min_price * commission_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        # Recommended price with target margin
        # Target margin means: profit = revenue × (target_margin / 100)
        # revenue - costs = revenue × margin
        # revenue × (1 - margin) = costs
        # revenue = costs / (1 - margin)
        target_margin_decimal = target_margin_percent / Decimal("100")
        if target_margin_decimal >= Decimal("1"):
            target_margin_decimal = Decimal("0.50")  # Cap at 50%

        # Costs at recommended price include commission which depends on price
        # P × (1 - commission_rate - target_margin) = fixed_costs
        effective_multiplier = Decimal("1") - commission_rate - target_margin_decimal
        if effective_multiplier <= 0:
            # If target margin + commission >= 100%, use break-even
            recommended_price = min_price
        else:
            recommended_price_raw = total_fixed_costs / effective_multiplier
            recommended_price = recommended_price_raw.quantize(
                Decimal("0.01"), rounding=ROUND_CEILING
            )

        return BreakEvenResult(
            min_price=Money(min_price, currency),
            cogs=Money(cogs, currency),
            commission_amount=Money(commission_amount, currency),
            logistics_estimate=Money(avg_logistics_cost + avg_storage_cost, currency),
            target_margin=target_margin_percent,
            recommended_price=Money(recommended_price, currency),
        )

    def calculate_margin_at_price(
        self,
        selling_price: Decimal,
        cogs: Decimal,
        commission_rate: Decimal,
        logistics_cost: Decimal,
        storage_cost: Decimal = Decimal("0"),
    ) -> Decimal:
        """
        Calculate what margin would be achieved at a given selling price.
        
        Args:
            selling_price: The selling price to evaluate
            cogs: Cost of goods sold
            commission_rate: Commission as decimal
            logistics_cost: Logistics cost
            storage_cost: Storage cost
        
        Returns:
            Margin percentage at the given price
        """
        if selling_price <= 0:
            return Decimal("-100")

        commission = selling_price * commission_rate
        total_costs = cogs + commission + logistics_cost + storage_cost
        profit = selling_price - total_costs
        margin = (profit / selling_price * 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return margin
