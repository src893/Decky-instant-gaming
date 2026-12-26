"""The texts the plugin shows, grouped by the surface that shows them."""

from collections.abc import Mapping
from enum import StrEnum

from decky_ig.domain.market import SteamLanguage


class Section(StrEnum):
    QAM = "qam"
    PAGE = "page"


Texts = Mapping[str, str]

LANGUAGE_TAGS: Mapping[SteamLanguage, str] = {
    SteamLanguage.ENGLISH: "en",
    SteamLanguage.GERMAN: "de",
    SteamLanguage.FRENCH: "fr",
    SteamLanguage.ITALIAN: "it",
    SteamLanguage.KOREANA: "ko",
    SteamLanguage.SPANISH: "es",
    SteamLanguage.SCHINESE: "zh-cn",
    SteamLanguage.TCHINESE: "zh-tw",
    SteamLanguage.RUSSIAN: "ru",
    SteamLanguage.THAI: "th",
    SteamLanguage.JAPANESE: "ja",
    SteamLanguage.PORTUGUESE: "pt",
    SteamLanguage.POLISH: "pl",
    SteamLanguage.DANISH: "da",
    SteamLanguage.DUTCH: "nl",
    SteamLanguage.FINNISH: "fi",
    SteamLanguage.NORWEGIAN: "no",
    SteamLanguage.SWEDISH: "sv",
    SteamLanguage.HUNGARIAN: "hu",
    SteamLanguage.CZECH: "cs",
    SteamLanguage.ROMANIAN: "ro",
    SteamLanguage.TURKISH: "tr",
    SteamLanguage.BRAZILIAN: "pt-br",
    SteamLanguage.BULGARIAN: "bg",
    SteamLanguage.GREEK: "el",
    SteamLanguage.ARABIC: "ar",
    SteamLanguage.UKRAINIAN: "uk",
    SteamLanguage.LATAM: "es-419",
    SteamLanguage.VIETNAMESE: "vi",
}

ALIASES: Mapping[str, SteamLanguage] = {"sc_schinese": SteamLanguage.SCHINESE}


def steam_language(name: str | None) -> SteamLanguage:
    """The language named by Steam, or English when the name is unknown."""
    key = (name or "").strip().lower()
    try:
        return ALIASES.get(key) or SteamLanguage(key)
    except ValueError:
        return SteamLanguage.ENGLISH
