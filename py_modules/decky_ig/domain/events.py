"""Facts the application announces; subscribers react without being called."""

from dataclasses import dataclass

from decky_ig.domain.market import Currency


@dataclass(frozen=True, slots=True)
class CatalogRefreshed:
    entries: int


@dataclass(frozen=True, slots=True)
class CacheCleared:
    pass


@dataclass(frozen=True, slots=True)
class CurrencyChanged:
    currency: Currency


@dataclass(frozen=True, slots=True)
class QuotesResolved:
    requested: int
    resolved: int


@dataclass(frozen=True, slots=True)
class ScanFinished:
    total: int
    matched: int


class NoEvents:
    """Null object: the default publisher when nobody listens."""

    def publish(self, event: object) -> None:
        """Drop the event."""
