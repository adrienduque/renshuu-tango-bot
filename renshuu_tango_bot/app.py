"""The console interface: questions, checks, then the main loop."""

import datetime
import logging
import os
import platform
import sys
import time
from dataclasses import asdict

from . import APP_NAME, __version__, paths
from .bot import Summary, add_words
from .config import ConfigError, load_config, list_label
from .controls import Controls, PauseRequested
from .dialogs import choose_file
from .kanji_set import format_kanji, load_kanji_set, save_kanji_left
from .logging_config import (
    GRAY,
    GREEN,
    NEW_BLOCK,
    ORANGE,
    RED,
    colors,
    setup_logging,
    show_time_in_console,
)
from .site import BrowserLost, LoggedOut, Site, SiteError, same_name

logger = logging.getLogger(__name__)


class Cancelled(Exception):
    """The user chose to leave before the tool started adding words."""


def ask(question: str) -> str:
    """Ask in the console. The question and the answer are also in the log file."""
    logger.info(question)
    answer = input("> ").strip()
    logger.debug("Answer: %r", answer)
    return answer


def ask_yes_no(question: str, default: bool = True) -> bool:
    while True:
        answer = ask(f"{question} [{'Y/n' if default else 'y/N'}]").lower()
        if not answer:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False


def title(text: str) -> None:
    logger.info("===== %s =====", text, extra=NEW_BLOCK)


def pick(message: str, folder, description: str, extensions: tuple):
    """Open the file window until a file of the right type is chosen."""
    while True:
        logger.info("%s (a window opens)...", message)
        path = choose_file(message, folder, description, extensions)
        if path is None:
            if not ask_yes_no("No file chosen. Try again?"):
                raise Cancelled
        elif path.suffix.lower() not in extensions:
            logger.warning("Only %s files are accepted.", " / ".join(extensions))
        else:
            logger.info("File chosen: %s", path)
            return path


def choose_config():
    title("1. Configuration")
    while True:
        path = pick("Choose a configuration file", paths.CONFIG_DIR, "YAML files", (".yaml", ".yml"))
        try:
            config, warnings = load_config(path)
        except ConfigError as error:
            logger.error(error)
            continue
        for name, value in asdict(config).items():
            logger.info("  %-22s: %s", name, value)
        for warning in warnings:
            logger.warning(warning)
        return config


def choose_kanji():
    title("2. Kanji")
    while True:
        path = pick("Choose a kanji set", paths.KANJI_DIR, "Text files", (".txt",))
        try:
            kanji, discarded = load_kanji_set(path)
        except (OSError, UnicodeDecodeError) as error:
            logger.error("This file cannot be read: %s", error)
            continue
        if discarded:
            logger.warning("Ignored, not kanji: %s", " ".join(discarded))
        if not kanji:
            logger.warning(
                "%s contains no kanji. Add some, or choose another file.", path.name
            )
            continue
        logger.info("%s: %d kanji", path.name, len(kanji), extra=NEW_BLOCK)
        for row in format_kanji(kanji).splitlines():
            logger.info("  %s", row)
        return path, kanji


def log_in(site) -> None:
    title("4. renshuu account")
    logger.info("A browser opens on renshuu. Please log in there, on the page of renshuu.")
    logger.info("This tool never asks for your password, and does not read or save it.")
    browser = site.open()
    logger.info("Waiting for your login in %s...", browser)
    site.wait_for_login()
    site.go_home()
    logger.info(
        "You are logged in: the tool takes over. Please leave the browser window alone."
    )


def choose_list(lists, config):
    """The list of the configuration, or None. Asks when several match."""
    found = [
        item
        for item in lists
        if same_name(item.name, config.list_name)
        and (not config.list_set or same_name(item.group, config.list_set))
    ]
    if len(found) < 2:
        return found[0] if found else None
    logger.info("Several lists are called %s:", list_label(config))
    for number, item in enumerate(found, 1):
        logger.info("  %d. %s > %s (%d words)", number, item.group, item.name, item.words)
    while True:
        answer = ask("Number of the list to use:")
        if answer.isdecimal() and 1 <= int(answer) <= len(found):
            return found[int(answer) - 1]


def find_or_create_list(site, config):
    """The target list, or None for a dry run without a list."""
    title("5. Word list")
    target = choose_list(site.word_lists(), config)
    if target is None:
        logger.info("You have no word list called %s.", list_label(config))
        if config.dry_run:
            logger.info("Dry run: it is not created.")
            return None
        site.create_list(config.list_name, config.list_set, f"List generated by {APP_NAME}")
        target = choose_list(site.word_lists(), config)
        if target is None:
            raise SiteError("the list was not created. Please create it on renshuu, then try again")
    logger.info("Using the list '%s' in %s (%d words).", target.name, target.group, target.words)
    return target


