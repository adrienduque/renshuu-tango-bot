"""Remembering which kanji are finished, to continue another day."""

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from .config import Config

# Settings that do not change which words are added.
_IGNORED = {"list_name", "dry_run", "headless", "delay_seconds"}


class Progress:
    def __init__(self, folder: Path, list_id, config: Config):
        criteria = {k: v for k, v in asdict(config).items() if k not in _IGNORED}
        criteria["list_id"] = list_id
        text = json.dumps(criteria, sort_keys=True)
        self._path = folder / f"{hashlib.sha256(text.encode()).hexdigest()[:16]}.json"
        self.done = set()
        try:
            self.done = set(json.loads(self._path.read_text(encoding="utf-8"))["done"])
        except (OSError, ValueError, KeyError, TypeError):
            pass  # nothing saved yet, or a damaged file: start from scratch

    def add(self, kanji: str) -> None:
        self.done.add(kanji)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        data = {"done": sorted(self.done)}
        temporary.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        temporary.replace(self._path)
