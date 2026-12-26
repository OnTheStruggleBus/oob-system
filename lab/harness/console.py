"""Console output that cannot change the exit code (R211-Q1, #190).

A canary reads the harness by exit code, so a log pipe that closed or a
path the console cannot encode must not turn a verdict into Python's own
1 (FAIL) or 120. Kept free of other imports: ``__main__`` needs it when
the runner itself cannot be loaded.
"""

from __future__ import annotations

import os
import sys


def say(text: str, *, err: bool = False) -> None:
    """Print one message to stdout, or stderr with ``err``; never raises
    for a console that cannot take it."""
    name = "stderr" if err else "stdout"
    try:
        try:
            print(text, file=getattr(sys, name), flush=True)
        except UnicodeEncodeError:
            escaped = text.encode("ascii", "backslashreplace").decode("ascii")
            print(escaped, file=getattr(sys, name), flush=True)
    except (OSError, ValueError):
        # Closed pipe, full disk or closed file. The text is still
        # buffered; swap the stream so the interpreter's flush at exit
        # does not fail on it and exit 120.
        setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
