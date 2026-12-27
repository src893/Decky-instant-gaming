"""Bring a directory of generated locales up to date with the English file."""

import json
import logging
from pathlib import Path

from tools.translation import store
from tools.translation.targets import SOURCE_NAME, Target
from tools.translation.translator import Translator

LOG = logging.getLogger(__name__)


class LocalePlan:
    """What each language still lacks compared with the English file."""

    def __init__(self, source: Path, out: Path) -> None:
        self.source_path = source
        self.out = out
        self.source = store.read(source)
        self._snapshot = store.read(out / f"{SOURCE_NAME}.json")

    def pending(self, target: Target) -> list[str]:
        current = store.read(self.out / f"{target.steam}.json")
        return store.stale(self.source, self._snapshot, current)


class LocaleSync:
    """Only the texts that are new or changed since the last run are sent."""

    def __init__(self, translator: Translator, plan: LocalePlan) -> None:
        self._translator = translator
        self._plan = plan

    def run(self, targets: tuple[Target, ...]) -> int:
        self._plan.out.mkdir(parents=True, exist_ok=True)
        done = sum(self._update(target) for target in targets)
        self._remember()
        return done

    def _update(self, target: Target) -> int:
        names, source = self._plan.pending(target), self._plan.source
        if not names:
            return 0
        path = self._plan.out / f"{target.steam}.json"
        translated = self._translator.translate([source[n] for n in names], target)
        merged = {**store.read(path), **dict(zip(names, translated, strict=True))}
        store.write(path, store.nest(merged, list(source)))
        LOG.info("%s: %d text(s) translated", target.steam, len(names))
        return len(names)

    def _remember(self) -> None:
        document = json.loads(self._plan.source_path.read_text(encoding="utf-8"))
        store.write(self._plan.out / f"{SOURCE_NAME}.json", document)
