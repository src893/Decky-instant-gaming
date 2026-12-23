import re

from decky_ig.domain.market import SiteLanguage

LANGUAGE_SEGMENT = re.compile(r"^(https://[^/]+)/[a-z]{2}/")


def localize(url: str, language: SiteLanguage) -> str:
    """The same product page under another language segment (`/fr/` -> `/en/`)."""
    return LANGUAGE_SEGMENT.sub(rf"\1/{language}/", url, count=1)
