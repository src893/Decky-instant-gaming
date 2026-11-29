import re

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
    r"[\s:\u2013-]*(?:(?:complete|definitive|enhanced|reloaded|anniversary|ultimate"
    r"|deluxe|gold|goty|remastered|legendary|premium|standard|director['\u2019]?s)"
    r"\s+)+(?:edition|cut)\s*$",
    re.IGNORECASE,
)


def normalize(title: str) -> str:
    folded = _DIGIT_GROUP.sub("", title.lower()).translate(_FOLDS)
    return _NON_ALNUM.sub("", folded)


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
    full = normalize(title)
    bare = normalize(_EDITION.sub("", title))
    return [full] if bare in ("", full) else [full, bare]
