from typing import Any

from decky_ig.domain.models import GameRef


def _game(row: Any) -> GameRef | None:  # noqa: ANN401
    if not isinstance(row, dict) or not row.get("title"):
        return None
    try:
        return GameRef(int(row["appId"]), str(row["title"]))
    except (KeyError, TypeError, ValueError):
        return None


def to_games(rows: object) -> list[GameRef]:
    """Valid, de-duplicated games of a page report; malformed rows are skipped."""
    if not isinstance(rows, list):
        return []
    games = {game.app_id: game for game in map(_game, rows) if game is not None}
    return list(games.values())
