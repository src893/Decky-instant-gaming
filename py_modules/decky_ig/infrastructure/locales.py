import json
import logging
from collections.abc import Mapping
from functools import cache
from pathlib import Path

from decky_ig.domain.locale import Section, Texts
from decky_ig.domain.market import SteamLanguage

LOG = logging.getLogger(__name__)
Document = Mapping[str, Texts]


@cache
def _load(path: Path) -> Document:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        LOG.warning("locale file unreadable: %s", path.name)
        return {}
    return document if isinstance(document, dict) else {}


class JsonMessageCatalog:
    """Reads `<language>.json`; any missing text falls back to English."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def section(self, language: SteamLanguage, section: Section) -> Texts:
        english = self._texts(SteamLanguage.ENGLISH, section)
        return {**english, **self._texts(language, section)}

    def _texts(self, language: SteamLanguage, section: Section) -> Texts:
        document = _load(self._directory / f"{language}.json")
        texts = document.get(section, {})
        return {k: v for k, v in texts.items() if isinstance(v, str) and v.strip()}
