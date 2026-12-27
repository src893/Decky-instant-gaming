"""Keep placeholders and brand names out of the translator's reach."""

import html
import re

PLACEHOLDER = re.compile(r"\{\w+\}")
SPAN = re.compile(r"</?span[^>]*>")
GLOSSARY = ("Instant Gaming", "Steam", "QAM")


def _keep(text: str) -> str:
    return f'<span translate="no">{text}</span>'


def protect(text: str, terms: tuple[str, ...] = GLOSSARY) -> str:
    """HTML in which placeholders and glossary terms are marked as not translatable."""
    pattern = "|".join([PLACEHOLDER.pattern, *map(re.escape, terms)])
    parts = re.split(f"({pattern})", text)
    return "".join(
        _keep(part) if re.fullmatch(pattern, part) else html.escape(part, quote=False)
        for part in parts
    )


def restore(translated: str) -> str:
    return html.unescape(SPAN.sub("", translated))


def placeholders(text: str) -> list[str]:
    return sorted(PLACEHOLDER.findall(text))
