from pathlib import Path

import pytest

from decky_ig.domain.settings import Language, Settings, TtlHours
from decky_ig.infrastructure.cef.scripts import Script, ScriptLibrary
from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence
from decky_ig.infrastructure.instant_gaming.extraction.quote_builder import (
    default_quote_builder,
)
from decky_ig.infrastructure.instant_gaming.extraction.stock import (
    Availability,
    default_stock_chain,
)
from decky_ig.infrastructure.instant_gaming.slugs import Launcher, RegionRank

IN_STOCK = "<span> En stock </span>"
ALERT = "Recevoir un e-mail lors de la remise en stock"


def test_settings_coerce_raw_values_to_enums() -> None:
    settings = Settings(ttl_hours=24, language="fr")
    assert settings.ttl_hours is TtlHours.DAY
    assert settings.language is Language.FR


def test_settings_reject_a_non_boolean_switch() -> None:
    with pytest.raises(ValueError, match="enabled"):
        Settings(enabled="yes")


def test_settings_reject_an_unknown_language() -> None:
    with pytest.raises(ValueError, match="language"):
        Settings(language="de")


def test_launchers_are_ranked_steam_first() -> None:
    assert Launcher.of("steam") < Launcher.of("ubisoft") < Launcher.of("epic")
    assert Launcher.of("epic") < Launcher.of("gog")
    assert Launcher.of("uplay") == Launcher.of("rockstar") == Launcher.UBISOFT
    assert Launcher.of("nintendo") is None


@pytest.mark.parametrize(
    ("region", "expected"),
    [
        ([], RegionRank.NO_REGION),
        (["europe"], RegionRank.EUROPE_ONLY),
        (["europe", "us"], RegionRank.EUROPE_SHARED),
        (["global"], RegionRank.EUROPE_SHARED),
        (["latin", "america"], None),
    ],
)
def test_region_ranks(region: list[str], expected: RegionRank | None) -> None:
    assert RegionRank.of(region) is expected


def test_availability_follows_the_page_signals() -> None:
    chain = default_stock_chain()
    assert chain.detect(PageEvidence(IN_STOCK, None)) is Availability.IN_STOCK
    assert chain.detect(PageEvidence(ALERT, None)) is Availability.SOLD_OUT
    assert chain.detect(PageEvidence("x", None)) is Availability.UNKNOWN


def test_quote_builder_trusts_the_stock_label_over_the_price() -> None:
    html = f'itemprop="price" content="12.50" {ALERT}'
    quote = default_quote_builder().build("u", html)
    assert quote is not None
    assert (quote.price_cents, quote.in_stock) == (1250, False)


def test_quote_builder_without_price_or_label_gives_nothing() -> None:
    assert default_quote_builder().build("u", "<html></html>") is None


def test_script_library_wraps_common_and_body(tmp_path: Path) -> None:
    (tmp_path / "common.js").write_text("const A = 1;")
    (tmp_path / "dump.js").write_text("return A;")
    built = ScriptLibrary(tmp_path).build(Script.DUMP, {"x": 1})
    assert "const A = 1;" in built
    assert "return A;" in built
    assert built.endswith('({"x": 1})')
