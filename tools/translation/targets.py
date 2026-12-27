"""The languages to generate and how Google Cloud Translation names them."""

from dataclasses import dataclass
from enum import StrEnum


class Engine(StrEnum):
    """NMT is the standard model; es-419 only exists in the LLM model."""

    NMT = "nmt"
    LLM = "llm"


@dataclass(frozen=True, slots=True)
class Target:
    steam: str
    code: str
    engine: Engine = Engine.NMT


SOURCE_LANGUAGE = "en"
SOURCE_NAME = "english"

TARGETS = (
    Target("german", "de"),
    Target("french", "fr"),
    Target("italian", "it"),
    Target("koreana", "ko"),
    Target("spanish", "es"),
    Target("schinese", "zh-CN"),
    Target("tchinese", "zh-TW"),
    Target("russian", "ru"),
    Target("thai", "th"),
    Target("japanese", "ja"),
    Target("portuguese", "pt-PT"),
    Target("polish", "pl"),
    Target("danish", "da"),
    Target("dutch", "nl"),
    Target("finnish", "fi"),
    Target("norwegian", "no"),
    Target("swedish", "sv"),
    Target("hungarian", "hu"),
    Target("czech", "cs"),
    Target("romanian", "ro"),
    Target("turkish", "tr"),
    Target("brazilian", "pt-BR"),
    Target("bulgarian", "bg"),
    Target("greek", "el"),
    Target("arabic", "ar"),
    Target("ukrainian", "uk"),
    Target("latam", "es-419", Engine.LLM),
    Target("vietnamese", "vi"),
)


def select(names: list[str]) -> tuple[Target, ...]:
    """The targets called `names`, or all of them when no name is given."""
    if not names:
        return TARGETS
    unknown = set(names) - {target.steam for target in TARGETS}
    if unknown:
        message = f"unknown language(s): {', '.join(sorted(unknown))}"
        raise ValueError(message)
    return tuple(target for target in TARGETS if target.steam in names)
