"""Locations of the files of the user: data to edit, and logs."""

import sys
from pathlib import Path


def base_dir() -> Path:
    """Folder that holds `data`: the one of the .exe, or the repository root."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


CONFIG_DIR = base_dir() / "data" / "configs"
KANJI_DIR = base_dir() / "data" / "kanji_sets"
LOG_DIR = base_dir() / "logs"


def missing_folders() -> list:
    return [folder for folder in (CONFIG_DIR, KANJI_DIR) if not folder.is_dir()]
