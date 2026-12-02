from collections.abc import Sequence
from types import TracebackType
from typing import Any


class FakeResponse:
    def __init__(
        self, status: int = 200, body: bytes = b"", payload: object = None
    ) -> None:
        self.status = status
        self.body = body
        self.payload = payload

    async def read(self) -> bytes:
        return self.body

    async def json(self, *, content_type: str | None = None) -> object:  # noqa: ARG002
        return self.payload


class Reply:
    """Async context manager standing for `session.get(...)` or `ws_connect(...)`."""

    def __init__(self, value: object, error: Exception | None = None) -> None:
        self.value = value
        self.error = error

    async def __aenter__(self) -> object:
        if self.error is not None:
            raise self.error
        return self.value

    async def __aexit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        return None


class FakeHttp:
    def __init__(self, routes: dict[str, FakeResponse | Exception]) -> None:
        self.routes = routes
        self.closed = False

    def get(self, url: str) -> Reply:
        route = self.routes.get(url, FakeResponse(404))
        if isinstance(route, Exception):
            return Reply(None, route)
        return Reply(route)

    async def close(self) -> None:
        self.closed = True


class FakeSocket:
    def __init__(self, replies: Sequence[dict[str, Any]]) -> None:
        self.replies = iter(replies)
        self.sent: list[dict[str, Any]] = []

    async def send_json(self, data: dict[str, Any]) -> None:
        self.sent.append(data)

    async def receive_json(self, *, timeout: float) -> dict[str, Any]:  # noqa: ASYNC109, ARG002
        return next(self.replies)


class FakeCefHttp(FakeHttp):
    def __init__(
        self, routes: dict[str, FakeResponse | Exception], socket: FakeSocket
    ) -> None:
        super().__init__(routes)
        self.socket = socket

    def ws_connect(self, url: str) -> Reply:  # noqa: ARG002
        return Reply(self.socket)
