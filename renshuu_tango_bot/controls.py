"""The keyboard while words are being added: p + Enter pauses the tool."""

import sys
import threading


class PauseRequested(Exception):
    """The user asked to pause: save the remaining kanji and stop."""


class Controls:
    """Reads the console in the background."""

    def __init__(self):
        self._pause = False
        self._finishing = False
        self._thread = threading.Thread(target=self._listen, daemon=True)
        self._thread.start()

    def _listen(self):
        for line in sys.stdin:
            if self._finishing:
                return
            if line.strip().lower() == "p":
                self._pause = True
                print("Pausing after the current action...", flush=True)

    def checkpoint(self):
        """Called between two actions; raise PauseRequested after p."""
        if self._pause:
            raise PauseRequested

    def wait_for_enter(self, message: str):
        """Final prompt. The listening thread owns the keyboard, so ask it."""
        self._finishing = True
        print(message, flush=True)
        while self._thread.is_alive():
            self._thread.join(0.5)
