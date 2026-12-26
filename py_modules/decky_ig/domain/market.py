"""Where the player is: the language of the site and the currency of the prices."""

from dataclasses import dataclass
from enum import StrEnum


class SteamLanguage(StrEnum):
    ENGLISH = "english"
    FRENCH = "french"
    GERMAN = "german"
    SPANISH = "spanish"
    LATAM = "latam"
    ITALIAN = "italian"
    PORTUGUESE = "portuguese"
    BRAZILIAN = "brazilian"
    DANISH = "danish"
    DUTCH = "dutch"
    POLISH = "polish"
    KOREANA = "koreana"
    SCHINESE = "schinese"
    TCHINESE = "tchinese"
    RUSSIAN = "russian"
    THAI = "thai"
    JAPANESE = "japanese"
    FINNISH = "finnish"
    NORWEGIAN = "norwegian"
    SWEDISH = "swedish"
    HUNGARIAN = "hungarian"
    CZECH = "czech"
    ROMANIAN = "romanian"
    TURKISH = "turkish"
    BULGARIAN = "bulgarian"
    GREEK = "greek"
    ARABIC = "arabic"
    UKRAINIAN = "ukrainian"
    VIETNAMESE = "vietnamese"


class SiteLanguage(StrEnum):
    EN = "en"
    FR = "fr"
    DE = "de"
    ES = "es"
    IT = "it"
    PT = "pt"
    BR = "br"
    DA = "da"
    NL = "nl"
    PL = "pl"


class Currency(StrEnum):
    """ISO codes of the currencies Steam prices in; JPY is not offered by the site."""

    EUR = "EUR"
    USD = "USD"
    GBP = "GBP"
    DKK = "DKK"
    CHF = "CHF"
    BRL = "BRL"
    CAD = "CAD"
    RSD = "RSD"
    CZK = "CZK"
    AUD = "AUD"
    SEK = "SEK"
    PLN = "PLN"
    NOK = "NOK"
    AED = "AED"
    JPY = "JPY"


SITE_LANGUAGES = {
    SteamLanguage.ENGLISH: SiteLanguage.EN,
    SteamLanguage.FRENCH: SiteLanguage.FR,
    SteamLanguage.GERMAN: SiteLanguage.DE,
    SteamLanguage.SPANISH: SiteLanguage.ES,
    SteamLanguage.LATAM: SiteLanguage.ES,
    SteamLanguage.ITALIAN: SiteLanguage.IT,
    SteamLanguage.PORTUGUESE: SiteLanguage.PT,
    SteamLanguage.BRAZILIAN: SiteLanguage.BR,
    SteamLanguage.DANISH: SiteLanguage.DA,
    SteamLanguage.DUTCH: SiteLanguage.NL,
    SteamLanguage.POLISH: SiteLanguage.PL,
}
DEFAULT_LANGUAGE = SiteLanguage.EN
SUPPORTED_CURRENCIES = frozenset(Currency) - {Currency.JPY}
DEFAULT_CURRENCY = Currency.USD


class Country(StrEnum):
    FRANCE = "FR"
    GERMANY = "DE"
    SPAIN = "ES"
    ITALY = "IT"
    NETHERLANDS = "NL"
    BELGIUM = "BE"
    SWEDEN = "SE"
    DENMARK = "DK"
    CZECHIA = "CZ"
    SERBIA = "RS"
    AUSTRIA = "AT"
    IRELAND = "IE"
    PORTUGAL = "PT"
    FINLAND = "FI"
    GREECE = "GR"
    LUXEMBOURG = "LU"
    SLOVAKIA = "SK"
    SLOVENIA = "SI"
    ESTONIA = "EE"
    LATVIA = "LV"
    LITHUANIA = "LT"
    MALTA = "MT"
    CYPRUS = "CY"
    CROATIA = "HR"
    UNITED_STATES = "US"
    CANADA = "CA"
    AUSTRALIA = "AU"
    UNITED_KINGDOM = "GB"
    POLAND = "PL"
    NORWAY = "NO"
    SWITZERLAND = "CH"
    BRAZIL = "BR"
    UNITED_ARAB_EMIRATES = "AE"
    JAPAN = "JP"


# Currency Steam prices a country in. The first block was measured on store;
# The euro block is every euro-zone member.
COUNTRY_CURRENCIES = {
    **dict.fromkeys(
        (
            Country.FRANCE,
            Country.GERMANY,
            Country.SPAIN,
            Country.ITALY,
            Country.NETHERLANDS,
            Country.BELGIUM,
            Country.SWEDEN,
            Country.DENMARK,
            Country.CZECHIA,
            Country.SERBIA,
        ),
        Currency.EUR,
    ),
    **dict.fromkeys(
        (
            Country.AUSTRIA,
            Country.IRELAND,
            Country.PORTUGAL,
            Country.FINLAND,
            Country.GREECE,
            Country.LUXEMBOURG,
            Country.SLOVAKIA,
            Country.SLOVENIA,
            Country.ESTONIA,
            Country.LATVIA,
            Country.LITHUANIA,
        ),
        Currency.EUR,
    ),
    **dict.fromkeys(
        (Country.MALTA, Country.CYPRUS, Country.CROATIA),
        Currency.EUR,
    ),
    Country.UNITED_STATES: Currency.USD,
    Country.CANADA: Currency.CAD,
    Country.AUSTRALIA: Currency.AUD,
    Country.UNITED_KINGDOM: Currency.GBP,
    Country.POLAND: Currency.PLN,
    Country.NORWAY: Currency.NOK,
    Country.SWITZERLAND: Currency.CHF,
    Country.BRAZIL: Currency.BRL,
    Country.UNITED_ARAB_EMIRATES: Currency.AED,
    Country.JAPAN: Currency.JPY,
}


@dataclass(frozen=True, slots=True)
class SteamLocale:
    """What the Steam store says about the player, as it says it."""

    country: str
    steam_language: str


@dataclass(frozen=True, slots=True, repr=False)
class Market:
    language: SiteLanguage
    country: Country | None
    currency: Currency

    def __repr__(self) -> str:
        return (
            f"Market(language={self.language.value!r}, "
            f"country={self.country and self.country.value!r}, "
            f"currency={self.currency.value!r})"
        )


DEFAULT_MARKET = Market(DEFAULT_LANGUAGE, None, DEFAULT_CURRENCY)


def site_language(steam_language: str) -> SiteLanguage:
    try:
        return SITE_LANGUAGES[SteamLanguage(steam_language.lower())]
    except (KeyError, ValueError):
        return DEFAULT_LANGUAGE


def supported_currency(code: str | None) -> Currency | None:
    try:
        currency = Currency(code or "")
    except ValueError:
        return None
    return currency if currency in SUPPORTED_CURRENCIES else None


def effective_currency(code: str | None) -> Currency:
    """The currency to show."""
    return supported_currency(code) or DEFAULT_CURRENCY


def known_country(code: str) -> Country | None:
    """The country of a code, or None when its currency is not known upfront."""
    try:
        return Country(code)
    except ValueError:
        return None
