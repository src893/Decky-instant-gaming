import json

import aiohttp

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_limits import read_limited
from decky_ig.infrastructure.http_session import LazySession

MAX_JSON = 1024 * 1024
OK = 200


async def get_json(
    session: LazySession, url: str, params: dict[str, str], what: str
) -> object:
    """GET a small JSON document; every failure is an upstream failure."""
    try:
        async with session.get().get(url, params=params) as reply:
            if reply.status != OK:
                message = f"steam answered {reply.status}"
                raise ProviderUnavailableError(message)
            return json.loads(await read_limited(reply, MAX_JSON))
    except (aiohttp.ClientError, TimeoutError, ValueError) as error:
        message = f"steam request failed for {what}"
        raise ProviderUnavailableError(message) from error
