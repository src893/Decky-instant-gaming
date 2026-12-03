import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any, TypeVar

LOG = logging.getLogger(__name__)
E = TypeVar("E")


class EventBus:
    """Observer: publishers announce, subscribers react, neither knows the other.

    A failing subscriber is logged and never stops the others.
    """

    def __init__(self) -> None:
        self._handlers: defaultdict[type, list[Callable[[Any], None]]] = defaultdict(
            list
        )

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: object) -> None:
        for handler in list(self._handlers[type(event)]):
            try:
                handler(event)
            except Exception:
                LOG.exception("subscriber failed for %s", type(event).__name__)
