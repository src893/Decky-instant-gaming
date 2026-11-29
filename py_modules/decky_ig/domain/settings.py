from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import TypeVar


class Language(StrEnum):
    EN = "en"
    FR = "fr"


class TtlHours(IntEnum):
    HOUR = 1
    QUARTER_DAY = 6
    DAY = 24
    THREE_DAYS = 72
    WEEK = 168


Choice = TypeVar("Choice", Language, TtlHours)


def _coerce(name: str, kind: type[Choice], value: object) -> Choice:
    try:
        return kind(value)
    except ValueError:
        message = f"unsupported {name}: {value!r}"
        raise ValueError(message) from None


@dataclass(frozen=True, slots=True)
class Settings:
    enabled: bool = True
    ttl_hours: TtlHours = TtlHours.QUARTER_DAY
    language: Language = Language.EN

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool):
            message = f"unsupported enabled: {self.enabled!r}"
            raise ValueError(message)  # noqa: TRY004
        object.__setattr__(
            self, "ttl_hours", _coerce("ttl_hours", TtlHours, self.ttl_hours)
        )
        object.__setattr__(
            self, "language", _coerce("language", Language, self.language)
        )
