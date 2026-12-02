import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import cast

from decky_ig.composition import FacadeBuilder
from decky_ig.entrypoint import PluginApi


@dataclass
class FakeWatcher:
    started: bool = False

    def start(self) -> None:
        self.started = True


@dataclass
class FakeFacade:
    watcher: FakeWatcher = field(default_factory=FakeWatcher)
    calls: list[str] = field(default_factory=list)
    settings: SimpleNamespace = field(
        default_factory=lambda: SimpleNamespace(as_dict=lambda: {"enabled": True})
    )
    log: SimpleNamespace = field(default_factory=SimpleNamespace)

    def update_settings(self, changes: dict[str, object]) -> dict[str, object]:
        self.calls.append("update")
        return changes

    async def clear_cache(self) -> None:
        self.calls.append("clear")

    async def scan_wishlist(self) -> dict[str, int]:
        return {"total": 3, "matched": 2}

    async def dump_price_block(self) -> int:
        return 7

    async def shutdown(self) -> None:
        self.calls.append("shutdown")


class FakeBuilder:
    facade = FakeFacade()

    def __init__(self, paths: object) -> None:
        self.paths = paths

    def build(self) -> FakeFacade:
        return self.facade


def _plugin(tmp_path: Path) -> PluginApi:
    class Plugin(PluginApi):
        environment = SimpleNamespace(
            DECKY_PLUGIN_RUNTIME_DIR=str(tmp_path),
            DECKY_PLUGIN_LOG_DIR=str(tmp_path),
            DECKY_PLUGIN_VERSION="9.9.9",
        )
        builder = cast(type[FacadeBuilder], FakeBuilder)

    return Plugin()


def _fake(plugin: PluginApi) -> FakeFacade:
    return cast(FakeFacade, plugin.facade)


def test_main_builds_the_facade_and_starts_the_watcher(tmp_path: Path) -> None:
    plugin = _plugin(tmp_path)
    asyncio.run(plugin._main())
    assert _fake(plugin).watcher.started


def test_callables_delegate_to_the_facade(tmp_path: Path) -> None:
    plugin = _plugin(tmp_path)
    asyncio.run(plugin._main())
    assert asyncio.run(plugin.get_settings()) == {"enabled": True}
    assert asyncio.run(plugin.update_settings({"a": 1})) == {"a": 1}
    assert asyncio.run(plugin.scan_wishlist()) == {"total": 3, "matched": 2}
    assert asyncio.run(plugin.dump_price_block()) == 7


def test_unload_shuts_the_facade_down(tmp_path: Path) -> None:
    plugin = _plugin(tmp_path)
    asyncio.run(plugin._main())
    asyncio.run(plugin._unload())
    assert "shutdown" in _fake(plugin).calls
