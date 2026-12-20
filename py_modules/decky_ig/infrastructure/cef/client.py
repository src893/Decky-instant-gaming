from dataclasses import dataclass
from typing import Any

import aiohttp

from decky_ig.infrastructure.http_session import LazySession

REQUEST_ID = 1
REPLY_TIMEOUT = 5.0


class CefScriptError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class CefTab:
    url: str
    ws_url: str


def _request(expression: str) -> dict[str, Any]:
    params = {
        "expression": expression,
        "returnByValue": True,
        "awaitPromise": True,
    }
    return {"id": REQUEST_ID, "method": "Runtime.evaluate", "params": params}


def _unwrap(reply: dict[str, Any]) -> object:
    if "error" in reply:
        message = str(reply["error"].get("message", "protocol error"))
        raise CefScriptError(message)
    result = reply["result"]
    if "exceptionDetails" in result:
        message = str(result["exceptionDetails"].get("text", "script failed"))
        raise CefScriptError(message)
    return result["result"].get("value")


async def _await_reply(
    socket: aiohttp.ClientWebSocketResponse,
) -> dict[str, Any]:
    while True:
        message: dict[str, Any] = await socket.receive_json(timeout=REPLY_TIMEOUT)
        if message.get("id") == REQUEST_ID:
            return message


class CefClient:
    def __init__(self, session: LazySession, base_url: str) -> None:
        self._session = session
        self._base_url = base_url

    async def tabs(self) -> list[CefTab]:
        try:
            async with self._session.get().get(f"{self._base_url}/json") as r:
                payload = await r.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError):
            return []
        return [
            CefTab(item["url"], item["webSocketDebuggerUrl"])
            for item in payload
            if "webSocketDebuggerUrl" in item
        ]

    async def evaluate(self, tab: CefTab, expression: str) -> object:
        async with self._session.get().ws_connect(tab.ws_url) as socket:
            await socket.send_json(_request(expression))
            return _unwrap(await _await_reply(socket))

    async def close_tab(self, tab: CefTab) -> None:
        target = tab.ws_url.rsplit("/", 1)[-1]
        try:
            async with self._session.get().get(f"{self._base_url}/json/close/{target}"):
                return
        except (aiohttp.ClientError, TimeoutError):
            return

    async def close(self) -> None:
        await self._session.close()
