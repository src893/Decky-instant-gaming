import re

_ROMAN = {
    numeral: value
    for value, numeral in enumerate(
        [
            "i",
            "ii",
            "iii",
            "iv",
            "v",
            "vi",
            "vii",
            "viii",
            "ix",
            "x",
            "xi",
            "xii",
            "xiii",
            "xiv",
            "xv",
            "xvi",
            "xvii",
            "xviii",
            "xix",
            "xx",
        ],
        start=1,
    )
}
_ARABIC = {
    str(value): numeral.upper() for numeral, value in _ROMAN.items() if value > 1
}
_WORD = re.compile(r"\w+")


def _to_arabic(title: str) -> str:
    last = len(title.rstrip())

    def swap(word: re.Match[str]) -> str:
        value = _ROMAN.get(word.group().lower())
        lone = len(word.group()) == 1 and word.end() != last
        return word.group() if value is None or lone else str(value)

    return _WORD.sub(swap, title)


def _to_roman(title: str) -> str:
    return _WORD.sub(lambda word: _ARABIC.get(word.group(), word.group()), title)


def numeral_variants(title: str) -> list[str]:
    """Titles rewritten with arabic then roman numerals (Remnant II <-> 2).

    A lone I, V or X is only read as a numeral at the end of the title, so
    that "I Am Alive" is left alone.
    """
    variants = (_to_arabic(title), _to_roman(title))
    return [variant for variant in variants if variant != title]
