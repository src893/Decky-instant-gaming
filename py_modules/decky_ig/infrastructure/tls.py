import importlib
import ssl
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType


def _optional(name: str) -> ModuleType | None:
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


certifi = _optional("certifi")

SYSTEM_BUNDLES = (
    Path("/etc/ssl/certs/ca-certificates.crt"),
    Path("/etc/ca-certificates/extracted/tls-ca-bundle.pem"),
    Path("/etc/pki/tls/certs/ca-bundle.crt"),
)


def default_bundles() -> list[Path]:
    bundled = [Path(certifi.where())] if certifi is not None else []
    return [*bundled, *SYSTEM_BUNDLES]


def _load(path: Path) -> ssl.SSLContext | None:
    try:
        return ssl.create_default_context(cafile=str(path))
    except (OSError, ssl.SSLError):
        return None


def build_context(bundles: Iterable[Path] | None = None) -> ssl.SSLContext:
    for path in default_bundles() if bundles is None else bundles:
        context = _load(path) if path.is_file() else None
        if context is not None:
            return context
    return ssl.create_default_context()
