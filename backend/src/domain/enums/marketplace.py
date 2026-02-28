"""Marketplace enumeration."""

from enum import StrEnum


class Marketplace(StrEnum):
    """Supported marketplace types."""

    WILDBERRIES = "wildberries"
    OZON = "ozon"
    YANDEX_MARKET = "yandex_market"

    @property
    def display_name(self) -> str:
        """Human-readable marketplace name."""
        names = {
            self.WILDBERRIES: "Wildberries",
            self.OZON: "Ozon",
            self.YANDEX_MARKET: "Яндекс Маркет",
        }
        return names.get(self, self.value)
