#!/usr/bin/env python3
"""Box-free, GNU-Radio-free loopback: the pull block against the seam (#36).

Runs the same ``SeamPuller`` the GR block uses, inside a model of the
flowgraph's clock: a producer thread pulls ``n`` packets at a time into a
bounded queue of ``buffer_ms`` airtime (the block's output buffer, with
GR-style backpressure), and a sink-clock thread drains one request's worth
every airtime, as the SDR's sample clock would. Two failure counts come out
of that, and they are different things:

- ``puller_underruns`` — slots the block null-filled itself (seam
  timeout, stall while a request is outstanding, or absence). Allowed while the daemon is gone; must be zero in a
  nominal run (G0.5, F6-2).
- ``carrier_gaps`` — sink-clock ticks that found the buffer empty. On air
  this is a carrier gap, which reads as ``E 01`` on the box. Must be zero
  in every run, nominal or not (ADR-002 Consequences).

It also checks every served packet's sync byte and per-PID continuity
counter. The verdict (``run_verdict.py``) is PASS (exit 0) only when the
run lasted the requested ``--duration``, the sink clock ticked at the
carrier's rate, the endpoint connected (unless ``--allow-absent``), both
worker threads were alive at the end, ``carrier_gaps == 0``, no sync or CC
break, and (unless ``--allow-underruns``) ``puller_underruns == 0``. A run
stopped early (Ctrl-C, SIGTERM) is INCOMPLETE (exit 3), never PASS. The
``RESULT`` line carries elapsed time and expected vs actual sink ticks.

    cargo run --release -p oob-mux --example seam_serve -- \\
        --socket /tmp/oob-seam.sock --fill 0.4 --log-every 60s --duration 65m
    python3 flowgraphs/seam_loopback.py --socket /tmp/oob-seam.sock \\
        --duration 1h --log-every 60s

Rates are parameters until O7 (``--symbol-rate``, ``--coded-packet-bytes``).
"""

from __future__ import annotations

import argparse
import os
import queue
import signal
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from oob_pull_source import (  # noqa: E402
    FROM_ENDPOINT,
    NULL_PID,
    PACKET_SIZE_V1,
    SYNC_BYTE,
    SeamPuller,
    packet_rate,
)
from run_verdict import EXIT, RunFacts, result_line, verdict  # noqa: E402


