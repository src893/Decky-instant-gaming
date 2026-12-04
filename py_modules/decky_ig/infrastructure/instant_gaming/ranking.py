"""How a Instant Gaming slug's launcher and region translate into a preference."""

from enum import IntEnum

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
