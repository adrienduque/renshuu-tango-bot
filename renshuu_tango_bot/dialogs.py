"""The standard "open file" window of Windows, through pywin32."""

import contextlib
import os
import sys
from pathlib import Path

import pywintypes
import win32con
import win32gui


@contextlib.contextmanager
def _silent_console():
    """Hide what other programs write in the console. The window loads the
    extensions that are installed in Windows Explorer, and some print text."""
    sys.stdout.flush()
    outputs = {number: os.dup(number) for number in (1, 2)}
    nothing = os.open(os.devnull, os.O_WRONLY)
    try:
        for number in outputs:
            os.dup2(nothing, number)
        yield
    finally:
        for number, console in outputs.items():
            os.dup2(console, number)
            os.close(console)
        os.close(nothing)


def choose_file(title: str, folder: Path, description: str, extensions: tuple) -> Path | None:
    """Return the chosen file, or None if the user cancelled."""
    patterns = ";".join(f"*{extension}" for extension in extensions)
    try:
        with _silent_console():
            chosen, _, _ = win32gui.GetOpenFileNameW(
                Title=title,
                InitialDir=str(folder),
                Filter=f"{description} ({patterns})\0{patterns}\0",
                Flags=win32con.OFN_EXPLORER
                | win32con.OFN_FILEMUSTEXIST
                | win32con.OFN_HIDEREADONLY
                | win32con.OFN_NOCHANGEDIR,
                MaxFile=32_768,
            )
    except pywintypes.error as error:
        if error.winerror == 0:  # the window was closed without choosing
            return None
        raise
    return Path(chosen)
