import re
import unicodedata

from decky_ig.domain.numerals import numeral_variants

_ACCENT_GROUPS = {
    "a": "àáâãäå",
    "c": "ç",
    "e": "èéêë",
    "i": "ìíîï",
    "n": "ñ",
    "o": "òóôõö",
    "u": "ùúûü",
    "y": "ýÿ",
    "oe": "œ",
    "ae": "æ",
    "ss": "ß",
    "delta": "δ",
    "": "™®©",
}
_FOLDS = {ord(char): plain for plain, chars in _ACCENT_GROUPS.items() for char in chars}
_DIGIT_GROUP = re.compile(r"(?<=\d),(?=\d)")
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_EDITION = re.compile(
    r"[\s:\u2013\u2014-]*(?:(?:complete|definitive|enhanced|reloaded|anniversary"
    r"|ultimate|deluxe|gold|goty|remastered|legendary|premium|standard"
    r"|director['\u2019]?s)\s+)+(?:edition|cut)\s*$",
    re.IGNORECASE,
)


def _fold(title: str) -> str:
    """Lowercase, drop thousands separators and strip diacritics."""
    folded = _DIGIT_GROUP.sub("", title.lower()).translate(_FOLDS)
    decomposed = unicodedata.normalize("NFKD", folded)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def normalize(title: str) -> str:
    return _NON_ALNUM.sub("", _fold(title))


def is_latin(title: str) -> bool:
    """False when letters outside ASCII survive folding (Cyrillic, CJK, ...)."""
    return all(c.isascii() or not c.isalpha() for c in _fold(title))


MIN_PART = 8


def _bridges(key: str, candidate: str) -> bool:
    splits = range(MIN_PART, len(key) - MIN_PART + 1)
    return any(
        candidate.startswith(key[:cut]) and candidate.endswith(key[cut:])
        for cut in splits
    )


def bridge_key(key: str, candidates: list[str]) -> str | None:
    hits = [c for c in candidates if len(c) > len(key) and _bridges(key, c)]
    return hits[0] if len(hits) == 1 else None


def candidate_keys(title: str) -> list[str]:
    """Catalog keys worth trying; empty when the title cannot be matched safely."""
    if not is_latin(title):
        return []
    plain = [title, _EDITION.sub("", title)]
    titles = plain + [v for item in plain for v in numeral_variants(item)]
    keys = dict.fromkeys(normalize(item) for item in titles)
    return [key for key in keys if key]
