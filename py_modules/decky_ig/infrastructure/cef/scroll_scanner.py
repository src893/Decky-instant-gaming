import asyncio
import logging
from typing import Any

from decky_ig.domain.models import GameRef
from decky_ig.infrastructure.cef.client import CefTab
from decky_ig.infrastructure.cef.contracts import ScriptRunner, ScriptSource
from decky_ig.infrastructure.cef.rows import to_games
from decky_ig.infrastructure.cef.scripts import Script

LOG = logging.getLogger(__name__)
SCAN_PAUSE = 0.4
MAX_SCAN_STEPS = 400
IDLE_STEPS = 16


class _Progress:
    def __init__(self) -> None:
        self.games: dict[int, GameRef] = {}
        self.idle = 0
        self.height = 0

    def feed(self, report: dict[str, Any]) -> bool:
        before, height = len(self.games), self.height
        self.games.update({g.app_id: g for g in to_games(report["rows"])})
        self.height = report.get("height", 0)
        moved = len(self.games) > before or self.height != height
        self.idle = 0 if moved or not report["atEnd"] else self.idle + 1
        return self.idle >= IDLE_STEPS


class ScrollScanner:
    def __init__(self, client: ScriptRunner, scripts: ScriptSource) -> None:
        self._client = client
        self._scripts = scripts

    async def scan(self, tab: CefTab) -> list[GameRef]:
        await self._run(tab, Script.SCAN_BEGIN)
        try:
            return await self._steps(tab)
        finally:
            await self._run(tab, Script.SCAN_END)

    async def _run(self, tab: CefTab, script: Script) -> object:
        return await self._client.evaluate(tab, self._scripts.build(script))

    async def _steps(self, tab: CefTab) -> list[GameRef]:
        progress = _Progress()
        for step in range(MAX_SCAN_STEPS):
            await asyncio.sleep(SCAN_PAUSE)
            report = await self._run(tab, Script.SCAN_STEP)
            if not isinstance(report, dict) or progress.feed(report):
                LOG.info(
                    "scroll scan ended at step %d, height %d", step, progress.height
                )
                break
        return list(progress.games.values())
