import asyncio

from decky_ig.application.resolver import BatchResolver
from decky_ig.domain.ports import QuoteStore, RefreshInbox


class RefreshDesk:
    def __init__(
        self, gateway: RefreshInbox, store: QuoteStore, resolver: BatchResolver
    ) -> None:
        self._gateway = gateway
        self._store = store
        self._resolver = resolver

    async def apply(self) -> None:
        app_ids = await self._gateway.take_refresh_requests()
        for app_id in app_ids:
            await asyncio.to_thread(self._store.delete, app_id)
        self._resolver.forget(app_ids)
