import pytest

from decky_ig.infrastructure.instant_gaming.extraction.price import default_price_chain
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy
from decky_ig.infrastructure.instant_gaming.slugs import SlugParser

PRODUCT = (
    "https://www.instant-gaming.com/fr/3524-acheter-"
    "warhammer-40000-space-marine-2-pc-jeu-steam-europe/"
)
AGENT = "decky-instant-gaming/0.1 (test)"


@pytest.mark.parametrize(
    ("html", "cents"),
    [
        ('{"price": "14.99"}', 1499),
        ('<meta property="product:price:amount" content="9,5">', 950),
        ('{"price":7}', 700),
        ("<html></html>", None),
    ],
)
def test_parse_price(html: str, cents: int | None) -> None:
    assert default_price_chain().extract(html) == cents


def test_product_url_is_parsed() -> None:
    entry = SlugParser().parse(PRODUCT)
    assert entry is not None
    assert entry.name_key == "warhammer40000spacemarine2"
    assert entry.rank == 0


def test_non_steam_url_is_ignored() -> None:
    assert SlugParser().parse(PRODUCT.replace("steam-", "")) is None


def test_robots_blocks_before_loading() -> None:
    assert not RobotsPolicy(AGENT).allowed(PRODUCT)


def test_robots_wildcard_rules() -> None:
    policy = RobotsPolicy(AGENT)
    policy.load("User-agent: *\nDisallow: /fr/rechercher/\n")
    assert policy.allowed(PRODUCT)
    assert not policy.allowed("https://x.test/fr/rechercher/?q=a")


def test_robots_longest_rule_wins() -> None:
    policy = RobotsPolicy(AGENT)
    policy.load("User-agent: *\nDisallow: /fr/\nAllow: /fr/3524-\n")
    assert policy.allowed(PRODUCT)


def test_robots_specific_agent_overrides_wildcard() -> None:
    policy = RobotsPolicy(AGENT)
    policy.load(
        "User-agent: *\nDisallow: /\n\nUser-agent: decky-instant-gaming\nDisallow:\n"
    )
    assert policy.allowed(PRODUCT)
