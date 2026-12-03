"""Bounds on what the plugin accepts from remote servers."""

import zlib

import aiohttp

from decky_ig.domain.errors import ProviderUnavailableError

MAX_DOWNLOAD = 25 * 1024 * 1024
MAX_UNPACKED = 100 * 1024 * 1024
CHUNK = 64 * 1024
GZIP_WINDOW = zlib.MAX_WBITS | 16


async def read_limited(
    response: aiohttp.ClientResponse, limit: int = MAX_DOWNLOAD
) -> bytes:
    """Read a body without ever holding more than `limit` bytes."""
    declared = response.content_length
    if declared is not None and declared > limit:
        message = f"response too large: {declared} bytes"
        raise ProviderUnavailableError(message)
    chunks = bytearray()
    async for chunk in response.content.iter_chunked(CHUNK):
        chunks += chunk
        if len(chunks) > limit:
            message = "response too large"
            raise ProviderUnavailableError(message)
    return bytes(chunks)


def gunzip_limited(data: bytes, limit: int = MAX_UNPACKED) -> bytes:
    """Decompress gzip data, refusing anything that inflates past `limit`."""
    inflater = zlib.decompressobj(GZIP_WINDOW)
    try:
        raw = inflater.decompress(data, limit)
    except zlib.error as error:
        message = "invalid gzip data"
        raise ProviderUnavailableError(message) from error
    if inflater.unconsumed_tail:
        message = "decompressed data too large"
        raise ProviderUnavailableError(message)
    return raw
