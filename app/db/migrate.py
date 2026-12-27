# Path: db/migrate.py
"""
Purpose:
    Brings the database schema up to date with Alembic, from code.

What it does:
    - Runs `alembic upgrade head` using the migrations in BUNDLE_ROOT/alembic, so it also
      works inside the packaged desktop app (which has no alembic.ini on disk).
    - A fresh install starts with an empty database: this creates every table.

Call it before the server starts, outside any running event loop (alembic/env.py uses asyncio.run).
"""
from alembic import command
from alembic.config import Config

from app.config import BUNDLE_ROOT


def upgrade_to_head() -> None:
    config = Config()
    config.set_main_option("script_location", str(BUNDLE_ROOT / "alembic"))
    command.upgrade(config, "head")
