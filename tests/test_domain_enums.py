from pathlib import Path
from typing import Any

import pytest

from decky_ig.domain.settings import Settings, TtlHours
from decky_ig.infrastructure.cef.scripts import Script, ScriptLibrary
from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence
from decky_ig.infrastructure.instant_gaming.extraction.quote_builder import (
    default_quote_builder,
)
from decky_ig.infrastructure.instant_gaming.extraction.stock import (
    Availability,
    default_stock_chain,
)
from decky_ig.infrastructure.instant_gaming.ranking import Launcher, RegionRank


def _raw(values: dict[str, Any]) -> Settings:
    return Settings(**values)


IN_STOCK = "<span> En stock </span>"
ALERT = "Recevoir un e-mail lors de la remise en stock"


def test_settings_coerce_raw_values_to_the_delay_enum() -> None:
    assert _raw({"ttl_hours": 24}).ttl_hours is TtlHours.DAY


def test_settings_reject_a_non_boolean_switch() -> None:
    with pytest.raises(ValueError, match="enabled"):
        _raw({"enabled": "yes"})


def test_settings_reject_an_unsupported_delay() -> None:
    with pytest.raises(ValueError, match="ttl_hours"):
        _raw({"ttl_hours": 5})


def test_launchers_are_ranked_steam_first() -> None:
    ranked = [Launcher.of(token) for token in ("steam", "ubisoft", "epic", "gog")]
    assert ranked == [Launcher.STEAM, Launcher.UBISOFT, Launcher.EPIC, Launcher.GOG]
    ranks = [int(launcher) for launcher in ranked if launcher is not None]
    assert ranks == sorted(ranks)
    assert len(set(ranks)) == len(ranked)


def test_launcher_aliases_and_unknown_names() -> None:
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
    quote = default_quote_builder().build("u", html, "EUR")
    assert quote is not None
    assert (quote.price.cents, quote.in_stock) == (1250, False)


def test_quote_builder_without_price_or_label_gives_nothing() -> None:
    assert default_quote_builder().build("u", "<html></html>", "EUR") is None


def test_script_library_wraps_shared_code_and_body(tmp_path: Path) -> None:
    (tmp_path / "locales.js").write_text("const L = 0;")
    (tmp_path / "common.js").write_text("const A = 1;")
    (tmp_path / "dump.js").write_text("return A;")
    built = ScriptLibrary(tmp_path, {"en": {"ask": "Ask"}}).build(Script.DUMP, {"x": 1})
    assert 'const PAGE_TEXT = {"en": {"ask": "Ask"}};' in built
    assert built.index("const PAGE_TEXT") < built.index("const L = 0;")
    assert built.index("const L = 0;") < built.index("const A = 1;")
    assert built.index("const A = 1;") < built.index("return A;")
    assert built.endswith('({"x": 1})')
