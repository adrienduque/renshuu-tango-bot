"""The logs: shown in the console, and saved with more details in files.

Every module writes with its own `logging.getLogger(__name__)`.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler

from . import paths

LOG_FILE = paths.LOG_DIR / "renshuu-tango-bot.log"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
OLD_FILES_KEPT = 5

# The widths keep the columns aligned: adapt them if a module has a longer name.
FILE_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)-26s | "
    "%(filename)11s:%(lineno)-4d | %(message)s"
)
# The console has two formats: with the time while the tool looks for words, and
# without it before (preparation) and after (summary).
SIMPLE_CONSOLE_FORMAT = "%(message)s"
TIMED_CONSOLE_FORMAT = "[%(asctime)s] %(message)s"

# Usage: logger.info("...", extra=NEW_BLOCK). Only the console shows the space.
NEW_BLOCK = {"new_block": True}


class ConsoleFormatter(logging.Formatter):
    """Adds an empty line before the messages that start a new block."""

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        return f"\n{text}" if getattr(record, "new_block", False) else text


def _file_handler() -> logging.Handler:
    paths.LOG_DIR.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        LOG_FILE, maxBytes=MAX_FILE_SIZE, backupCount=OLD_FILES_KEPT, encoding="utf-8"
    )
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(logging.Formatter(FILE_FORMAT, "%Y-%m-%d %H:%M:%S"))
    return handler


def _console_handler() -> logging.Handler:
    # The questions are on the standard output: the logs too, to stay in order.
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    handler.setFormatter(ConsoleFormatter(SIMPLE_CONSOLE_FORMAT))
    return handler


def show_time_in_console(show: bool) -> None:
    """Switch the format of the console. The file always has the time."""
    console_format = TIMED_CONSOLE_FORMAT if show else SIMPLE_CONSOLE_FORMAT
    for handler in logging.getLogger().handlers:
        if isinstance(handler.formatter, ConsoleFormatter):
            handler.setFormatter(ConsoleFormatter(console_format, "%H:%M:%S"))


def setup_logging() -> None:
    """Configure the logs of the whole program. Called once, at the start."""
    root = logging.getLogger()
    for handler in root.handlers[:]:  # no double lines if it is called again
        root.removeHandler(handler)
        handler.close()
    root.setLevel(logging.WARNING)  # for the libraries
    logging.getLogger(__package__).setLevel(logging.DEBUG)

    root.addHandler(_console_handler())
    try:
        root.addHandler(_file_handler())
    except OSError as error:
        logging.getLogger(__name__).warning("The logs cannot be saved in a file: %s", error)
