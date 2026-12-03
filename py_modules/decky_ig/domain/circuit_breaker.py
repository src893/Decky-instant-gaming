from collections.abc import Callable
from datetime import datetime, timedelta


class CircuitBreaker:
    """Stops calling a failing source for a while, then lets one call test it."""

    def __init__(
        self,
        clock: Callable[[], datetime],
        threshold: int,
        cooldown: timedelta,
    ) -> None:
        self._clock = clock
        self._threshold = threshold
        self._cooldown = cooldown
        self._failures = 0
        self._opened_at: datetime | None = None

    @property
    def is_open(self) -> bool:
        opened = self._opened_at
        return opened is not None and self._clock() - opened < self._cooldown

    def allow(self) -> bool:
        return not self.is_open

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self._threshold:
            self._opened_at = self._clock()
