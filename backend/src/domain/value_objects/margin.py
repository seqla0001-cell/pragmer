"""Margin value object for percentage-based calculations."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True, slots=True)
class Margin:
    """
    Value Object representing a margin percentage.
    
    Stores as decimal (0.15 = 15%), displays as percentage.
    """

    value: Decimal  # 0.15 = 15%

    def __post_init__(self) -> None:
        if not isinstance(self.value, Decimal):
            object.__setattr__(self, "value", Decimal(str(self.value)))

    @classmethod
    def from_percentage(cls, percentage: Decimal | float | int) -> "Margin":
        """Create Margin from percentage value (15 -> 0.15)."""
        return cls(Decimal(str(percentage)) / Decimal("100"))

    @property
    def as_percentage(self) -> Decimal:
        """Get margin as percentage (0.15 -> 15)."""
        return (self.value * Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    @property
    def as_multiplier(self) -> Decimal:
        """Get as multiplier for price calculations (0.15 -> 1.15)."""
        return Decimal("1") + self.value

    def is_profitable(self) -> bool:
        """Check if margin is positive (profitable)."""
        return self.value > 0

    def is_loss(self) -> bool:
        """Check if margin is negative (loss)."""
        return self.value < 0

    def __str__(self) -> str:
        return f"{self.as_percentage}%"

    def __repr__(self) -> str:
        return f"Margin({self.value})"


@dataclass(frozen=True, slots=True)
class CommissionRate:
    """
    Value Object for marketplace commission rates.
    
    Includes category-specific rates and logistics fees.
    """

    rate: Decimal  # Commission percentage as decimal (0.15 = 15%)
    category: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.rate, Decimal):
            object.__setattr__(self, "rate", Decimal(str(self.rate)))

    def apply_to(self, amount: Decimal) -> Decimal:
        """Calculate commission amount from a given sum."""
        return (amount * self.rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @property
    def as_percentage(self) -> Decimal:
        """Get rate as percentage."""
        return self.rate * Decimal("100")

    def __str__(self) -> str:
        category_str = f" ({self.category})" if self.category else ""
        return f"{self.as_percentage}%{category_str}"
