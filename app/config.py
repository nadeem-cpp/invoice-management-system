# Path: config.py
"""
Purpose:
    Centralizes project configuration and environment variables.

What it does:
    - Loads environment variables from a .env file via pydantic-settings.
    - Stores the SQLite database URL, auth settings, the frontend build path and the backup folder.
    - Works the same from source and from the packaged Windows app (PyInstaller):
        source:   data (database, secret key) lives in the project folder
        packaged: read-only files come from the bundle, data lives in
                  %LOCALAPPDATA%\\Invoice Manager and backups in Documents\\Invoice Backups
"""
import os
import secrets
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# True inside the packaged app built by PyInstaller.
FROZEN = bool(getattr(sys, "frozen", False))
# Read-only files (frontend build, fonts, migrations): the bundle folder when packaged.
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))


def _documents_dir() -> Path:
    """The user's Documents folder, also when Windows moved it (e.g. to OneDrive)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0:  # CSIDL_PERSONAL
            return Path(buf.value)
    return Path.home() / "Documents"


def _default_data_dir() -> Path:
    if FROZEN:
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Invoice Manager"
    return PROJECT_ROOT


DATA_DIR = Path(os.environ.get("INVOICE_DATA_DIR", _default_data_dir()))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # The packaged app has no .env; it would otherwise pick up one from whatever folder it starts in.
        env_file=None if FROZEN else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    ENVIRONMENT: str = "production"
    APP_NAME: str = "Invoice Management System"

    DATABASE_URL: str = f"sqlite+aiosqlite:///{(DATA_DIR / 'invoices.db').as_posix()}"

    # Empty: a random key is created once and kept in <DATA_DIR>/secret.key.
    AUTH_SECRET_KEY: str = ""
    AUTH_ALGORITHM: str = "HS256"
    # The desktop app stays logged in for 30 days; the web app for a day.
    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * (30 if FROZEN else 1)

    FRONTEND_DIST: str = str(BUNDLE_ROOT / "frontend" / "dist")

    # Excel backups (app/crons/excel_backup.py)
    BACKUP_DIR: str = str(_documents_dir() / "Invoice Backups" if FROZEN else PROJECT_ROOT / "backups")
    # Back up on startup and every hour while the server runs (on in the desktop app).
    AUTO_BACKUP: bool = FROZEN


def _load_or_create_secret(path: Path) -> str:
    try:
        key = path.read_text(encoding="utf-8").strip()
        if key:
            return key
    except FileNotFoundError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32)
    path.write_text(key, encoding="utf-8")
    return key


settings = Settings()

ENVIRONMENT = settings.ENVIRONMENT
APP_NAME = settings.APP_NAME
DATABASE_URL = settings.DATABASE_URL

AUTH_SECRET_KEY = settings.AUTH_SECRET_KEY or _load_or_create_secret(DATA_DIR / "secret.key")
AUTH_ALGORITHM = settings.AUTH_ALGORITHM
AUTH_ACCESS_TOKEN_EXPIRE_MINUTES = settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES

FRONTEND_DIST = Path(settings.FRONTEND_DIST)
BACKUP_DIR = Path(settings.BACKUP_DIR)
AUTO_BACKUP = settings.AUTO_BACKUP
