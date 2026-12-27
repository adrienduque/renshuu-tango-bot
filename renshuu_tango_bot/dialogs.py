"""The standard "open file" window of Windows, through tkinter.

tkinter comes with Python: there is nothing more to install.
"""

import gc
import tkinter
from pathlib import Path
from tkinter import filedialog


def choose_file(title: str, folder: Path, description: str, extensions: tuple) -> Path | None:
    """Return the chosen file, or None if the user cancelled."""
    # tkinter needs a main window. Ours stays hidden, and only makes sure that
    # the "open file" window appears in front of the console.
    window = tkinter.Tk()
    window.withdraw()
    window.attributes("-topmost", True)
    try:
        chosen = filedialog.askopenfilename(
            parent=window, title=title, initialdir=folder, filetypes=[(description, extensions)]
        )
    finally:
        window.destroy()
        # tkinter crashes if its objects are freed later by another thread.
        del window
        gc.collect()
    return Path(chosen) if chosen else None
