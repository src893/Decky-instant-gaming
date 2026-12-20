import asyncio
from collections.abc import Awaitable, Callable
from typing import TypedDict

from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.ports import AccountSession

ATTEMPTS = 150
DELAY = 2.0

Sleep = Callable[[float], Awaitable[None]]


class AccountPayload(TypedDict):
    currency: str | None
    notice: bool


class AccountService:
    """Account connection: status, sign-in wait and the one-off notice."""

    def __init__(
        self,
        session: AccountSession,
        settings: SettingsService,
        version: str,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._session = session
        self._settings = settings
        self._version = version
        self._sleep = sleep

    async def status(self) -> AccountPayload:
        return {
            "currency": await self._session.code(),
            "notice": self._settings.current.notice_version != self._version,
        }

    def dismiss_notice(self) -> None:
        self._settings.update({"notice_version": self._version})

    async def wait_for_sign_in(self) -> AccountPayload:
        for _ in range(ATTEMPTS):
            if await self._session.refresh():
                break
            await self._sleep(DELAY)
        return await self.status()

    async def follow(self) -> AccountPayload:
        initial, seen = await self._session.code(), False
        for _ in range(ATTEMPTS):
            if await self._session.is_open():
                seen = True
                if await self._session.refresh() != initial:
                    break
            elif seen:
                break
            await self._sleep(DELAY)
        return await self.status()
