"""The normal browser window in which the user logs in.

Google refuses logins in a browser that is controlled by a program. So the
browser is started like any other program, and nobody controls it while the user
logs in. The tool only asks it which addresses are open, and connects to it
once the user is back on renshuu.
"""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

BROWSERS = (
    ("Microsoft Edge", "Microsoft/Edge/Application/msedge.exe"),
    ("Google Chrome", "Google/Chrome/Application/chrome.exe"),
)
INSTALL_FOLDERS = ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")
START_TIMEOUT = 30
PROFILE_PREFIX = "renshuu-tango-bot-"


def find_browser():
    """Return `(name, path)` of the first browser installed, or None."""
    for name, program in BROWSERS:
        for variable in INSTALL_FOLDERS:
            path = Path(os.environ.get(variable, ""), program)
            if path.is_file():
                return name, path
    return None


def _free_port() -> int:
    with socket.socket() as connection:
        connection.bind(("127.0.0.1", 0))
        return connection.getsockname()[1]


def _delete_old_profiles() -> None:
    """Remove what is left when the console was closed during the work."""
    for folder in Path(tempfile.gettempdir()).glob(f"{PROFILE_PREFIX}*"):
        unused = folder.with_name(f"{folder.name}-old")
        try:
            folder.rename(unused)  # Windows refuses if a browser still uses it
        except OSError:
            continue
        shutil.rmtree(unused, ignore_errors=True)


class LoginBrowser:
    """A browser window with a temporary profile, deleted by `close`."""

    def __init__(self, program: Path, address: str):
        _delete_old_profiles()
        port = _free_port()
        self.url = f"http://127.0.0.1:{port}"
        self._profile = tempfile.mkdtemp(prefix=PROFILE_PREFIX)
        self._local = build_opener(ProxyHandler({}))  # never through a proxy
        self._process = subprocess.Popen(
            [
                str(program),
                f"--user-data-dir={self._profile}",
                f"--remote-debugging-port={port}",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-sync",
                "--disable-background-mode",
                "--start-maximized",
                address,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._start_limit = time.monotonic() + START_TIMEOUT
        self._started = False

    def addresses(self) -> list | None:
        """The addresses of the open tabs, or None once the user closed them."""
        try:
            with self._local.open(f"{self.url}/json/list", timeout=5) as answer:
                tabs = [tab["url"] for tab in json.load(answer) if tab["type"] == "page"]
        except (URLError, OSError):
            if self._started or time.monotonic() > self._start_limit:
                return None
            return []
        if tabs:
            self._started = True
        return tabs if tabs or not self._started else None

    def close(self) -> None:
        """Delete the profile. The window must already be closing."""
        try:
            self._process.wait(10)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        for _ in range(10):  # Windows may keep the files locked for a moment
            shutil.rmtree(self._profile, ignore_errors=True)
            if not os.path.exists(self._profile):
                return
            time.sleep(0.5)
