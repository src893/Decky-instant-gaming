from collections.abc import Awaitable, Callable, Sequence
from typing import TypeVar

from decky_ig.domain.circuit_breaker import CircuitBreaker
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.ports import BatchNameSource, NameResolver, PriceProvider

T = TypeVar("T")


class BreakerGuard:
    """Runs calls through a circuit breaker; only upstream failures trip it."""

    def __init__(self, breaker: CircuitBreaker) -> None:
        self._breaker = breaker

    async def call(self, action: Callable[[], Awaitable[T]]) -> T:
        if not self._breaker.allow():
            message = "circuit open: upstream recently failing"
            raise ProviderUnavailableError(message)
        try:
            result = await action()
        except ProviderUnavailableError:
            self._breaker.record_failure()
            raise
        self._breaker.record_success()
        return result


class ResilientProvider:
    """Decorator: fail fast while the price source is down."""

    def __init__(self, inner: PriceProvider, breaker: CircuitBreaker) -> None:
        self._inner = inner
        self._guard = BreakerGuard(breaker)

    async def find(self, game: GameRef) -> PriceQuote | None:
        return await self._guard.call(lambda: self._inner.find(game))


class ResilientNames:
    """Decorator: fail fast while the name source is down."""

    def __init__(self, inner: NameResolver, breaker: CircuitBreaker) -> None:
        self._inner = inner
        self._guard = BreakerGuard(breaker)

    async def english_name(self, app_id: int) -> str | None:
        return await self._guard.call(lambda: self._inner.english_name(app_id))


class ResilientBatchNames:
    """Decorator: the batch name source shares the breaker of the single one."""

    def __init__(self, inner: BatchNameSource, breaker: CircuitBreaker) -> None:
        self._inner = inner
        self._guard = BreakerGuard(breaker)

    async def english_names(self, app_ids: Sequence[int]) -> dict[int, str | None]:
        return await self._guard.call(lambda: self._inner.english_names(app_ids))
