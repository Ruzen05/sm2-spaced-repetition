"""Configuration loader for sm2-spaced-repetition."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """SQLite database storage settings."""

    db_path: Path


def load_settings(db_path: str | Path | None = None) -> Settings:
    """Load SM-2 flashcard database path from environment."""
    load_dotenv()
    return Settings(db_path=Path(db_path or os.getenv("SM2_DB_PATH", "data/flashcards.db")))
