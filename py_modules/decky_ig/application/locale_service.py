from collections.abc import Mapping

from decky_ig.domain.locale import LANGUAGE_TAGS, Section, Texts, steam_language
from decky_ig.domain.ports import MessageCatalog


class LocaleService:
    """Serves the texts of the QAM and of the injected pages."""

    def __init__(self, catalog: MessageCatalog) -> None:
        self._catalog = catalog

    def messages(self, language: str | None) -> Texts:
        return self._catalog.section(steam_language(language), Section.QAM)

    def page_texts(self) -> Mapping[str, Texts]:
        return {
            tag: self._catalog.section(language, Section.PAGE)
            for language, tag in LANGUAGE_TAGS.items()
        }
