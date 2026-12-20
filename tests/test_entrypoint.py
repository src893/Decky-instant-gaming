import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import cast

from decky_ig.composition import FacadeBuilder
from decky_ig.entrypoint import PluginApi


class FakeAccount:
    def __init__(self, calls: list[str]) -> None:
        self.calls = calls

    async def status(self) -> dict[str, object]:
        return {"currency": "GBP", "notice": False}

    def dismiss_notice(self) -> None:
        self.calls.append("dismiss")

    async def follow(self) -> dict[str, object]:
        return {"currency": "EUR", "notice": False}

    async def wait_for_sign_in(self) -> dict[str, object]:
        return {"currency": "GBP", "notice": True}


@dataclass
class FakeFacade:
    started: bool = False
    calls: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.account = FakeAccount(self.calls)

    def start(self) -> None:
        self.started = True

    def get_settings(self) -> dict[str, object]:
        return {"enabled": True}

    def reset_logs(self) -> None:
        self.calls.append("logs")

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

    def __init__(self, paths: object, version: str) -> None:
        self.paths = paths
        self.version = version

    def build(self) -> FakeFacade:
        return self.facade


def _plugin(tmp_path: Path) -> PluginApi:
    class Plugin(PluginApi):
        environment = SimpleNamespace(
            DECKY_PLUGIN_RUNTIME_DIR=str(tmp_path),
            DECKY_PLUGIN_LOG_DIR=str(tmp_path),
            DECKY_PLUGIN_SETTINGS_DIR=str(tmp_path),
            DECKY_PLUGIN_VERSION="9.9.9",
        )
        builder = cast(type[FacadeBuilder], FakeBuilder)

    return Plugin()


def _fake(plugin: PluginApi) -> FakeFacade:
    return cast(FakeFacade, plugin.facade)


def test_main_builds_the_facade_and_starts_the_watcher(tmp_path: Path) -> None:
    plugin = _plugin(tmp_path)
    asyncio.run(plugin._main())
    assert _fake(plugin).started


def test_callables_delegate_to_the_facade(tmp_path: Path) -> None:
    plugin = _plugin(tmp_path)
    asyncio.run(plugin._main())
    assert asyncio.run(plugin.get_settings()) == {"enabled": True}
    assert asyncio.run(plugin.update_settings({"a": 1})) == {"a": 1}
    assert asyncio.run(plugin.scan_wishlist()) == {"total": 3, "matched": 2}
    assert asyncio.run(plugin.dump_price_block()) == 7
    assert asyncio.run(plugin.account_status())["currency"] == "GBP"
    assert asyncio.run(plugin.connect_account())["notice"] is True
    assert asyncio.run(plugin.follow_account())["currency"] == "EUR"
    asyncio.run(plugin.dismiss_account_notice())
    assert "dismiss" in _fake(plugin).calls


def test_unload_shuts_the_facade_down(tmp_path: Path) -> None:
    plugin = _plugin(tmp_path)
    asyncio.run(plugin._main())
    asyncio.run(plugin._unload())
    assert "shutdown" in _fake(plugin).calls
