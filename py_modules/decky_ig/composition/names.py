from dataclasses import dataclass

from decky_ig.application.caching_names import CachingNameResolver
from decky_ig.application.name_warmer import NameWarmer
from decky_ig.application.resilient import ResilientBatchNames, ResilientNames
from decky_ig.composition.config import (
    BREAKER_COOLDOWN,
    BREAKER_THRESHOLD,
    STEAM_INTERVAL,
)
from decky_ig.domain.circuit_breaker import CircuitBreaker
from decky_ig.domain.clock import utc_now
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.name_store import SqliteNameStore
from decky_ig.infrastructure.steam.app_names import SteamAppNames
from decky_ig.infrastructure.steam.batch_names import SteamBatchNames


@dataclass(frozen=True, slots=True)
class NameServices:
    names: CachingNameResolver
    warmer: NameWarmer


def build_name_services(http: LazySession, database: Database) -> NameServices:
    """Single and batch lookups share one cadence and one circuit breaker."""
    limiter = RateLimiter(STEAM_INTERVAL)
    breaker = CircuitBreaker(utc_now, BREAKER_THRESHOLD, BREAKER_COOLDOWN)
    single = ResilientNames(SteamAppNames(http, limiter), breaker)
    batch = ResilientBatchNames(SteamBatchNames(http, limiter), breaker)
    names = CachingNameResolver(single, SqliteNameStore(database))
    return NameServices(names, NameWarmer(names, batch))
