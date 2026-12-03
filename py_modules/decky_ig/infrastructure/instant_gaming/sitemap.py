import re

from decky_ig.infrastructure.http_limits import gunzip_limited
from decky_ig.infrastructure.instant_gaming.contracts import ByteSource

SITEMAP_URL = "https://www.instant-gaming.com/sitemap_ig.xml"
PRODUCT_SITEMAP = re.compile(r"/sitemap_ig_products_fr(?:_\d+)?\.xml(?:\.gz)?$")
_LOCATION = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def _decode(url: str, data: bytes) -> str:
    raw = gunzip_limited(data) if url.endswith(".gz") else data
    return raw.decode("utf-8", "replace")


class SitemapReader:
    def __init__(self, fetcher: ByteSource) -> None:
        self._fetcher = fetcher

    async def page_urls(self) -> list[str]:
        urls = await self._locations(SITEMAP_URL)
        children = [url for url in urls if PRODUCT_SITEMAP.search(url)]
        if not children:
            return urls
        groups = [await self._locations(child) for child in children]
        return [url for group in groups for url in group]

    async def _locations(self, url: str) -> list[str]:
        data = await self._fetcher.get_bytes(url)
        return [] if data is None else _LOCATION.findall(_decode(url, data))
