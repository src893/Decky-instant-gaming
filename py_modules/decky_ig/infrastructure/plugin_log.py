import logging
from pathlib import Path

LOGGER_NAME = "decky_ig"
FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


class PluginLog:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._handler: logging.FileHandler | None = None
        logging.getLogger(LOGGER_NAME).setLevel(logging.INFO)
        self._attach()

    def reset(self) -> None:
        self._detach()
        self._path.write_text("", encoding="utf-8")
        self._attach()

    def _attach(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(self._path, encoding="utf-8")
        handler.setFormatter(logging.Formatter(FORMAT))
        logging.getLogger(LOGGER_NAME).addHandler(handler)
        self._handler = handler

    def _detach(self) -> None:
        if self._handler is None:
            return
        logging.getLogger(LOGGER_NAME).removeHandler(self._handler)
        self._handler.close()
