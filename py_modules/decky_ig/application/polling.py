import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable

LOG = logging.getLogger(__name__)


class PollingLoop:
    """Runs an action forever; a failure streak is logged once, not every tick."""

    def __init__(self, action: Callable[[], Awaitable[None]], interval: float) -> None:
        self._action = action
        self._interval = interval
        self._task: asyncio.Task[None] | None = None
        self._failing = False

    def start(self) -> None:
        self._task = asyncio.get_running_loop().create_task(self._run())

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task

    async def _run(self) -> None:
        while True:
            await self._safely()
            await asyncio.sleep(self._interval)

    async def _safely(self) -> None:
        try:
            await self._action()
        except Exception:
            level = logging.DEBUG if self._failing else logging.ERROR
            LOG.log(level, "polling action failed", exc_info=True)
            self._failing = True
        else:
            self._failing = False
