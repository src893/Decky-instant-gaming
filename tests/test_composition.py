import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

from decky_ig.composition import FacadeBuilder
from decky_ig.infrastructure.paths import AppPaths


def _load_main() -> ModuleType:
    spec = importlib.util.spec_from_file_location("plugin_main", "main.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_builder_wires_a_complete_facade(tmp_path: Path) -> None:
    facade = FacadeBuilder(AppPaths(tmp_path, tmp_path, tmp_path)).build()
    assert facade.settings.current.enabled
    assert len(facade.closers) == 2


@pytest.fixture
def decky(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    module = ModuleType("decky")
    module.__dict__.update(
        DECKY_PLUGIN_RUNTIME_DIR=str(tmp_path),
        DECKY_PLUGIN_LOG_DIR=str(tmp_path),
        DECKY_PLUGIN_SETTINGS_DIR=str(tmp_path),
        DECKY_PLUGIN_VERSION="0.0.0",
    )
    monkeypatch.setitem(sys.modules, "decky", module)
    return module


CALLABLES = (
    "_main",
    "_unload",
    "get_settings",
    "update_settings",
    "clear_cache",
    "reset_logs",
    "scan_wishlist",
    "dump_price_block",
    "account_status",
    "dismiss_account_notice",
    "connect_account",
    "follow_account",
)


def test_main_module_exposes_a_loadable_plugin(decky: ModuleType) -> None:
    plugin = _load_main().Plugin()
    assert all(callable(getattr(plugin, name)) for name in CALLABLES)
    assert _load_main().Plugin.environment is decky


@pytest.mark.usefixtures("decky")
def test_plugin_starts_and_stops_for_real() -> None:
    module = _load_main()

    async def lifecycle() -> dict[str, object]:
        plugin = module.Plugin()
        await plugin._main()
        settings: dict[str, object] = await plugin.get_settings()
        await plugin._unload()
        return settings

    assert asyncio.run(lifecycle())["enabled"] is True
