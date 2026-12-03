import asyncio
import logging
from pathlib import Path

import pytest
from tests.fakes import FakeClock

from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.models import GameRef
from decky_ig.domain.settings import Settings, TtlHours
from decky_ig.infrastructure.instant_gaming.catalog_refresher import CatalogRefresher
from decky_ig.infrastructure.instant_gaming.provider import CatalogLookup
from decky_ig.infrastructure.logo import load_logo_data_uri
from decky_ig.infrastructure.plugin_log import PluginLog
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database


class MemoryStore:
    def __init__(self) -> None:
        self.saved: list[Settings] = []

    def load(self) -> Settings:
        return Settings()

    def save(self, settings: Settings) -> None:
        self.saved.append(settings)


def test_settings_service_applies_and_persists_changes() -> None:
    store = MemoryStore()
    service = SettingsService(store)
    updated = service.update({"enabled": False, "ttl_hours": 24})
    assert updated == Settings(enabled=False, ttl_hours=TtlHours.DAY)
    assert service.ttl().total_seconds() == 24 * 3600
    assert store.saved == [updated]
    assert service.as_payload() == {"enabled": False, "ttl_hours": 24}


def test_settings_service_keeps_its_state_when_a_change_is_invalid() -> None:
    service = SettingsService(MemoryStore())
    with pytest.raises(ValueError, match="ttl_hours"):
        service.update({"ttl_hours": 5})
    assert service.current == Settings()


def test_settings_service_rejects_unknown_settings() -> None:
    with pytest.raises(ValueError, match="unknown setting: language"):
        SettingsService(MemoryStore()).update({"language": "fr"})


class FakeCatalog:
    def __init__(self, entries: dict[str, str], near: list[str] | None = None) -> None:
        self.entries = entries
        self._near = near or []

    async def find(self, name_key: str) -> str | None:
        return self.entries.get(name_key)

    async def near(self, _name_key: str) -> list[str]:
        return self._near


def _url_for(catalog: FakeCatalog, title: str) -> str | None:
    return asyncio.run(CatalogLookup(catalog).url_for(GameRef(1, title)))


def test_lookup_falls_back_to_the_title_without_its_edition() -> None:
    catalog = FakeCatalog({"somegame": "u"})
    assert _url_for(catalog, "Some Game Deluxe Edition") == "u"


def test_lookup_bridges_a_subtitle_through_the_nearest_names() -> None:
    long_key = "shadowtacticsbladesoftheshogunaikoschoice"
    catalog = FakeCatalog({long_key: "u"}, [long_key])
    assert _url_for(catalog, "Shadow Tactics: Aiko's Choice") == "u"


def test_lookup_gives_up_without_a_match() -> None:
    assert _url_for(FakeCatalog({}, ["other"]), "Unknown Game") is None


class FailingReader:
    async def page_urls(self) -> list[str]:
        raise ProviderUnavailableError


class StaticReader:
    async def page_urls(self) -> list[str]:
        return ["https://example.test/not-a-product"]


@pytest.mark.parametrize("reader", [FailingReader(), StaticReader()])
def test_refresh_reports_failure_when_nothing_usable_is_found(
    tmp_path: Path, reader: FailingReader | StaticReader
) -> None:
    store = SqliteCatalogStore(Database(tmp_path / "db.sqlite3"), 1)
    refresher = CatalogRefresher(reader, store, lambda: None)
    assert asyncio.run(refresher.refresh(FakeClock())) is False


def test_plugin_log_writes_and_can_be_reset(tmp_path: Path) -> None:
    path = tmp_path / "logs" / "plugin.log"
    log = PluginLog(path)
    logger = logging.getLogger("decky_ig.test")
    logger.info("first")
    assert "first" in path.read_text(encoding="utf-8")
    log.reset()
    assert path.read_text(encoding="utf-8") == ""
    logger.info("second")
    assert "second" in path.read_text(encoding="utf-8")
    log._detach()


def test_logo_is_embedded_as_a_data_uri(tmp_path: Path) -> None:
    logo = tmp_path / "logo.png"
    logo.write_bytes(b"png")
    assert load_logo_data_uri(logo) == "data:image/png;base64,cG5n"


def test_missing_logo_degrades_to_an_empty_string(tmp_path: Path) -> None:
    assert load_logo_data_uri(tmp_path / "absent.png") == ""
