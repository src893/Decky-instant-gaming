import pytest

from decky_ig.infrastructure.instant_gaming.slugs import SlugParser

BASE = "https://www.instant-gaming.com/fr"
CITIES = "8863-acheter-cities-skylines-ii-pc-jeu-steam-europe-us-canada"
EXPANSION = "24041-acheter-cities-skylines-ii-expansion-pass-2-pc-steam"
LATIN = "18892-acheter-cities-skylines-ii-pc-jeu-steam-latin-america"


@pytest.mark.parametrize(
    ("slug", "key", "rank"),
    [
        (CITIES, "citiesskylinesii", 1),
        (EXPANSION, "citiesskylinesiiexpansionpass2", 2),
        ("99-acheter-some-game-pc-jeu-steam-europe", "somegame", 0),
        ("5-acheter-among-us-pc-jeu-steam", "amongus", 2),
        ("6-acheter-steam-world-heist-pc-jeu-steam-global", "steamworldheist", 1),
        ("4232-acheter-jeu-steam-game-dev-tycoon", "gamedevtycoon", 2),
        (
            "15968-acheter-dying-light-2-stay-human-reloaded-edition-reloaded-edition-pc-jeu-steam",
            "dyinglight2stayhumanreloadededition",
            2,
        ),
        ("9-acheter-anno-2070-pc-jeu-ubisoft-connect", "anno2070", 12),
        ("7-acheter-far-cry-6-pc-jeu-ubisoft-connect-europe", "farcry6", 10),
        ("8-acheter-gta-v-pc-rockstar-games-launcher", "gtav", 12),
        (
            "5679-acheter-red-dead-redemption-2-pc-jeu-rockstar",
            "reddeadredemption2",
            12,
        ),
        (
            "2584-acheter-red-dead-redemption-2-special-edition-special-edition-pc-jeu-rockstar",
            "reddeadredemption2specialedition",
            12,
        ),
        ("5679-acheter-cle-rockstar-red-dead-redemption-2", "reddeadredemption2", 12),
        ("77-acheter-cle-rockstar-games-launcher-gta-v", "gtav", 12),
        ("5985-acheter-cle-epic-games-maneater", "maneater", 17),
        ("5986-acheter-maneater-pc-jeu-epic-games", "maneater", 17),
        ("5987-acheter-maneater-pc-jeu-epic-games-europe", "maneater", 15),
        ("5988-acheter-epic-mickey-rebrushed-pc-jeu-steam", "epicmickeyrebrushed", 2),
    ],
)
def test_region_ranking(slug: str, key: str, rank: int) -> None:
    entry = SlugParser().parse(f"{BASE}/{slug}/")
    assert entry is not None
    assert (entry.name_key, entry.rank) == (key, rank)


def test_keys_for_other_regions_are_ignored() -> None:
    assert SlugParser().parse(f"{BASE}/{LATIN}/") is None


def test_gog_keys_rank_after_the_other_launchers() -> None:
    slug = "12807-acheter-cyberpunk-2077-phantom-liberty-pc-jeu-gog-com"
    entry = SlugParser().parse(f"{BASE}/{slug}/")
    assert entry is not None
    assert entry.name_key == "cyberpunk2077phantomliberty"
    assert entry.rank == 22


@pytest.mark.parametrize(
    "slug",
    [
        "1707-acheter-cle-nintendo-pokemon-y-3ds",
        "12-acheter-cle-epic-games",
        "13-acheter-epic-mickey-switch",
    ],
)
def test_non_pc_or_nameless_slugs_are_ignored(slug: str) -> None:
    assert SlugParser().parse(f"{BASE}/{slug}/") is None
