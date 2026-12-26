# Path: config.py
"""
Purpose:
    Centralizes project configuration and environment variables.

What it does:
    - Loads environment variables from a .env file via pydantic-settings.
    - Stores the SQLite database URL, auth settings, the frontend build path and the backup folder.
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    ENVIRONMENT: str = "production"
    APP_NAME: str = "Invoice Management System"

    DATABASE_URL: str = f"sqlite+aiosqlite:///{(PROJECT_ROOT / 'invoices.db').as_posix()}"

    AUTH_SECRET_KEY: str
    AUTH_ALGORITHM: str = "HS256"
    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    FRONTEND_DIST: str = str(PROJECT_ROOT / "frontend" / "dist")

    # Excel backups (app/crons/excel_backup.py)
    BACKUP_DIR: str = str(PROJECT_ROOT / "backups")


settings = Settings()

ENVIRONMENT = settings.ENVIRONMENT
APP_NAME = settings.APP_NAME
DATABASE_URL = settings.DATABASE_URL

AUTH_SECRET_KEY = settings.AUTH_SECRET_KEY
AUTH_ALGORITHM = settings.AUTH_ALGORITHM
AUTH_ACCESS_TOKEN_EXPIRE_MINUTES = settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES

FRONTEND_DIST = Path(settings.FRONTEND_DIST)
BACKUP_DIR = Path(settings.BACKUP_DIR)
