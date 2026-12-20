from dataclasses import dataclass
from enum import IntEnum


class TtlHours(IntEnum):
    HOUR = 1
    QUARTER_DAY = 6
    DAY = 24
    THREE_DAYS = 72
    WEEK = 168


def _coerce_ttl(value: object) -> TtlHours:
    for member in TtlHours:
        if member == value and not isinstance(value, bool):
            return member
    message = f"unsupported ttl_hours: {value!r}"
    raise ValueError(message)


def _require_bool(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        message = f"unsupported {name}: {value!r}"
        raise ValueError(message)  # noqa: TRY004
    return value


def _require_text(name: str, value: object) -> str:
    if not isinstance(value, str):
        message = f"unsupported {name}: {value!r}"
        raise ValueError(message)  # noqa: TRY004
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    enabled: bool = True
    ttl_hours: TtlHours = TtlHours.QUARTER_DAY
    notice_version: str = ""

    def __post_init__(self) -> None:
        _require_bool("enabled", self.enabled)
        _require_text("notice_version", self.notice_version)
        object.__setattr__(self, "ttl_hours", _coerce_ttl(self.ttl_hours))
