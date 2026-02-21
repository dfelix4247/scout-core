"""Configuration helpers for scout-core."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_DB_PATH = Path(r"C:\Users\danie\dev\scout-data\scout.db")


def get_db_path() -> Path:
    """Return the active SQLite database path, ensuring parent directory exists."""
    db_path = Path(os.environ.get("SCOUT_DB_PATH", str(DEFAULT_DB_PATH))).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path
