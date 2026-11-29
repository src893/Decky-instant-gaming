import pytest

from decky_ig.domain.pricing import format_price
from decky_ig.domain.title import normalize


@pytest.mark.parametrize(
    ("title", "key"),
    [
        ("Warhammer 40,000: Space Marine 2", "warhammer40000spacemarine2"),
        ("Baldur\u2019s Gate™ 3", "baldursgate3"),
        ("Pokémon Légendes", "pokemonlegendes"),
        ("Hades II", "hadesii"),
        ("METAL GEAR SOLID \u0394: SNAKE EATER", "metalgearsoliddeltasnakeeater"),
        ("日本語", ""),
    ],
)
def test_normalize(title: str, key: str) -> None:
    assert normalize(title) == key


@pytest.mark.parametrize(
    ("cents", "text"), [(1499, "14,99€"), (1099, "10,99€"), (5, "0,05€")]
)
def test_format_price(cents: int, text: str) -> None:
    assert format_price(cents) == text
