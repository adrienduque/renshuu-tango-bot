"""The log of actions shown in the console."""

import time


def log(action: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {action}", flush=True)
