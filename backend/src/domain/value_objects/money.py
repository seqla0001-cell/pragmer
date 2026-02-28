"""Money value object for handling monetary calculations."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Self


@dataclass(frozen=True, slots=True)
class Money:
    """
    Value Object representing a monetary amount.
    
    Immutable and uses Decimal for precise financial calculations.
    """

    amount: Decimal
    currency: str = "RUB"

    def __post_init__(self) -> None:
        # Ensure amount is Decimal
        if not isinstance(self.amount, Decimal):
            object.__setattr__(self, "amount", Decimal(str(self.amount)))

    def __add__(self, other: Money) -> Money:
        self._ensure_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._ensure_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, multiplier: int | Decimal) -> Money:
        return Money(self.amount * Decimal(str(multiplier)), self.currency)

    def __truediv__(self, divisor: int | Decimal) -> Money:
        return Money(self.amount / Decimal(str(divisor)), self.currency)

    def __neg__(self) -> Money:
        return Money(-self.amount, self.currency)

    def __lt__(self, other: Money) -> bool:
        self._ensure_same_currency(other)
        return self.amount < other.amount

    def __le__(self, other: Money) -> bool:
        self._ensure_same_currency(other)
        return self.amount <= other.amount

    def __gt__(self, other: Money) -> bool:
        self._ensure_same_currency(other)
        return self.amount > other.amount

    def __ge__(self, other: Money) -> bool:
        self._ensure_same_currency(other)
        return self.amount >= other.amount

    def _ensure_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise ValueError(f"Cannot operate on different currencies: {self.currency} vs {other.currency}")

    def round(self, places: int = 2) -> Money:
        """Round to specified decimal places."""
        quantize_str = "0." + "0" * places
        rounded = self.amount.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)
        return Money(rounded, self.currency)

    def is_positive(self) -> bool:
        """Check if amount is positive."""
        return self.amount > 0

    def is_negative(self) -> bool:
        """Check if amount is negative."""
        return self.amount < 0

    def is_zero(self) -> bool:
        """Check if amount is zero."""
        return self.amount == 0

    @classmethod
    def zero(cls, currency: str = "RUB") -> Self:
        """Create a zero money instance."""
        return cls(Decimal("0"), currency)

    @classmethod
    def from_kopecks(cls, kopecks: int) -> Self:
        """Create Money from kopecks (smallest unit)."""
        return cls(Decimal(kopecks) / Decimal("100"))

    def to_kopecks(self) -> int:
        """Convert to kopecks."""
        return int(self.amount * 100)

    def __str__(self) -> str:
        return f"{self.amount:.2f} {self.currency}"
