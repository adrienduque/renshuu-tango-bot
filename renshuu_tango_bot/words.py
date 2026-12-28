"""The words read on renshuu, and the choice of the ones to keep."""

from dataclasses import dataclass

from .config import Config


@dataclass(frozen=True)
class Word:
    id: str
    written: str
    reading: str  # empty when `written` is in kana
    sentences: int
    word_type: str
    alternate: bool  # written with less usual kanji than the common form

    def __str__(self):
        name = f"{self.written}/{self.reading}" if self.reading else self.written
        return f"{name} ({self.sentences} sentences)"


def _matches(word: Word, config: Config) -> bool:
    """Every criterion except the alternate kanji forms."""
    if word.sentences < config.min_sentences:
        return False
    if config.max_word_length and len(word.written) > config.max_word_length:
        return False
    word_type = word.word_type.lower()
    if config.include_word_types and not any(
        t.lower() in word_type for t in config.include_word_types
    ):
        return False
    return not any(t.lower() in word_type for t in config.exclude_word_types)


def select_words(words: list, config: Config):
    """Return `(kept, ignored)`: the words that meet every criterion, most
    example sentences first, and those ignored only for their alternate kanji."""
    kept, ignored = [], []
    for word in sorted(words, key=lambda word: -word.sentences):
        if _matches(word, config):
            skip = word.alternate and not config.allow_alternate_kanji
            (ignored if skip else kept).append(word)
    return kept[: config.max_words_per_kanji or None], ignored
