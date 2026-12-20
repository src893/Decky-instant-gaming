from typing import Protocol

from decky_ig.infrastructure.cef.client import CefTab
from decky_ig.infrastructure.cef.scripts import Script


class ScriptRunner(Protocol):
    async def evaluate(self, tab: CefTab, expression: str) -> object: ...


class CefPort(ScriptRunner, Protocol):
    async def tabs(self) -> list[CefTab]: ...


class CefTabControl(CefPort, Protocol):
    async def close_tab(self, tab: CefTab) -> None: ...


class ScriptSource(Protocol):
    def build(self, script: Script, payload: object = None) -> str: ...
