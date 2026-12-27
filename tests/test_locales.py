import json
import re
from pathlib import Path

import pytest

from decky_ig.application.locale_service import LocaleService
from decky_ig.domain.locale import LANGUAGE_TAGS, Section, steam_language
from decky_ig.domain.market import SteamLanguage
from decky_ig.infrastructure.locales import JsonMessageCatalog
from decky_ig.infrastructure.paths import LOCALES_DIR

PLACEHOLDER = re.compile(r"\{\w+\}")


def write(directory: Path, language: str, content: object) -> None:
    directory.mkdir(exist_ok=True)
    (directory / f"{language}.json").write_text(json.dumps(content), encoding="utf-8")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("French", SteamLanguage.FRENCH),
        (" latam ", SteamLanguage.LATAM),
        ("sc_schinese", SteamLanguage.SCHINESE),
        ("klingon", SteamLanguage.ENGLISH),
        ("", SteamLanguage.ENGLISH),
        (None, SteamLanguage.ENGLISH),
    ],
)
def test_steam_language_resolves_names_with_an_english_fallback(
    name: str | None, expected: SteamLanguage
) -> None:
    assert steam_language(name) is expected


def test_every_steam_language_has_a_unique_page_tag() -> None:
    assert set(LANGUAGE_TAGS) == set(SteamLanguage)
    assert len(set(LANGUAGE_TAGS.values())) == len(SteamLanguage)


def test_a_missing_text_falls_back_to_english(tmp_path: Path) -> None:
    write(tmp_path, "english", {"qam": {"a": "A", "b": "B"}})
    write(tmp_path, "french", {"qam": {"a": "Á"}})
    texts = JsonMessageCatalog(tmp_path).section(SteamLanguage.FRENCH, Section.QAM)
    assert texts == {"a": "Á", "b": "B"}


def test_blank_or_non_text_values_are_ignored(tmp_path: Path) -> None:
    write(tmp_path, "english", {"qam": {"a": "A", "b": "B"}})
    write(tmp_path, "german", {"qam": {"a": " ", "b": 3}})
    texts = JsonMessageCatalog(tmp_path).section(SteamLanguage.GERMAN, Section.QAM)
    assert texts == {"a": "A", "b": "B"}


def test_a_missing_file_gives_english(tmp_path: Path) -> None:
    write(tmp_path, "english", {"page": {"ask": "Ask"}})
    texts = JsonMessageCatalog(tmp_path).section(SteamLanguage.THAI, Section.PAGE)
    assert texts == {"ask": "Ask"}


@pytest.mark.parametrize("content", ["{broken", "[1, 2]"])
def test_an_unreadable_file_is_ignored(tmp_path: Path, content: str) -> None:
    write(tmp_path, "english", {"qam": {"a": "A"}})
    (tmp_path / "dutch.json").write_text(content, encoding="utf-8")
    texts = JsonMessageCatalog(tmp_path).section(SteamLanguage.DUTCH, Section.QAM)
    assert texts == {"a": "A"}


def test_page_texts_are_keyed_by_language_tag(tmp_path: Path) -> None:
    write(tmp_path, "english", {"page": {"ask": "Ask"}})
    write(tmp_path, "latam", {"page": {"ask": "Preguntar"}})
    texts = LocaleService(JsonMessageCatalog(tmp_path)).page_texts()
    assert texts["en"] == {"ask": "Ask"}
    assert texts["es-419"] == {"ask": "Preguntar"}
    assert set(texts) == set(LANGUAGE_TAGS.values())


def _document(language: SteamLanguage) -> dict[str, dict[str, str]]:
    text = (LOCALES_DIR / f"{language}.json").read_text(encoding="utf-8")
    document: dict[str, dict[str, str]] = json.loads(text)
    return document


def _shipped() -> list[SteamLanguage]:
    """English always; the generated languages once fetched or generated."""
    names = {path.stem for path in LOCALES_DIR.glob("*.json")}
    return [language for language in SteamLanguage if language.value in names]


def test_english_ships_with_the_repository() -> None:
    assert SteamLanguage.ENGLISH in _shipped()
    assert set(_document(SteamLanguage.ENGLISH)) == {s.value for s in Section}


def test_no_shipped_file_is_unknown() -> None:
    names = {path.stem for path in LOCALES_DIR.glob("*.json")}
    assert names <= {language.value for language in SteamLanguage}


@pytest.mark.parametrize("language", _shipped())
def test_a_shipped_file_has_the_english_keys_and_placeholders(
    language: SteamLanguage,
) -> None:
    english, document = _document(SteamLanguage.ENGLISH), _document(language)
    assert set(document) == {section.value for section in Section}
    for section, texts in english.items():
        assert list(document[section]) == list(texts), (language, section)
        for key, text in texts.items():
            translated = document[section][key]
            assert translated.strip(), (language, key)
            assert sorted(PLACEHOLDER.findall(translated)) == sorted(
                PLACEHOLDER.findall(text)
            ), (language, key)
