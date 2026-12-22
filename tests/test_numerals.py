import pytest
from hypothesis import given
from hypothesis import strategies as st

from decky_ig.domain.numerals import numeral_variants
from decky_ig.domain.title import candidate_keys


@pytest.mark.parametrize(
    ("title", "variants"),
    [
        ("Remnant II", ["Remnant 2"]),
        ("Remnant 2", ["Remnant II"]),
        ("Dragon Quest XI", ["Dragon Quest 11"]),
        ("Final Fantasy VII Remake", ["Final Fantasy 7 Remake"]),
        ("Titan Quest II", ["Titan Quest 2"]),
        ("Hades", []),
        ("I Am Alive", []),
        ("Planet X", ["Planet 10"]),
        ("Mixed Civil Vivid", []),
        ("Warhammer 40,000: Space Marine 2", ["Warhammer 40,000: Space Marine II"]),
    ],
)
def test_numeral_variants(title: str, variants: list[str]) -> None:
    assert numeral_variants(title) == variants


def test_candidate_keys_try_the_numeral_forms_after_the_exact_title() -> None:
    assert candidate_keys("REMNANT II®") == ["remnantii", "remnant2", "remnantiivr"]


def test_candidate_keys_combine_editions_and_numerals() -> None:
    keys = candidate_keys("Titan Quest II: Deluxe Edition")
    assert keys[:2] == ["titanquestiideluxeedition", "titanquestii"]
    assert "titanquest2" in keys


@given(st.text(max_size=40))
def test_variants_never_repeat_the_title(title: str) -> None:
    assert title not in numeral_variants(title)


def test_candidate_keys_drop_the_conjunction_and_try_the_vr_edition() -> None:
    keys = candidate_keys("Heroes of Might and Magic: Olden Era")
    assert "heroesofmightmagicoldenera" in keys
    assert "halflifealyxvr" in candidate_keys("Half-Life: Alyx")


def test_a_title_without_conjunction_has_no_such_variant() -> None:
    assert candidate_keys("Hades") == ["hades", "hadesvr"]
