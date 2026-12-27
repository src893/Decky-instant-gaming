import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from tools import translate
from tools.translation import store
from tools.translation.google import GoogleTranslator
from tools.translation.protect import placeholders, protect, restore
from tools.translation.sync import LocalePlan, LocaleSync
from tools.translation.targets import TARGETS, Engine, Target, select
from tools.translation.translator import ProtectingTranslator, TranslationError

from decky_ig.domain.market import SteamLanguage

ENGLISH = {
    "qam": {"title": "Instant Gaming prices", "done": "{matched} of {total}"},
    "page": {"ask": "Refresh?"},
}
FRENCH = Target("french", "fr")


class Echo:
    """Pretends to translate by tagging the text, keeping the spans."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str]]] = []

    def translate(self, texts: Sequence[str], target: Target) -> list[str]:
        self.calls.append((target.steam, list(texts)))
        return [f"[{target.code}] {text}" for text in texts]


class FakeTransport:
    def __init__(self) -> None:
        self.requests: list[tuple[str, dict[str, object]]] = []

    def post(self, url: str, body: dict[str, object]) -> dict[str, object]:
        self.requests.append((url, body))
        contents = body["contents"]
        assert isinstance(contents, list)
        return {"translations": [{"translatedText": text} for text in contents]}


def source_file(tmp_path: Path, document: object = ENGLISH) -> Path:
    path = tmp_path / "english.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_targets_are_exactly_the_steam_languages_but_english() -> None:
    names = {target.steam for target in TARGETS}
    assert names == {language.value for language in SteamLanguage} - {"english"}
    assert len({target.code for target in TARGETS}) == len(TARGETS)


def test_only_latam_needs_the_llm_model() -> None:
    llm = [target.steam for target in TARGETS if target.engine is Engine.LLM]
    assert llm == ["latam"]
    assert next(t for t in TARGETS if t.steam == "latam").code == "es-419"


def test_select_filters_and_rejects_unknown_names() -> None:
    assert [t.steam for t in select(["french"])] == ["french"]
    assert select([]) == TARGETS
    with pytest.raises(ValueError, match="klingon"):
        select(["klingon"])


def test_protect_marks_placeholders_and_brands_and_escapes_html() -> None:
    marked = protect("Show Instant Gaming: {total} <b> & more")
    assert marked.count('translate="no"') == 2
    assert "&lt;b&gt; &amp; more" in marked
    assert restore(marked) == "Show Instant Gaming: {total} <b> & more"


def test_google_translator_asks_for_html_and_the_llm_model_when_needed() -> None:
    transport = FakeTransport()
    translator = GoogleTranslator(transport, "proj")
    translator.translate(["a"], FRENCH)
    translator.translate(["b"], Target("latam", "es-419", Engine.LLM))
    (url, nmt), (_, llm) = transport.requests
    assert url.endswith("/projects/proj:translateText")
    assert nmt["mimeType"] == "text/html"
    assert "model" not in nmt
    assert nmt["sourceLanguageCode"] == "en"
    assert nmt["targetLanguageCode"] == "fr"
    assert (
        llm["model"] == "projects/proj/locations/global/models/general/translation-llm"
    )


def test_google_translator_tolerates_an_empty_answer() -> None:
    class Empty:
        def post(self, _url: str, _body: dict[str, object]) -> dict[str, object]:
            return {"translations": "nope"}

    assert GoogleTranslator(Empty(), "p").translate(["a"], FRENCH) == []


def test_the_protecting_translator_restores_text_and_keeps_placeholders() -> None:
    translator = ProtectingTranslator(Echo())
    result = translator.translate(["{matched} of {total} on Instant Gaming"], FRENCH)
    assert result == ["[fr] {matched} of {total} on Instant Gaming"]
    assert placeholders(result[0]) == ["{matched}", "{total}"]


@pytest.mark.parametrize("answer", ["", "plain text", "{matched} only"])
def test_a_translation_that_loses_a_placeholder_or_is_empty_is_rejected(
    answer: str,
) -> None:
    class Lossy:
        def translate(self, texts: Sequence[str], _target: Target) -> list[str]:
            return [answer for _ in texts]

    with pytest.raises(TranslationError):
        ProtectingTranslator(Lossy()).translate(["{matched} of {total}"], FRENCH)


def test_flatten_and_nest_round_trip_in_source_order() -> None:
    flat = store.flatten(ENGLISH)
    assert list(flat) == ["qam.title", "qam.done", "page.ask"]
    assert store.nest(dict(reversed(list(flat.items()))), list(flat)) == ENGLISH


def test_a_missing_file_reads_as_empty(tmp_path: Path) -> None:
    assert store.read(tmp_path / "none.json") == {}


def test_first_run_translates_everything_and_remembers_the_source(
    tmp_path: Path,
) -> None:
    out, echo = tmp_path / "out", Echo()
    plan = LocalePlan(source_file(tmp_path), out)
    assert LocaleSync(echo, plan).run((FRENCH,)) == 3
    written = json.loads((out / "french.json").read_text(encoding="utf-8"))
    assert written["page"]["ask"] == "[fr] Refresh?"
    assert list(written["qam"]) == ["title", "done"]
    assert json.loads((out / "english.json").read_text(encoding="utf-8")) == ENGLISH


def test_second_run_sends_nothing_then_only_what_changed(tmp_path: Path) -> None:
    out, echo = tmp_path / "out", Echo()
    source = source_file(tmp_path)
    LocaleSync(echo, LocalePlan(source, out)).run((FRENCH,))
    echo.calls.clear()
    assert LocaleSync(echo, LocalePlan(source, out)).run((FRENCH,)) == 0
    assert echo.calls == []
    changed = {**ENGLISH, "page": {"ask": "Refresh the price?"}}
    source_file(tmp_path, changed)
    assert LocaleSync(echo, LocalePlan(source, out)).run((FRENCH,)) == 1
    assert echo.calls == [("french", ["Refresh the price?"])]


def test_a_language_added_later_is_translated_in_full(tmp_path: Path) -> None:
    out, echo = tmp_path / "out", Echo()
    source = source_file(tmp_path)
    LocaleSync(echo, LocalePlan(source, out)).run((FRENCH,))
    german = Target("german", "de")
    assert LocaleSync(echo, LocalePlan(source, out)).run((german,)) == 3


def test_cli_dry_run_lists_the_pending_texts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    arguments = ["--source", str(source_file(tmp_path)), "--out", str(tmp_path / "o")]
    code = translate.main([*arguments, "--only", "french", "--dry-run"])
    assert code == 0
    assert capsys.readouterr().out == "french: 3 text(s)\n"


def test_cli_translates_with_the_configured_translator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(translate, "_translator", Echo)
    source, out = source_file(tmp_path), tmp_path / "o"
    args = ["--source", str(source), "--out", str(out), "--only", "french"]
    assert translate.main(args) == 0
    assert (out / "french.json").exists()


def test_the_real_translator_is_built_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "proj")
    monkeypatch.setenv("GOOGLE_ACCESS_TOKEN", "token")
    assert isinstance(translate._translator(), ProtectingTranslator)
