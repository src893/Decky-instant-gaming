import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOGGER_NAME = "decky_ig"
FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
MAX_BYTES = 512 * 1024
BACKUPS = 2


class PluginLog:
    """File log with rotation, so diagnostics can never fill the disk."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._handler: logging.Handler | None = None
        logging.getLogger(LOGGER_NAME).setLevel(logging.INFO)
        self._attach()

    def reset(self) -> None:
        self._detach()
        for stale in self._path.parent.glob(f"{self._path.name}*"):
            stale.unlink(missing_ok=True)
        self._attach()

    def _attach(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            self._path, maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter(FORMAT))
        logging.getLogger(LOGGER_NAME).addHandler(handler)
        self._handler = handler

    def _detach(self) -> None:
        if self._handler is None:
            return
        logging.getLogger(LOGGER_NAME).removeHandler(self._handler)
        self._handler.close()
