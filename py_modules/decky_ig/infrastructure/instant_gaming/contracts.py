from typing import Protocol


class ByteSource(Protocol):
    async def get_bytes(self, url: str) -> bytes | None: ...


class TextSource(Protocol):
    async def get_text(self, url: str) -> str | None: ...


class UrlSource(Protocol):
    async def page_urls(self) -> list[str]: ...


class ProductCatalog(Protocol):
    async def find(self, name_key: str) -> str | None: ...

    async def near(self, name_key: str) -> list[str]: ...