def work(site, config, kanji_file, kanji) -> None:
    """Everything that happens on renshuu."""
    log_in(site)
    target = find_or_create_list(site, config)
    list_id = target.id if target else None
    if config.headless:
        if site.hide():
            logger.info("The browser is now hidden.")
        else:
            logger.warning(
                "The browser could not be hidden: continuing with the visible one."
            )

    title("6. Adding words")
    logger.info(
        "Type %s to pause: the tool saves the remaining kanji, then stops.", "p + Enter",
        extra=colors(ORANGE),
    )
    show_time_in_console(True)
    controls, summary = Controls(), Summary()
    start = time.monotonic()
    stopped_by_problem = False
    try:
        add_words(site, kanji, list_id, config, controls, summary)
        result = "All done!"
    except PauseRequested:
        result = "Paused, as you asked."
    except (SiteError, BrowserLost, LoggedOut) as error:
        result = f"Stopped because of a problem: {error}."
        logger.debug("Details of the problem", exc_info=True)
        stopped_by_problem = True
    duration = datetime.timedelta(seconds=round(time.monotonic() - start))
    left = [char for char in kanji if char not in summary.finished]
    left_file = save_kanji_left(kanji_file, left) if left else None

    if not stopped_by_problem:
        try:
            site.restore_filter(config.word_filter)
        except (SiteError, BrowserLost) as error:
            logger.warning("Your word filter on renshuu could not be put back (%s)", error)
    size = None
    if summary.added and not config.dry_run:
        try:
            size = next(item.words for item in site.word_lists() if item.id == list_id)
        except (SiteError, BrowserLost, StopIteration):
            pass  # only a bonus check
    site.close()

    show_time_in_console(False)
    title("Summary")
    if stopped_by_problem:
        logger.error("%s", result, extra=colors(RED))
    else:
        logger.info(result)
    rows = [
        ("Kanji set", kanji_file.name, None),
        ("Duration", duration, None),
        ("Kanji finished", f"{len(summary.finished)}/{len(kanji)}", None),
        ("Words read", summary.words_read, None),
        ("Words matching your criteria", summary.words_matching, ORANGE),
    ]
    rows += [
        ("Words that would be added" if config.dry_run else "Words added", summary.added, GREEN),
        ("Words already in the list", summary.already_present, GRAY),
    ]
    if not config.allow_alternate_kanji:
        rows.append(("Alternate kanji forms ignored", summary.alternates_ignored, GRAY))
    if summary.failed:
        rows.append(("Not done", ", ".join(summary.failed), RED))
    if size is not None:
        rows.append(("List", list_label(config), None))
        rows.append(("Size of the list", f"{target.words} -> {size} words", None))
    for name, value, color in rows:
        logger.info("  %-29s: %s", name, value, extra=colors(None, color))
    if left_file:
        action = "File updated" if left_file == kanji_file else "New file created"
        logger.info(
            "%s", f"{action} with the {len(left)} remaining kanji: {left_file}",
            extra=NEW_BLOCK | colors(GREEN),
        )
        logger.info("To continue, start the tool again and choose this file as the kanji set.")
    controls.wait_for_enter("You can now close this window safely (or press Enter).")


def run() -> None:
    logger.info("%s %s", APP_NAME, __version__)
    logger.debug("Python %s on %s", platform.python_version(), platform.platform())
    missing = paths.missing_folders()
    if missing:
        raise FileNotFoundError(
            f"the folder {missing[0]} is missing. If you downloaded the .zip file, "
            "extract all of it, and keep the data folder next to the program."
        )
    config = choose_config()
    kanji_file, kanji = choose_kanji()

    title("3. Confirmation")
    logger.info("%d kanji, words added to the list %s.", len(kanji), list_label(config))
    if config.dry_run:
        logger.info("Dry run: nothing will be changed in your lists.")
    if not ask_yes_no("Start with these options?"):
        raise Cancelled

    site = Site(config.delay_seconds)
    try:
        work(site, config, kanji_file, kanji)
    finally:
        site.close()


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    setup_logging()
    code = 0
    try:
        run()
    except (Cancelled, KeyboardInterrupt, EOFError):
        logger.info("Goodbye!", extra=NEW_BLOCK)
    except Exception as error:  # keep the window open so the message can be read
        code = 1
        logger.error(
            "Something went wrong: %s", error or type(error).__name__,
            extra=NEW_BLOCK | colors(RED),
        )
        logger.debug("Details of the problem", exc_info=True)
        try:
            ask("Press Enter to close.")
        except (EOFError, KeyboardInterrupt):
            pass
    logging.shutdown()
    sys.stdout.flush()
    # The keyboard thread may still be waiting for a line: do not wait for it.
    os._exit(code)
