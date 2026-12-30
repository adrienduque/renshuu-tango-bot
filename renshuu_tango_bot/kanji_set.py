"""Reading the kanji set files (one text file = one set)."""

from pathlib import Path

from .textfile import read_text

# CJK Unified Ideographs, extensions and compatibility ideographs.
_KANJI_RANGES = (
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0x20000, 0x323AF),
)
_SEPARATORS = set(",;、。，；・|/")


def is_kanji(char: str) -> bool:
    return any(low <= ord(char) <= high for low, high in _KANJI_RANGES)


def parse_kanji(text: str):
    """Return `(kanji, discarded)`, in file order and without duplicates.

    Spaces, line breaks and common separators are skipped silently, and lines
    that start with # are comments.
    """
    kanji, discarded = {}, {}
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        for char in line:
            if is_kanji(char):
                kanji[char] = True
            elif not char.isspace() and char not in _SEPARATORS:
                discarded[char] = True
    return list(kanji), list(discarded)


def load_kanji_set(path: Path):
    return parse_kanji(read_text(path))


def format_kanji(kanji: list) -> str:
    """Rows of 30 kanji, for the console and for the files."""
    return "\n".join(" ".join(kanji[i : i + 30]) for i in range(0, len(kanji), 30))
 
 
LEFT_SUFFIX = "_kanjis_left"
 
 
def save_kanji_left(original: Path, kanji: list) -> Path:
    """Write the remaining kanji next to the set they come from. The file is a
    normal set, that the user can choose the next time. If the set was already
    a file of remaining kanji, it is replaced."""
    if original.stem.endswith(LEFT_SUFFIX):
        path = original
    else:
        path = original.with_name(f"{original.stem}{LEFT_SUFFIX}.txt")
    path.write_text(format_kanji(kanji) + "\n", encoding="utf-8")
    return path
