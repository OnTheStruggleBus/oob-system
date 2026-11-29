"""The PASS / FAIL / INCOMPLETE verdict shared by the two harnesses (#36).

``seam_loopback.py`` and ``run_oob_tx.py`` head the G0.5 loopback logs, so a
``RESULT: PASS`` line must mean the run happened, not only that no failure
counter moved (PR #91 QA-3). A run passes only when all of these hold:

- it ran for the requested duration (stopped early -> ``INCOMPLETE``);
- the work that should have happened did: packets moved at the carrier's
  rate, within tolerance of elapsed x rate (a stalled sink, a dead worker
  thread or a stopped clock fails here);
- the endpoint connected at least once, unless the run is an absence run;
- every worker thread was still alive at the end;
- the failure counters are zero (carrier gaps, sync, CC, underruns
  unless the run allows them, and stall gaps — the longest interval
  without packet progress, checked against 2x the reply timeout).

SDR driver underflows (UHD's ``U``, SoapySDR's ``UUU`` / underflow log) are
**not** in this verdict: the runner cannot see them. A bench log must
capture the driver's stderr and check it separately.

Pure stdlib, so it is unit-tested in CI without GNU Radio.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PASS = "PASS"
FAIL = "FAIL"
INCOMPLETE = "INCOMPLETE"

#: Exit status per verdict. INCOMPLETE is non-zero so CI and soak scripts
#: never read an interrupted run as a pass.
EXIT = {PASS: 0, FAIL: 1, INCOMPLETE: 3}

#: A run counts as full length when it reached this share of the request
#: (the stop poll is coarse, ~0.2 s).
DURATION_SLACK_S = 1.0
#: Moved count must be at least this share of elapsed x rate ...
RATE_FLOOR = 0.98
#: ... less this many items of start-up slack (priming, the first pull).
RATE_SLACK_ITEMS = 64


@dataclass
class RunFacts:
    """What a harness measured, in its own units (items = packets or sink
    ticks)."""

    requested_s: float  # 0 = open-ended (stopped by signal on purpose)
    elapsed_s: float
    interrupted: bool
    expected_items: float  # elapsed (or clocked time) x rate
    moved_items: int
    max_items: float | None = None  # upper bound, None = unchecked
    connected: bool = True
    allow_absent: bool = False
    dead_threads: list[str] = field(default_factory=list)
    failures: dict[str, int] = field(default_factory=dict)
    measured_ppm: float = 0.0  # (moved/expected - 1) in ppm; informational


def verdict(f: RunFacts) -> tuple[str, list[str]]:
    """``(PASS|FAIL|INCOMPLETE, reasons)``. Reasons are empty on PASS."""
    reasons: list[str] = []
    short = f.requested_s > 0 and f.elapsed_s + DURATION_SLACK_S < f.requested_s
    if short or (f.interrupted and f.requested_s > 0):
        reasons.append(
            f"ran {f.elapsed_s:.1f}s of the {f.requested_s:.1f}s requested"
            + (" (interrupted)" if f.interrupted else "")
        )
        # Still report what else went wrong, but the verdict is INCOMPLETE.
    floor = RATE_FLOOR * f.expected_items - RATE_SLACK_ITEMS
    if f.moved_items < floor:
        reasons.append(
            f"moved {f.moved_items} items, expected at least {floor:.0f} "
            f"({f.expected_items:.0f} at the carrier rate)"
        )
    if f.max_items is not None and f.moved_items > f.max_items:
        reasons.append(
            f"moved {f.moved_items} items, more than the {f.max_items:.0f} "
            "the carrier rate and buffer allow"
        )
    if not f.connected and not f.allow_absent:
        reasons.append("the endpoint never connected (null fill only)")
    for t in f.dead_threads:
        reasons.append(f"worker thread {t!r} died")
    for k, v in f.failures.items():
        if v:
            reasons.append(f"{k}={v}")
    if short or (f.interrupted and f.requested_s > 0):
        return INCOMPLETE, reasons
    return (PASS if not reasons else FAIL), reasons


def result_line(v: str, reasons: list[str], f: RunFacts, extra: str = "") -> str:
    """The one ``RESULT:`` line a log ends with: verdict, elapsed and the
    expected vs moved counts, then why (when not PASS)."""
    head = (
        f"RESULT: {v} elapsed={f.elapsed_s:.1f}s requested="
        f"{'open' if f.requested_s <= 0 else f'{f.requested_s:.1f}s'} "
        f"expected={f.expected_items:.0f} moved={f.moved_items}"
    )
    if extra:
        head += f" {extra}"
    if reasons:
        head += " (" + "; ".join(reasons) + ")"
    return head
