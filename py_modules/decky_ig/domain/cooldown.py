from collections.abc import Callable
from datetime import datetime, timedelta


class Cooldown:
    def __init__(self, clock: Callable[[], datetime], delay: timedelta) -> None:
        self._clock = clock
        self._delay = delay
        self._until: datetime | None = None

    def start(self) -> None:
        self._until = self._clock() + self._delay

    @property
    def active(self) -> bool:
        return self._until is not None and self._clock() < self._until
