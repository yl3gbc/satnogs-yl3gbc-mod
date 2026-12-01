"""Shared methods"""

import os
import sys
from typing import NoReturn


def log_message(message: str = "", show: bool = False, err: bool = False, recur: bool = False, prefix: bool = True) -> None:
    """Simple print wrapper"""
    if not show:
        return

    out = sys.stderr if err else sys.stdout
    end = '\r' if recur else '\n'

    if recur:
        if sys.platform == "win32":
            message = ''.join(['\r', message])
        try:
            cols = os.get_terminal_size().columns
            if cols < len(message):
                message = message[:cols]
        except OSError:
            pass

    if prefix:
        message = f"[sstv] {message}"

    print(message, file=out, end=end)
