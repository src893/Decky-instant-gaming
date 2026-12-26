from dataclasses import dataclass
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = PACKAGE_DIR / "assets"
LOCALES_DIR = ASSETS_DIR / "locales"


@dataclass(frozen=True, slots=True)
class AppPaths:
    data_dir: Path
    log_dir: Path
    settings_dir: Path

    @property
    def database(self) -> Path:
        return self.data_dir / "instant_gaming.sqlite3"

    @property
    def settings_file(self) -> Path:
        return self.settings_dir / "settings.json"

    @property
    def legacy_settings_file(self) -> Path:
        """Where releases up to 1.1.x kept the settings."""
        return self.data_dir / "settings.json"

    @property
    def log_file(self) -> Path:
        return self.log_dir / "decky-instant-gaming.log"

    @property
    def scripts_dir(self) -> Path:
        return ASSETS_DIR / "js"

    @property
    def locales_dir(self) -> Path:
        return LOCALES_DIR

    @property
    def logo_file(self) -> Path:
        return ASSETS_DIR / "ig-logo.png"
