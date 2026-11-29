from decky_ig.domain.models import GameRef


def to_games(rows: object) -> list[GameRef]:
    if not isinstance(rows, list):
        return []
    return [
        GameRef(int(row["appId"]), str(row["title"]))
        for row in rows
        if row.get("title")
    ]
