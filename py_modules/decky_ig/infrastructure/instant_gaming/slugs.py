import re
from enum import IntEnum

from decky_ig.domain.models import CatalogEntry
from decky_ig.domain.title import normalize

PRODUCT_URL = re.compile(
    r"^https://www\.instant-gaming\.com/fr/\d+-(?:acheter|telecharger)-([a-z0-9-]+)/?$"
)
CATALOG_FORMAT = 7
MAX_REPEAT = 4
LEADING_LAUNCHER = ["jeu", "steam"]
KEY_WORD = "cle"
MAX_LAUNCHER_WORDS = 2
MIN_KEYED_TOKENS = 3
LAUNCHER_WORDS = frozenset({"connect", "games", "launcher", "social", "club", "com"})
PLATFORM_TOKENS = frozenset({"pc", "mac", "linux", "jeu"})
EUROPE_TOKENS = frozenset({"europe", "eu"})
GLOBAL_TOKENS = frozenset({"global", "ww"})


class Launcher(IntEnum):
    STEAM = 0
    UBISOFT = 10
    UPLAY = 10
    ROCKSTAR = 10
    EPIC = 15
    GOG = 20

    @classmethod
    def of(cls, token: str) -> "Launcher | None":
        return cls.__members__.get(token.upper())


class RegionRank(IntEnum):
    EUROPE_ONLY = 0
    EUROPE_SHARED = 1
    NO_REGION = 2

    @classmethod
    def of(cls, region: list[str]) -> "RegionRank | None":
        tokens = set(region)
        if not tokens:
            return cls.NO_REGION
        if tokens <= EUROPE_TOKENS:
            return cls.EUROPE_ONLY
        if tokens & (EUROPE_TOKENS | GLOBAL_TOKENS):
            return cls.EUROPE_SHARED
        return None


def rank_of(region: RegionRank, launcher: Launcher) -> int:
    """Lower is preferred. Launcher steps (>= 5) outweigh the region span (<= 2)."""
    return int(region) + int(launcher)


class SlugName:
    @staticmethod
    def strip_platforms(tokens: list[str]) -> list[str]:
        end = len(tokens)
        while end and tokens[end - 1] in PLATFORM_TOKENS:
            end -= 1
        return tokens[:end]

    @staticmethod
    def collapse_repeats(tokens: list[str]) -> list[str]:
        for size in range(1, MAX_REPEAT + 1):
            if len(tokens) >= 2 * size and tokens[-size:] == tokens[-2 * size : -size]:
                return tokens[:-size]
        return tokens

    @classmethod
    def key(cls, tokens: list[str]) -> str:
        return normalize("".join(cls.collapse_repeats(tokens)))


class LeadingSlug:
    """Slugs naming the launcher first: `jeu-steam-<name>`, `cle-epic-games-<name>`."""

    @classmethod
    def split(cls, tokens: list[str]) -> tuple[list[str], int] | None:
        return cls._steam(tokens) or cls._keyed(tokens)

    @staticmethod
    def _steam(tokens: list[str]) -> tuple[list[str], int] | None:
        head = len(LEADING_LAUNCHER)
        if len(tokens) > head and tokens[:head] == LEADING_LAUNCHER:
            return tokens[head:], rank_of(RegionRank.NO_REGION, Launcher.STEAM)
        return None

    @staticmethod
    def _keyed(tokens: list[str]) -> tuple[list[str], int] | None:
        if len(tokens) < MIN_KEYED_TOKENS or tokens[0] != KEY_WORD:
            return None
        launcher = Launcher.of(tokens[1])
        if launcher is None:
            return None
        name = tokens[2:]
        skip = 0
        while (
            skip < min(MAX_LAUNCHER_WORDS, len(name)) and name[skip] in LAUNCHER_WORDS
        ):
            skip += 1
        return (
            (name[skip:], rank_of(RegionRank.NO_REGION, launcher))
            if name[skip:]
            else None
        )


class SlugParser:
    def parse(self, url: str) -> CatalogEntry | None:
        match = PRODUCT_URL.match(url)
        if match is None:
            return None
        tokens = match.group(1).split("-")
        leading = LeadingSlug.split(tokens)
        if leading is not None:
            return self._entry(*leading, url)
        if tokens[0] == KEY_WORD:
            return None
        return self._launcher_entry(tokens, url)

    def _launcher_entry(self, tokens: list[str], url: str) -> CatalogEntry | None:
        split = self._last_launcher(tokens)
        rank = None if split is None else self._rank(tokens, split)
        if split is None or rank is None:
            return None
        name = SlugName.strip_platforms(tokens[:split])
        return self._entry(name, rank, url) if name else None

    @staticmethod
    def _last_launcher(tokens: list[str]) -> int | None:
        found = [i for i, token in enumerate(tokens) if Launcher.of(token) is not None]
        return found[-1] if found else None

    @staticmethod
    def _rank(tokens: list[str], split: int) -> int | None:
        region = [t for t in tokens[split + 1 :] if t not in LAUNCHER_WORDS]
        rank = RegionRank.of(region)
        launcher = Launcher.of(tokens[split])
        return None if rank is None or launcher is None else rank_of(rank, launcher)

    @staticmethod
    def _entry(name: list[str], rank: int, url: str) -> CatalogEntry:
        return CatalogEntry(SlugName.key(name), url, int(rank))
