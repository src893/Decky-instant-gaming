"""Where the player is: the language of the site and the currency of the prices."""

from dataclasses import dataclass

SITE_LANGUAGES = {
    "english": "en",
    "french": "fr",
    "german": "de",
    "spanish": "es",
    "latam": "es",
    "italian": "it",
    "portuguese": "pt",
    "brazilian": "br",
    "danish": "da",
    "dutch": "nl",
    "polish": "pl",
}
FALLBACK_LANGUAGE = "en"
SUPPORTED_CURRENCIES = frozenset(
    {
        "EUR",
        "USD",
        "GBP",
        "DKK",
        "CHF",
        "BRL",
        "CAD",
        "RSD",
        "CZK",
        "AUD",
        "SEK",
        "PLN",
        "NOK",
        "AED",
    }
)
FALLBACK_CURRENCY = "USD"
# Currency Steam prices a country in. The first block was measured on a Steam
# Deck (store browse service); the euro block is every euro-zone member.
COUNTRY_CURRENCIES = {
    **dict.fromkeys(
        ("FR", "DE", "ES", "IT", "NL", "BE", "SE", "DK", "CZ", "RS"), "EUR"
    ),
    **dict.fromkeys(
        ("AT", "IE", "PT", "FI", "GR", "LU", "SK", "SI", "EE", "LV", "LT"), "EUR"
    ),
    **dict.fromkeys(("MT", "CY", "HR"), "EUR"),
    "US": "USD",
    "CA": "CAD",
    "AU": "AUD",
    "GB": "GBP",
    "PL": "PLN",
    "NO": "NOK",
    "CH": "CHF",
    "BR": "BRL",
    "AE": "AED",
    "JP": "JPY",
}


@dataclass(frozen=True, slots=True)
class SteamLocale:
    """What the Steam store says about the player, as it says it."""

    country: str
    steam_language: str


@dataclass(frozen=True, slots=True)
class Market:
    language: str
    country: str | None
    currency: str


DEFAULT_MARKET = Market(FALLBACK_LANGUAGE, None, FALLBACK_CURRENCY


def site_language(steam_language: str) -> str:
    return SITE_LANGUAGES.get(steam_language.lower(), FALLBACK_LANGUAGE)


def effective_currency(code: str | None) -> str:
    """The currency to show: the player's own, or dollars if the site lacks it."""
    return code if code in SUPPORTED_CURRENCIES else FALLBACK_CURRENCY
