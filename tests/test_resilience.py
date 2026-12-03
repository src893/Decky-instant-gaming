import asyncio
from datetime import timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st
from tests.fakes import FakeClock

from decky_ig.application.event_bus import EventBus
from decky_ig.application.resilient import ResilientNames, ResilientProvider
from decky_ig.application.subscribers import CacheInvalidator, EventLogger
from decky_ig.domain.circuit_breaker import CircuitBreaker
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.events import (
    CacheCleared,
    CatalogRefreshed,
    NoEvents,
    QuotesResolved,
    ScanFinished,
)
from decky_ig.domain.models import GameRef

GAME = GameRef(1, "Game")


class Flaky:
    def __init__(self) -> None:
        self.calls = 0
        self.fail = True

    async def find(self, game: GameRef) -> None:
        self.calls += 1
        if self.fail:
            raise ProviderUnavailableError(game.title)

    async def english_name(self, app_id: int) -> None:
        self.calls += 1
        if self.fail:
            raise ProviderUnavailableError(str(app_id))


def _breaker(clock: FakeClock) -> CircuitBreaker:
    return CircuitBreaker(clock, 2, timedelta(minutes=1))


def test_breaker_opens_after_threshold_and_recovers_after_cooldown() -> None:
    clock = FakeClock()
    breaker = _breaker(clock)
    breaker.record_failure()
    assert breaker.allow()
    breaker.record_failure()
    assert not breaker.allow()
    clock.advance(timedelta(minutes=2))
    assert breaker.allow()
    breaker.record_success()
    breaker.record_failure()
    assert breaker.allow()


def test_resilient_provider_fails_fast_once_open() -> None:
    inner = Flaky()
    provider = ResilientProvider(inner, _breaker(FakeClock()))
    for _ in range(4):
        with pytest.raises(ProviderUnavailableError):
            asyncio.run(provider.find(GAME))
    assert inner.calls == 2


def test_resilient_names_pass_through_on_success() -> None:
    inner = Flaky()
    inner.fail = False
    names = ResilientNames(inner, _breaker(FakeClock()))
    assert asyncio.run(names.english_name(1)) is None
    assert inner.calls == 1


class Spy:
    def __init__(self) -> None:
        self.cleared = 0
        self.resets = 0

    def clear(self) -> None:
        self.cleared += 1

    def reset(self) -> None:
        self.resets += 1


def test_invalidator_clears_store_and_board_on_events() -> None:
    spy, bus = Spy(), EventBus()
    CacheInvalidator(spy, spy).subscribe_to(bus)  # type: ignore[arg-type]
    bus.publish(CacheCleared())
    bus.publish(CatalogRefreshed(3))
    assert (spy.cleared, spy.resets) == (2, 2)


def test_bus_isolates_failing_subscribers() -> None:
    bus = EventBus()
    seen: list[CacheCleared] = []

    def boom(_event: CacheCleared) -> None:
        raise RuntimeError

    bus.subscribe(CacheCleared, boom)
    bus.subscribe(CacheCleared, seen.append)
    bus.publish(CacheCleared())
    assert len(seen) == 1


def test_logger_and_null_publisher_accept_every_event(
    caplog: pytest.LogCaptureFixture,
) -> None:
    bus = EventBus()
    EventLogger().subscribe_to(bus)
    caplog.set_level("INFO")
    for event in (QuotesResolved(3, 1), QuotesResolved(2, 2), ScanFinished(4, 2)):
        bus.publish(event)
        NoEvents().publish(event)
    bus.publish(CatalogRefreshed(9))
    assert "2 of 3" in caplog.text
    assert "9 product" in caplog.text


@given(st.lists(st.booleans(), max_size=30))
def test_breaker_never_blocks_after_a_success(outcomes: list[bool]) -> None:
    breaker = CircuitBreaker(FakeClock(), 3, timedelta(hours=1))
    for ok in outcomes:
        breaker.record_success() if ok else breaker.record_failure()
    breaker.record_success()
    assert breaker.allow()
