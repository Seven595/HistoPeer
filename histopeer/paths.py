"""Portable repository paths configured through environment variables."""

from __future__ import annotations

import os
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def environment_value(name: str, default: str | None = None) -> str | None:
    """Read a HistoPeer setting from the environment."""
    return os.environ.get(name, default)


def environment_path(name: str, default: Path) -> Path:
    """Return an absolute path from an environment variable or local default."""
    value = environment_value(name)
    return Path(value).expanduser().resolve() if value else default.resolve()


DATA_ROOT = environment_path("HISTOPEER_DATA_ROOT", REPOSITORY_ROOT / "data")
CACHE_ROOT = environment_path("HISTOPEER_CACHE_ROOT", DATA_ROOT / "cache")
RESULTS_ROOT = environment_path("HISTOPEER_RESULTS_ROOT", REPOSITORY_ROOT / "outputs")
ARCHIVE_ROOT = environment_path("HISTOPEER_ARCHIVE_ROOT", DATA_ROOT / "archive")
MODEL_ROOT = environment_path("HISTOPEER_MODEL_ROOT", DATA_ROOT / "models")
