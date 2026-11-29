import logging
from pathlib import Path
from typing import ClassVar, Protocol

from decky_ig.application.facade import PluginFacade
from decky_ig.composition import FacadeBuilder
from decky_ig.infrastructure.paths import AppPaths

LOG = logging.getLogger("decky_ig")


class DeckyEnvironment(Protocol):
    DECKY_PLUGIN_RUNTIME_DIR: str
    DECKY_PLUGIN_LOG_DIR: str
    DECKY_PLUGIN_VERSION: str


class PluginApi:
    environment: ClassVar[DeckyEnvironment]
    builder: ClassVar[type[FacadeBuilder]] = FacadeBuilder
    facade: PluginFacade

    async def _main(self) -> None:
        env = self.environment
        paths = AppPaths(
            Path(env.DECKY_PLUGIN_RUNTIME_DIR), Path(env.DECKY_PLUGIN_LOG_DIR)
        )
        self.facade = self.builder(paths).build()
        self.facade.watcher.start()
        LOG.info("started v%s", env.DECKY_PLUGIN_VERSION)

    async def _unload(self) -> None:
        await self.facade.shutdown()

    async def get_settings(self) -> dict[str, object]:
        return self.facade.settings.as_dict()

    async def update_settings(self, changes: dict[str, object]) -> dict[str, object]:
        return self.facade.update_settings(changes)

    async def clear_cache(self) -> None:
        await self.facade.clear_cache()

    async def reset_logs(self) -> None:
        self.facade.log.reset()

    async def scan_wishlist(self) -> dict[str, int]:
        return await self.facade.scan_wishlist()

    async def dump_price_block(self) -> int:
        return await self.facade.dump_price_block()
