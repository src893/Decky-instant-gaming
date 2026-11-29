import base64
import logging
from pathlib import Path

LOG = logging.getLogger(__name__)


def load_logo_data_uri(path: Path) -> str:
    try:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    except OSError:
        LOG.warning("logo asset missing: %s", path)
        return ""
    return f"data:image/png;base64,{encoded}"
