"""Reading text files whatever Windows editor saved them."""

import codecs
from pathlib import Path


def read_text(path: Path) -> str:
    """Decode a file as UTF-8 (BOM or not), UTF-16 with BOM, or Shift-JIS."""
    raw = Path(path).read_bytes()
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp932")