def parse_duration(s: str) -> float:
    units = {"s": 1, "m": 60, "h": 3600}
    total, num = 0.0, ""
    for ch in s:
        if ch.isdigit() or ch == ".":
            num += ch
        elif ch in units and num:
            total += float(num) * units[ch]
            num = ""
        else:
            raise argparse.ArgumentTypeError(f"bad duration {s!r} (use e.g. 90s, 1h5m)")
    if num:
        raise argparse.ArgumentTypeError(f"bad duration {s!r}: missing unit")
    return total


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--socket", default="/tmp/oob-seam.sock")
    ap.add_argument("--n", type=int, default=16, help="packets per request")
    ap.add_argument("--reply-timeout-ms", type=float, default=50.0)
    ap.add_argument("--buffer-ms", type=float, default=200.0)
    ap.add_argument("--symbol-rate", type=float, default=1.024e6)
    ap.add_argument("--coded-packet-bytes", type=int, default=PACKET_SIZE_V1)
    ap.add_argument("--duration", type=parse_duration, default=parse_duration("60s"))
    ap.add_argument("--log-every", type=parse_duration, default=parse_duration("10s"))
    ap.add_argument("--allow-underruns", action="store_true",
                    help="absence or stall drill: underruns allowed, carrier gaps never")
    ap.add_argument("--allow-absent", action="store_true",
                    help="absence soak: the endpoint need not connect (implies --allow-underruns)")
    a = ap.parse_args(argv)
    if a.allow_absent:
        a.allow_underruns = True

    rate = packet_rate(a.symbol_rate, a.coded_packet_bytes)
    airtime = a.n / rate
    depth = max(2, int(a.buffer_ms / 1000.0 / airtime))
    puller = SeamPuller(a.socket, n=a.n, reply_timeout_s=a.reply_timeout_ms / 1000.0)
    if not os.path.exists(a.socket):
        print(f"seam_loopback: WARNING no endpoint at {a.socket} yet: "
              "null-filling until one appears", flush=True)
    print(
        f"seam_loopback: socket={a.socket} n={a.n} packet_rate={rate:.2f}/s "
        f"airtime={airtime * 1e3:.3f}ms buffer={depth} requests "
        f"({depth * airtime * 1e3:.0f}ms) reply_timeout={a.reply_timeout_ms}ms",
        flush=True,
    )
    if a.reply_timeout_ms > a.buffer_ms / 2:
        print("seam_loopback: WARNING reply timeout exceeds half the buffer", flush=True)

    buf: queue.Queue[bytes] = queue.Queue(maxsize=depth)
    stop = threading.Event()
    lock = threading.Lock()
    checks = {"sync_losses": 0, "cc_breaks": 0, "slow_pulls": 0, "max_pull_ms": 0.0}
    last_cc: dict[int, int] = {}
    errors: dict[str, str] = {}

    def guarded(name, fn):
        def run() -> None:
            try:
                fn()
            except BaseException as e:  # noqa: BLE001 - reported in the verdict
                errors[name] = repr(e)
                print(f"seam_loopback: {name} thread died: {e!r}", flush=True)
        return run

    def produce() -> None:
        while not stop.is_set():
            t0 = time.monotonic()
            chunk = puller.pull()
            dt = time.monotonic() - t0
            with lock:
                checks["max_pull_ms"] = max(checks["max_pull_ms"], dt * 1e3)
                if dt > airtime:
                    checks["slow_pulls"] += 1
            if puller.last_delivery in FROM_ENDPOINT:
                for off in range(0, len(chunk), PACKET_SIZE_V1):
                    if chunk[off] != SYNC_BYTE:
                        checks["sync_losses"] += 1
                        continue
                    pid = ((chunk[off + 1] & 0x1F) << 8) | chunk[off + 2]
                    if pid == NULL_PID:
                        continue
                    cc = chunk[off + 3] & 0x0F
                    prev = last_cc.get(pid)
                    if prev is not None and cc != (prev + 1) & 0x0F:
                        checks["cc_breaks"] += 1
                    last_cc[pid] = cc
            else:
                last_cc.clear()  # a reconnect may restart the stream
            while not stop.is_set():
                try:
                    buf.put(chunk, timeout=0.1)
                    break
                except queue.Full:
                    continue

    sink = {"ticks": 0, "gaps": 0, "clock_start": None}

    def drain() -> None:
        # Prime: like an SDR sink, start the clock once the buffer has filled.
        while not buf.full() and not stop.is_set():
            time.sleep(0.001)
        due = time.monotonic()
        sink["clock_start"] = due
        while not stop.is_set():
            now = time.monotonic()
            if due > now:
                time.sleep(due - now)
            due += airtime
            try:
                buf.get_nowait()
            except queue.Empty:
                sink["gaps"] += 1
            sink["ticks"] += 1

    prod = threading.Thread(target=guarded("producer", produce), daemon=True)
    cons = threading.Thread(target=guarded("sink-clock", drain), daemon=True)
    started = time.monotonic()
    prod.start()
    cons.start()

    def line() -> str:
        with lock:
            c = dict(checks)
        return (
            f"{puller.log_line()} carrier_gaps={sink['gaps']} "
            f"sink_ticks={sink['ticks']} sync_losses={c['sync_losses']} "
            f"cc_breaks={c['cc_breaks']} slow_pulls={c['slow_pulls']} "
            f"max_pull_ms={c['max_pull_ms']:.1f}"
        )

    interrupted = {"by": None}

    def on_term(signum, _frame):
        interrupted["by"] = signal.Signals(signum).name

    signal.signal(signal.SIGTERM, on_term)
    next_log = started + a.log_every
    try:
        while interrupted["by"] is None:
            elapsed = time.monotonic() - started
            if elapsed >= a.duration:
                break
            if time.monotonic() >= next_log:
                print(f"{elapsed:8.0f}s {line()}", flush=True)
                next_log += a.log_every
            time.sleep(0.05)
    except KeyboardInterrupt:
        interrupted["by"] = "SIGINT"
    end = time.monotonic()
    dead = [name for name, t in (("producer", prod), ("sink-clock", cons))
            if not t.is_alive()]
    stop.set()
    prod.join(timeout=2)
    cons.join(timeout=2)
    puller.close()
    elapsed = end - started
    print(f"{elapsed:8.0f}s FINAL {line()}", flush=True)

    if puller.connects == 0:
        print("seam_loopback: WARNING the endpoint never connected: this run "
              "measured null fill only", flush=True)
    if interrupted["by"]:
        print(f"seam_loopback: stopped early by {interrupted['by']}", flush=True)
    # The sink clock starts once the buffer has primed; a clock that never
    # started is measured from the run's start, so it fails the rate check.
    clock_start = sink["clock_start"] or started
    expected = max(0.0, end - clock_start) / airtime
    failures = {
        "carrier_gaps": sink["gaps"],
        "sync_losses": checks["sync_losses"],
        "cc_breaks": checks["cc_breaks"],
    }
    if not a.allow_underruns:
        failures["puller_underruns"] = puller.underruns
    facts = RunFacts(
        requested_s=a.duration,
        elapsed_s=elapsed,
        interrupted=interrupted["by"] is not None,
        expected_items=expected,
        moved_items=sink["ticks"],
        max_items=expected + 5,
        connected=puller.connects > 0,
        allow_absent=a.allow_absent,
        dead_threads=dead,
        failures=failures,
    )
    v, reasons = verdict(facts)
    print(result_line(v, reasons, facts,
                      extra=f"unit=sink_ticks underruns={puller.underruns} "
                            f"carrier_gaps={sink['gaps']}"), flush=True)
    return EXIT[v]


if __name__ == "__main__":
    sys.exit(main())
