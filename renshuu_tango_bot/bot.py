"""The main loop: for each kanji, read its words and add the right ones."""

from dataclasses import dataclass, field

from .config import Config
from .log import log
from .site import SiteError
from .words import select_words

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


def _twice(site, action):
    """Run an action, and once more from a fresh page if the site had a problem."""
    try:
        return action()
    except SiteError as error:
        log(f"Problem with the site ({error}): trying again")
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
        print()
        log(f"Moving to kanji {number}/{len(kanji_list)}: {kanji}")
        try:
            words = _twice(
                site, lambda: site.read_words(kanji, config.word_filter, controls.checkpoint)
            )
        except SiteError as error:
            log(f"The words of {kanji} could not be read ({error})")
            summary.failed.append(kanji)
            failures_in_a_row += 1
            if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
                raise
            continue
        failures_in_a_row = 0
        if words is None:
            log(f"renshuu shows no words for {kanji}")
            summary.failed.append(kanji)
            summary.finished.append(kanji)  # trying again would not help
            continue
        chosen, ignored = select_words(words, config)
        summary.words_read += len(words)
        summary.words_matching += len(chosen)
        summary.alternates_ignored += len(ignored)
        log(f"{len(words)} words read for {kanji}, {len(chosen)} match your criteria")
        for word in ignored:
            log(f"Ignored, alternate kanji form: {word}")

        complete = True
        for word in chosen:
            if word.id in seen:
                log(f"Already handled with another kanji: {word}")
                continue
            controls.checkpoint()
            try:
                missing = list_id is None or _twice(
                    site, lambda: site.add_word(word.id, list_id, config.dry_run)
                )
            except SiteError as error:
                complete = False
                summary.failed.append(word.written)
                log(f"Word not added: {word} ({error})")
                failures_in_a_row += 1
                if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
                    raise
                continue
            failures_in_a_row = 0
            seen.add(word.id)
            if not missing:
                summary.already_present += 1
                log(f"Already in the list: {word}")
            else:
                summary.added += 1
                log(f"{'Would be added' if config.dry_run else 'Word added'}: {word}")

        if complete:
            summary.finished.append(kanji)
            log(f"Kanji finished: {kanji}")
