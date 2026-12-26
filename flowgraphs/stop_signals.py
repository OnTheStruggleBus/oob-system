"""HUP, INT and TERM turn the OOB TX flowgraph off, whenever they arrive.

Shared by ``oob_tx_service.py`` and ``run_oob_tx.py``. Stdlib only. Someone
who sends one of these wants the transmitter off, so none may be lost
(#37, R208-Q8), and none may wait for ever on a driver (R208-Q9):

1. **While Python starts and imports**, they are blocked. The unit starts
   Python that way (``env --block-signal``), and ``hold()`` keeps it so over
   the exec. A blocked signal waits; Python's own INT handler could lose it.
2. **Until the radio is open**: ``default()``. The signal ends the process at
   once, even inside a driver call that never returns.
3. **From the flowgraph's start on**: ``Catcher``. The run ends with the
   driver's own shutdown, within a time limit.
"""

from __future__ import annotations

import os
import signal
import threading

SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)


def hold() -> None:
    signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)


def default() -> None:
    for s in SIGNALS:
        signal.signal(s, signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, SIGNALS)


class Catcher:
    """Catches the signals from now on; ``by`` names the one that came.

    With ``limit_s`` a signal also sets off SIGALRM that much later, which
    ends the process if it is still there. That works while a driver call
    blocks the main thread, where Python runs its handlers: the
    interpreter's own C handler writes to the wakeup fd, and a thread waits
    there.
    """

    def __init__(self, limit_s: int) -> None:
        self.by: str | None = None
        if limit_s > 0:
            r, w = os.pipe()
            os.set_blocking(w, False)
            signal.set_wakeup_fd(w, warn_on_full_buffer=False)
            threading.Thread(target=self._bound, args=(r, limit_s), daemon=True).start()
        for s in SIGNALS:
            signal.signal(s, self._on_signal)

    def _on_signal(self, signum, _frame) -> None:
        self.by = signal.Signals(signum).name

    @staticmethod
    def _bound(r: int, limit_s: int) -> None:
        os.read(r, 1)
        signal.alarm(limit_s)
