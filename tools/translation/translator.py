from collections.abc import Sequence
from typing import Protocol

from tools.translation.protect import placeholders, protect, restore
from tools.translation.targets import Target


class Translator(Protocol):
    def translate(self, texts: Sequence[str], target: Target) -> list[str]: ...


class TranslationError(RuntimeError):
    pass


class ProtectingTranslator:
    """Decorator: shields placeholders and brands, then checks nothing was lost."""

    def __init__(self, inner: Translator) -> None:
        self._inner = inner

    def translate(self, texts: Sequence[str], target: Target) -> list[str]:
        marked = [protect(text) for text in texts]
        restored = [restore(done) for done in self._inner.translate(marked, target)]
        for source, result in zip(texts, restored, strict=True):
            self._check(source, result, target)
        return restored

    @staticmethod
    def _check(source: str, result: str, target: Target) -> None:
        if not result.strip() or placeholders(source) != placeholders(result):
            message = f"{target.steam}: bad translation of {source!r}: {result!r}"
            raise TranslationError(message)
