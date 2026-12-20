import logging
from pathlib import Path
from typing import Any, ClassVar, Protocol

from decky_ig.application.facade import PluginFacade
from decky_ig.application.scanner import ScanPayload
from decky_ig.application.settings_service import SettingsPayload
from decky_ig.composition import FacadeBuilder
from decky_ig.entrypoint_account import AccountEndpoints
from decky_ig.infrastructure.paths import AppPaths

LOG = logging.getLogger("decky_ig")


class DeckyEnvironment(Protocol):
    DECKY_PLUGIN_RUNTIME_DIR: str
    DECKY_PLUGIN_SETTINGS_DIR: str
    DECKY_PLUGIN_LOG_DIR: str
    DECKY_PLUGIN_VERSION: str


class PluginApi(AccountEndpoints):
    environment: ClassVar[DeckyEnvironment]
    builder: ClassVar[type[FacadeBuilder]] = FacadeBuilder
    _facade: PluginFacade | None = None

    @property
    def facade(self) -> PluginFacade:
        if self._facade is None:
            message = "plugin not started"
            raise RuntimeError(message)
        return self._facade

    async def _main(self) -> None:
        env = self.environment
        paths = AppPaths(
            data_dir=Path(env.DECKY_PLUGIN_RUNTIME_DIR),
            log_dir=Path(env.DECKY_PLUGIN_LOG_DIR),
            settings_dir=Path(env.DECKY_PLUGIN_SETTINGS_DIR),
        )
        try:
            self._facade = self.builder(paths, env.DECKY_PLUGIN_VERSION).build()
        except Exception:
            LOG.exception("startup failed")
            raise
        self._facade.start()
        LOG.info("started v%s", env.DECKY_PLUGIN_VERSION)

    async def _unload(self) -> None:
        if self._facade is not None:
            await self._facade.shutdown()

    async def get_settings(self) -> SettingsPayload:
        return self.facade.get_settings()

    async def update_settings(self, changes: dict[str, Any]) -> SettingsPayload:
        return self.facade.update_settings(changes)

    async def clear_cache(self) -> None:
        await self.facade.clear_cache()

    async def reset_logs(self) -> None:
        self.facade.reset_logs()

    async def scan_wishlist(self) -> ScanPayload:
        return await self.facade.scan_wishlist()

    async def dump_price_block(self) -> int:
        return await self.facade.dump_price_block()
