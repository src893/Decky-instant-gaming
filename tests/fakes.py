from datetime import UTC, datetime, timedelta

from decky_ig.application.price_board import PriceBoard
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.clock import utc_now
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.market import Country, Currency, Market, SiteLanguage
from decky_ig.domain.models import GameRef, Offers, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.domain.settings import Settings


def make_board(settings: SettingsService) -> PriceBoard:
    return PriceBoard(utc_now, settings.ttl)


class FakeProvider:
    def __init__(self, *, fail: bool = False, miss: bool = False) -> None:
        self.calls: list[int] = []
        self.fail = fail
        self.miss = miss

    async def find(self, game: GameRef) -> PriceQuote | None:
        self.calls.append(game.app_id)
        if self.fail:
            raise ProviderUnavailableError
        if self.miss:
            return None
        return PriceQuote("https://example.test", Money(game.app_id * 100, "EUR"))


class FakeGateway:
    def __init__(self, games: list[GameRef]) -> None:
        self.games = games
        self.rendered: list[set[int]] = []
        self.refresh_requests: list[int] = []

    async def read_games(self) -> list[GameRef]:
        return self.games

    async def take_refresh_requests(self) -> list[int]:
        taken, self.refresh_requests = self.refresh_requests, []
        return taken

    async def read_all_games(self) -> list[GameRef]:
        return self.games

    async def render(self, quotes: Offers) -> None:
        self.rendered.append(set(quotes))

    async def dump_price_block(self) -> str:
        return ""


class FakeFetcher:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages = pages
        self.calls: list[str] = []

    async def get_bytes(self, url: str) -> bytes | None:
        self.calls.append(url)
        page = self.pages.get(url)
        return None if page is None else page.encode()


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


class FixedMarket:
    """A market reader that always answers the same market."""

    def __init__(
        self,
        currency: Currency = Currency.EUR,
        language: SiteLanguage = SiteLanguage.FR,
    ) -> None:
        self.currency = currency
        self.language = language

    async def current(self) -> Market:
        return Market(self.language, Country.FRANCE, self.currency)


class FakeSession:
    """An account session that signs in after `signs_in_after` refreshes."""

    def __init__(self, signs_in_after: int = 1, open_polls: int = 10**6) -> None:
        self.signs_in_after = signs_in_after
        self.open_polls = open_polls
        self.refreshes = 0
        self.polls = 0

    async def code(self) -> Currency | None:
        return Currency.GBP if self.refreshes >= self.signs_in_after else None

    async def refresh(self) -> Currency | None:
        self.refreshes += 1
        return await self.code()

    async def is_open(self) -> bool:
        self.polls += 1
        return self.polls <= self.open_polls


class MemoryStore:
    """A settings store that keeps nothing: the service holds the state."""

    def load(self) -> Settings:
        return Settings()

    def save(self, _settings: Settings) -> None:
        return None
