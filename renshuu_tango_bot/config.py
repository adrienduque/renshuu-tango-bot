"""Loading and validating the YAML configuration files."""

from dataclasses import dataclass, field, fields
from pathlib import Path

import yaml

from .textfile import read_text

# The "Filter words" menu of the kanji pages, with the texts of the site.
WORD_FILTERS = {
    "all": "(show all words)",
    "n5": "N5",
    "n4": "N4 and above",
    "n3": "N3 and above",
    "n2": "N2 and above",
    "n1": "All JLPT levels",
    "common": "Most common words",
    "known": "Known?",
    "unknown": "Words I don't know",
}


@dataclass
class Config:
    """Every setting, with the default used when a file does not provide it."""

    list_name: str = "renshuu tango bot"
    list_set: str = ""
    min_sentences: int = 2
    word_filter: str = "all"
    allow_alternate_kanji: bool = False
    include_word_types: list = field(default_factory=list)
    exclude_word_types: list = field(default_factory=list)
    max_word_length: int = 0
    max_words_per_kanji: int = 0
    dry_run: bool = False
    headless: bool = False
    delay_seconds: float = 1.0


class ConfigError(Exception):
    """The file cannot be used at all."""


def _text(value):
    # A list called 2024 or 4-50 may be parsed by YAML as something else.
    if isinstance(value, (bool, list, dict)) or value is None or not str(value).strip():
        raise ValueError("expected some text")
    return str(value).strip()


def _optional_text(value):
    return "" if value is None or value == "" else _text(value)


def _flag(value):
    if not isinstance(value, bool):
        raise ValueError("expected true or false")
    return value


def _count(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("expected a whole number, 0 or more")
    return value


def _delay(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.5 <= value <= 60:
        raise ValueError("expected a number between 0.5 and 60")
    return float(value)


def _texts(value):
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    return [_text(item) for item in items]


def _filter(value):
    name = str(value).strip().lower()
    if name not in WORD_FILTERS:
        raise ValueError("expected one of " + ", ".join(WORD_FILTERS))
    return name


_CHECKS = {
    "list_name": _text,
    "list_set": _optional_text,
    "min_sentences": _count,
    "word_filter": _filter,
    "allow_alternate_kanji": _flag,
    "include_word_types": _texts,
    "exclude_word_types": _texts,
    "max_word_length": _count,
    "max_words_per_kanji": _count,
    "dry_run": _flag,
    "headless": _flag,
    "delay_seconds": _delay,
}


def load_config(path: Path):
    """Return `(config, warnings)`. Bad settings are replaced by defaults."""
    try:
        data = yaml.safe_load(read_text(path))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ConfigError(f"This file is not readable YAML: {error}") from error
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ConfigError("This file does not contain 'setting: value' lines.")

    config, warnings = Config(), []
    for name, value in data.items():
        if name not in _CHECKS:
            # The value is not shown: it could be a password or an API key.
            warnings.append(f"'{name}' is not a known setting: ignored.")
            continue
        try:
            setattr(config, name, _CHECKS[name](value))
        except ValueError as error:
            default = getattr(Config(), name)
            warnings.append(f"'{name}' is invalid ({error}): using {default!r}.")
    for item in fields(Config):
        if item.name not in data:
            warnings.append(f"'{item.name}' is missing: using {getattr(config, item.name)!r}.")
    return config, warnings


def list_label(config) -> str:
    """How the target list of the configuration is shown to the user."""
    label = f"'{config.list_name}'"
    return f"{label} in the set '{config.list_set}'" if config.list_set else label