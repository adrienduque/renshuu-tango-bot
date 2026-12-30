"""The main loop: for each kanji, read its words and add the right ones."""

import logging
from dataclasses import dataclass, field

from .config import Config
from .logging_config import GREEN, NEW_BLOCK, ORANGE, RED, colors
from .site import SiteError
from .words import Word, select_words

logger = logging.getLogger(__name__)

# After this many kanji or words in a row, the site or the connection is down.
MAX_FAILURES_IN_A_ROW = 3


@dataclass
class Summary:
    finished: list = field(default_factory=list)
    words_read: int = 0
    words_matching: int = 0
    alternates_ignored: int = 0
    added: int = 0
    already_present: int = 0
    failed: list = field(default_factory=list)


# One aligned line per word. The word is last: its width varies the most.
WORD_LINE = "%-22s : (%5d sentences) %s"


def _log_word(action: str, word: Word) -> None:
    logger.info(WORD_LINE, action, word.sentences, word)


def _twice(site, action):
    """Run an action, and once more from a fresh page if the site had a problem."""
    try:
        return action()
    except SiteError as error:
        logger.warning("Problem with the site (%s): trying again", error, extra=colors(RED))
        site.go_home()
        return action()


def add_words(site, kanji_list, list_id, config: Config, controls, summary: Summary):
    """Process every kanji. `summary` is filled as we go, so that it stays
    correct when the loop is interrupted. `list_id` is None when a dry run has
    no list yet."""
    seen = set()  # words that use several kanji of the set
    failures_in_a_row = 0
    for number, kanji in enumerate(kanji_list, 1):
        controls.checkpoint()
        logger.info(
            "--- Moving to kanji %d/%d: %s ---", number, len(kanji_list), kanji,
            extra=NEW_BLOCK | colors(ORANGE, ORANGE),
        )
        try:
            words = _twice(
                site, lambda: site.read_words(kanji, config.word_filter, controls.checkpoint)
            )
        except SiteError as error:
            logger.error(
                "The words of %s could not be read (%s)", kanji, error, extra=colors(None, RED)
            )
            summary.failed.append(kanji)
            failures_in_a_row += 1
            if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
                raise
            continue
        failures_in_a_row = 0
        if words is None:
            logger.warning("renshuu shows no words for %s", kanji)
            summary.failed.append(kanji)
            summary.finished.append(kanji)  # trying again would not help
            continue
        chosen, ignored = select_words(words, config)
        summary.words_read += len(words)
        summary.words_matching += len(chosen)
        summary.alternates_ignored += len(ignored)
        logger.info(
            "%d words read for %s, %d match your criteria", len(words), kanji, len(chosen),
            extra=colors(ORANGE, None, GREEN),
        )
        for word in ignored:
            _log_word("Alternate form ignored", word)

        complete = True
        for word in chosen:
            if word.id in seen:
                _log_word("Already handled", word)
                continue
            controls.checkpoint()
            try:
                missing = list_id is None or _twice(
                    site, lambda: site.add_word(word.id, list_id, config.dry_run)
                )
            except SiteError as error:
                complete = False
                summary.failed.append(word.written)
                logger.error(
                    f"{WORD_LINE} (%s)", "Word not added", word.sentences, word, error,
                    extra=colors(RED, None, None, RED),
                )
                failures_in_a_row += 1
                if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
                    raise
                continue
            failures_in_a_row = 0
            seen.add(word.id)
            if not missing:
                summary.already_present += 1
                _log_word("Already in the list", word)
            else:
                summary.added += 1
                _log_word("Would be added" if config.dry_run else "Word added", word)

        if complete:
            summary.finished.append(kanji)
            logger.info("Kanji finished: %s", kanji)
