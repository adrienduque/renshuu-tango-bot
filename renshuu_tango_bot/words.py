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

    def __str__(self):
        name = f"{self.written}/{self.reading}" if self.reading else self.written
        return f"{name} ({self.sentences} sentences)"


def matches(word: Word, config: Config) -> bool:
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


def select_words(words: list, config: Config) -> list:
    """Words that meet every criterion, most example sentences first."""
    kept = [word for word in words if matches(word, config)]
    kept.sort(key=lambda word: -word.sentences)
    return kept[: config.max_words_per_kanji or None]
