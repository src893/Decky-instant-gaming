import asyncio
from collections.abc import Sequence
from typing import Any

import pytest

from decky_ig.infrastructure.cef import scroll_scanner
from decky_ig.infrastructure.cef.client import CefTab
from decky_ig.infrastructure.cef.scripts import Script
from decky_ig.infrastructure.cef.scroll_scanner import ScrollScanner

TAB = CefTab("https://store.steampowered.com/wishlist", "ws://x")


class FakeScripts:
    def build(self, script: Script, _payload: object = None) -> str:
        return str(script)


class ScriptedClient:
    def __init__(self, steps: Sequence[object]) -> None:
        self.steps = iter(steps)
        self.ran: list[str] = []

    async def evaluate(self, _tab: CefTab, script: str) -> object:
        self.ran.append(script)
        if script == Script.SCAN_STEP:
            return next(self.steps, {"rows": [], "atEnd": True, "height": 99})
        return True


def _step(ids: list[int], *, at_end: bool, height: int) -> dict[str, Any]:
    rows = [{"appId": i, "title": f"G{i}"} for i in ids]
    return {"rows": rows, "atEnd": at_end, "height": height}


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scroll_scanner, "SCAN_PAUSE", 0)
    monkeypatch.setattr(scroll_scanner, "IDLE_STEPS", 3)


def _scan(steps: Sequence[object]) -> tuple[list[int], list[str]]:
    client = ScriptedClient(steps)
    games = asyncio.run(ScrollScanner(client, FakeScripts()).scan(TAB))
    return sorted(g.app_id for g in games), client.ran


def test_late_rows_after_the_first_end_are_still_collected() -> None:
    steps = [
        _step([1, 2], at_end=False, height=10),
        _step([3], at_end=True, height=10),
        _step([3], at_end=True, height=10),
        _step([4, 5], at_end=True, height=20),
    ]
    assert _scan(steps)[0] == [1, 2, 3, 4, 5]


def test_scan_stops_once_the_list_stays_idle_at_the_end() -> None:
    steps = [_step([1], at_end=True, height=10)] * 10
    ids, ran = _scan(steps)
    assert ids == [1]
    assert ran.count(Script.SCAN_STEP) == 4


def test_scroll_position_is_prepared_and_restored() -> None:
    _, ran = _scan([_step([1], at_end=True, height=10)])
    assert ran[0] == Script.SCAN_BEGIN
    assert ran[-1] == Script.SCAN_END


def test_non_dict_report_aborts_cleanly() -> None:
    client = ScriptedClient([])
    client.steps = iter([None])
    assert asyncio.run(ScrollScanner(client, FakeScripts()).scan(TAB)) == []
