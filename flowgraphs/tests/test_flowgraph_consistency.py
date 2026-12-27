"""Keeps qpsk_oob_tx.grc and run_oob_tx.py in step (#36). Stdlib only.

The .grc is the GRC view of the flowgraph; run_oob_tx.py is the versioned
headless runner. Both must carry the same chain and defaults, and the .grc
must ship with only the null sink (no RF) enabled (AGENTS.md §7: an RF
sink is enabled by hand at the bench, into a physical 75-ohm dummy load).
"""

from __future__ import annotations

import contextlib
import io
import os
import random
import signal
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
FG = os.path.dirname(HERE)
sys.path.insert(0, FG)

import oob_pull_source as ps  # noqa: E402
import run_oob_tx  # noqa: E402
import stop_signals  # noqa: E402
import run_verdict as rv  # noqa: E402


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def load_grc(path: str) -> tuple[dict[str, dict], list[tuple[str, str]]]:
    """Minimal reader for the regular shape GRC 3.10 writes: block name, id,
    parameters, state; and the connection list."""
    blocks: dict[str, dict] = {}
    conns: list[tuple[str, str]] = []
    cur: dict | None = None
    section = None
    sub = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            if not line.startswith(" ") and not line.startswith("-"):
                section = line.rstrip(":")
                continue
            if section == "blocks":
                if line.startswith("- name: "):
                    cur = {"id": None, "params": {}, "state": None}
                    blocks[line[len("- name: "):].strip()] = cur
                elif cur is not None and line.startswith("  id: "):
                    cur["id"] = line[len("  id: "):].strip()
                elif line.startswith("  parameters:"):
                    sub = "params"
                elif line.startswith("  states:"):
                    sub = "states"
                elif cur is not None and line.startswith("    "):
                    k, _, v = line.strip().partition(": ")
                    if sub == "params":
                        cur["params"][k] = _unquote(v)
                    elif sub == "states" and k == "state":
                        cur["state"] = v.strip()
            elif section == "connections" and line.startswith("- ["):
                parts = [p.strip().strip("'") for p in line[3:-1].split(",")]
                conns.append((parts[0], parts[2]))
    return blocks, conns


class GrcMatchesRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.blocks, cls.conns = load_grc(os.path.join(FG, "qpsk_oob_tx.grc"))
        cls.by_id = {b["id"]: n for n, b in cls.blocks.items()}

    def val(self, name: str) -> str:
        return self.blocks[name]["params"]["value"]

    def test_defaults_agree(self) -> None:
        d = run_oob_tx.DEFAULTS
        self.assertEqual(float(self.val("symbol_rate")), d["symbol_rate"])
        self.assertEqual(int(self.val("sps")), d["sps"])
        self.assertEqual(float(self.val("rrc_alpha")), d["rrc_alpha"])
        self.assertEqual(int(self.val("rrc_span")), d["rrc_span_symbols"])
        self.assertEqual(self.val("socket_path"), d["socket_path"])
        self.assertEqual(int(self.val("n")), d["n"])
        self.assertEqual(float(self.val("reply_timeout_ms")), d["reply_timeout_ms"])
        self.assertEqual(float(self.val("buffer_ms")), d["buffer_ms"])
        self.assertEqual(int(self.val("coded_packet_bytes")), d["coded_packet_bytes"])
        self.assertEqual(float(self.val("freq_mhz")), d["freq_mhz"])
        self.assertEqual(float(self.val("amplitude")), d["amplitude"])

    def test_reply_timeout_covered_by_buffer(self) -> None:
        self.assertLessEqual(float(self.val("reply_timeout_ms")), float(self.val("buffer_ms")) / 2)

    def test_symbol_rate_is_the_documented_oob_rate(self) -> None:
        # docs/facts.yaml oob_stream.symbol_rate_msym_s
        self.assertEqual(float(self.val("symbol_rate")), 1.024e6)

    def test_chain_order(self) -> None:
        chain = [
            "oob_pull_source", "oob_coding_slot", "blocks_packed_to_unpacked_xx",
            "digital_chunks_to_symbols_xx", "interp_fir_filter_xxx",
            "blocks_multiply_const_vxx", "blocks_throttle2", "blocks_null_sink",
        ]
        names = [self.by_id[i] for i in chain]
        for a, b in zip(names, names[1:]):
            self.assertIn((a, b), self.conns, f"{a} -> {b} missing")

    def test_no_packet_vector_buffers(self) -> None:
        # 188-byte item buffers round up to >= 4096 packets (seconds of
        # airtime) on 16 KiB-page hosts; the chain stays on byte streams.
        for vec in ("blocks_stream_to_vector", "blocks_vector_to_stream"):
            self.assertNotIn(vec, self.by_id)

    def test_qpsk_mapping_matches(self) -> None:
        unpack = self.blocks[self.by_id["blocks_packed_to_unpacked_xx"]]["params"]
        self.assertEqual(unpack["bits_per_chunk"], "2")
        self.assertEqual(unpack["endianness"], "gr.GR_MSB_FIRST")
        table = self.val("qpsk_points")
        for p in run_oob_tx.QPSK_POINTS:
            re_, im = int(round(p.real * 2**0.5)), int(round(p.imag * 2**0.5))
            self.assertIn(f"complex({re_}, {im})", table)

    def test_only_the_null_sink_is_enabled(self) -> None:
        for rf in ("uhd_usrp_sink", "soapy_hackrf_sink", "soapy_plutosdr_sink"):
            name = self.by_id[rf]
            self.assertEqual(self.blocks[name]["state"], "disabled", rf)
            self.assertIn("CLOSED PLANT", self.blocks[name]["params"]["comment"])
        for sw in ("blocks_throttle2", "blocks_null_sink"):
            self.assertEqual(self.blocks[self.by_id[sw]]["state"], "enabled", sw)

    def test_rf_sinks_tune_the_carrier_parameter(self) -> None:
        self.assertIn("freq_mhz", self.blocks[self.by_id["uhd_usrp_sink"]]["params"]["center_freq0"])
        self.assertIn("freq_mhz", self.blocks[self.by_id["soapy_hackrf_sink"]]["params"]["center_freq"])
        self.assertIn("freq_mhz", self.blocks[self.by_id["soapy_plutosdr_sink"]]["params"]["center_freq"])

    def test_grc_refuses_carriers_outside_the_agile_range(self) -> None:
        # QA-7: the generated script checks the carrier before any sink is
        # made, with the same range the runner enforces.
        snip = self.blocks[self.by_id["snippet"]]
        self.assertEqual(snip["state"], "enabled")
        self.assertEqual(snip["params"]["section"], "init_before_blocks")
        lo, hi = ps.OOB_AGILE_MHZ
        self.assertIn(f"if not {lo} <= self.freq_mhz <= {hi}: raise SystemExit(", snip["params"]["code"])
        # and the check works as written
        code = snip["params"]["code"]
        for f, ok in ((104.2, True), (69.9, False), (130.1, False), (200.0, False)):
            ns = {"self": type("tb", (), {"freq_mhz": f})()}
            if ok:
                exec(code, ns)  # noqa: S102 - the .grc's own one-line snippet
            else:
                with self.assertRaises(SystemExit):
                    exec(code, ns)  # noqa: S102

    def test_pluto_sink_is_addressable(self) -> None:
        # A-9: a network-attached LibreSDR is reached by URI.
        self.assertEqual(self.val("pluto_uri"), "")
        dev_args = self.blocks[self.by_id["soapy_plutosdr_sink"]]["params"]["dev_args"]
        self.assertIn("pluto_uri", dev_args)

    def test_rf_sinks_start_at_minimum_gain(self) -> None:
        hackrf = self.blocks[self.by_id["soapy_hackrf_sink"]]["params"]
        self.assertEqual((hackrf["amp"], hackrf["vga"]), ("False", "0"))
        self.assertEqual(self.blocks[self.by_id["soapy_plutosdr_sink"]]["params"]["gain"], "0")
        self.assertEqual(self.blocks[self.by_id["uhd_usrp_sink"]]["params"]["gain0"], "0")


class RunnerGuards(unittest.TestCase):
    def test_rf_sink_needs_closed_plant(self) -> None:
        for sink in ("uhd", "hackrf", "pluto", "osmosdr", "iio"):
            with self.assertRaises(SystemExit):
                run_oob_tx.parse(["--sink", sink])
            run_oob_tx.parse(["--sink", sink, "--closed-plant"])

    def test_carrier_must_be_in_the_oob_agile_range(self) -> None:
        with self.assertRaises(SystemExit):
            run_oob_tx.parse(["--freq-mhz", "200"])
        with self.assertRaises(SystemExit):
            run_oob_tx.parse(["--freq-mhz", "60"])
        for f in run_oob_tx.HUNT_TABLE_MHZ:
            run_oob_tx.parse(["--freq-mhz", str(f)])

    def test_hunt_table_matches_facts(self) -> None:
        facts = os.path.join(FG, "..", "docs", "facts.yaml")
        with open(facts, encoding="utf-8") as f:
            text = f.read()
        block = text.split("carriers_in_box_scroll_order:")[1].split("\n\n")[0]
        carriers = [float(x.strip().strip('-').strip().strip('"')) for x in block.strip().splitlines()]
        self.assertEqual(tuple(carriers), run_oob_tx.HUNT_TABLE_MHZ)

    def test_default_sink_is_the_null_sink(self) -> None:
        self.assertEqual(run_oob_tx.parse([]).sink, "null")

    def test_pluto_uri_reaches_the_soapy_device(self) -> None:
        a = run_oob_tx.parse(["--sink", "pluto", "--closed-plant"])
        self.assertEqual(run_oob_tx.soapy_device(a), "driver=plutosdr")
        a = run_oob_tx.parse(["--sink", "pluto", "--closed-plant", "--uri", "ip:10.0.0.9"])
        self.assertEqual(run_oob_tx.soapy_device(a), "driver=plutosdr,uri=ip:10.0.0.9")
        a = run_oob_tx.parse(["--sink", "hackrf", "--closed-plant", "--uri", "ip:10.0.0.9"])
        self.assertEqual(run_oob_tx.soapy_device(a), "driver=hackrf")


class RunnerVerdict(unittest.TestCase):
    """QA-3: the runner's RESULT line means the run happened."""

    RATE = ps.packet_rate(1.024e6, 188)

    def facts(self, argv, elapsed, packets, interrupted=False, connects=1, underruns=0,
              max_stall_s=0.0):
        a = run_oob_tx.parse(argv)
        return run_oob_tx.runner_facts(a, elapsed, interrupted, packets, connects,
                                       underruns, self.RATE, max_stall_s=max_stall_s)

    def test_full_run_passes(self) -> None:
        f = self.facts(["--duration", "10"], 10.0, int(10.65 * self.RATE))
        self.assertEqual(rv.verdict(f), (rv.PASS, []))

    def test_sigterm_early_is_incomplete(self) -> None:
        f = self.facts(["--duration", "86400"], 4.0, int(4.65 * self.RATE), interrupted=True)
        v, why = rv.verdict(f)
        self.assertEqual(v, rv.INCOMPLETE)
        self.assertNotEqual(rv.EXIT[v], 0)
        self.assertTrue(any("requested" in r for r in why))

    def test_sink_that_stops_draining_fails(self) -> None:
        # QA's injected sink: 10 s run, 1,840 packets instead of ~13,600
        f = self.facts(["--duration", "10"], 10.0, 1840)
        v, why = rv.verdict(f)
        self.assertEqual(v, rv.FAIL)
        self.assertTrue(any("expected at least" in r for r in why))

    def test_impossible_count_fails(self) -> None:
        # 49,984 packets cannot come out of 30 s of this chain (QA-4)
        f = self.facts(["--duration", "30"], 30.0, 49984)
        self.assertEqual(rv.verdict(f)[0], rv.FAIL)

    def test_never_connected_fails(self) -> None:
        f = self.facts(["--duration", "10", "--allow-underruns"], 10.0,
                       int(10.6 * self.RATE), connects=0, underruns=850)
        self.assertEqual(rv.verdict(f)[0], rv.FAIL)

    def test_underruns_fail_unless_allowed(self) -> None:
        n = int(10.6 * self.RATE)
        self.assertEqual(rv.verdict(self.facts(["--duration", "10"], 10.0, n, underruns=3))[0], rv.FAIL)
        self.assertEqual(
            rv.verdict(self.facts(["--duration", "10", "--allow-underruns"], 10.0, n, underruns=3))[0],
            rv.PASS)

    def test_open_ended_run_ends_by_signal(self) -> None:
        f = self.facts([], 30.0, int(30.6 * self.RATE), interrupted=True)
        self.assertEqual(rv.verdict(f)[0], rv.PASS)

    def test_result_line_carries_elapsed_and_counts(self) -> None:
        f = self.facts(["--duration", "10"], 10.0, 1840)
        v, why = rv.verdict(f)
        line = rv.result_line(v, why, f)
        self.assertTrue(line.startswith("RESULT: FAIL elapsed=10.0s requested=10.0s expected="))
        self.assertIn("moved=1840", line)

    def test_stall_near_end_fails(self) -> None:
        # QA3-1: a stall gap above the fixed 2.0 s bound is a FAIL.
        n = int(10.6 * self.RATE)
        stall = 2.5  # above STALL_BOUND_S (2.0)
        f = self.facts(["--duration", "10"], 10.0, n, max_stall_s=stall)
        v, why = rv.verdict(f)
        self.assertEqual(v, rv.FAIL)
        self.assertTrue(any("stall_gap" in r for r in why))

    def test_stall_within_bound_passes(self) -> None:
        # A stall below 2.0 s is fine (200 ms poll interval is normal).
        n = int(10.6 * self.RATE)
        f = self.facts(["--duration", "10"], 10.0, n, max_stall_s=0.5)
        self.assertEqual(rv.verdict(f)[0], rv.PASS)

    def test_24h_plus50ppm_sdr_clock_passes(self) -> None:
        # QA-9: +50 ppm over 86400 s must PASS (within 200 ppm tolerance).
        elapsed = 86400.0
        expected = elapsed * self.RATE
        packets = int(expected * (1.0 + 50e-6))
        f = self.facts(["--duration", "86400"], elapsed, packets)
        self.assertEqual(rv.verdict(f)[0], rv.PASS)

    def test_impossible_count_still_fails(self) -> None:
        # The existing 49,984-in-30s case must still FAIL.
        f = self.facts(["--duration", "30"], 30.0, 49984)
        self.assertEqual(rv.verdict(f)[0], rv.FAIL)

    def test_measured_ppm_in_facts(self) -> None:
        elapsed = 100.0
        expected = elapsed * self.RATE
        packets = int(expected * 1.00005)  # +50 ppm
        f = self.facts(["--duration", "100"], elapsed, packets)
        self.assertAlmostEqual(f.measured_ppm, 50.0, delta=5.0)


class Progress(unittest.TestCase):
    """QA3-1: the watchdog main() runs, sample by sample."""

    def run_samples(self, samples) -> float:
        p = run_oob_tx.ProgressTracker(0.0)
        for t, count in samples:
            p.sample(t, count)
        return p.max_gap_s

    def test_healthy_200ms_spaced_no_stall(self) -> None:
        # 50 samples at ~200 ms with monotonically increasing counts.
        samples = [(i * 0.2, i * 16) for i in range(1, 51)]
        self.assertAlmostEqual(self.run_samples(samples), 0.2)

    def test_freeze_then_progress_detected(self) -> None:
        # Healthy for 5 s, a 3 s freeze, then progress resumes; the gap
        # stays recorded through the healthy samples that follow.
        samples = [(i * 0.2, i * 16) for i in range(1, 26)]
        samples += [(6.0, 400), (8.0, 400), (8.2, 416), (8.4, 432)]
        self.assertAlmostEqual(self.run_samples(samples), 3.2)

    def test_open_gap_counted_at_the_latest_sample(self) -> None:
        # Progress stops and the last sample comes 2.5 s later.
        samples = [(0.2, 16), (0.4, 32), (2.9, 32)]
        self.assertAlmostEqual(self.run_samples(samples), 2.5)

    def test_no_progress_from_the_start(self) -> None:
        self.assertAlmostEqual(self.run_samples([(1.0, 0), (3.0, 0)]), 3.0)

    def test_no_samples_is_zero(self) -> None:
        self.assertEqual(self.run_samples([]), 0.0)


class _Clock:
    """Stands in for the ``time`` module inside run_oob_tx."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.now += s
        assert self.now < 100_000, "an open-ended run that nothing ended"


class _FakeRun:
    """The ``tb`` and ``src`` that build() returns, on a fake clock: packets
    arrive at the carrier rate, except while frozen (they catch up after).
    """

    RATE = ps.packet_rate(1.024e6, 188)

    def __init__(self, clock: _Clock, freeze=(0.0, 0.0), teardown_s=0.0,
                 slow_poll=(None, 0.0), surge_at=None, pace=1.0,
                 jitter=lambda t: 0.0) -> None:
        self.clock, self.freeze, self.teardown_s = clock, freeze, teardown_s
        self.surge_at, self.pace, self.jitter = surge_at, pace, jitter
        self.slow_poll_at, self.slow_poll_s = slow_poll
        self.t0 = self.stopped_at = None

    # top block
    def start(self) -> None:
        self.t0 = self.clock.now

    def stop(self) -> None:
        self.stopped_at = self.clock.now
        self.clock.now += self.teardown_s

    def wait(self) -> None:
        pass

    # pull source
    def packets(self) -> int:
        end = self.clock.now if self.stopped_at is None else self.stopped_at
        t = end - self.t0
        lo, hi = self.freeze
        count = int(((lo if lo <= t < hi else t) * self.pace + self.jitter(t)) * self.RATE)
        if self.surge_at is not None and t > self.surge_at:
            count += int((t - self.surge_at) * 50 * self.RATE)
        if self.slow_poll_at is not None and t >= self.slow_poll_at:
            # this poll returns, then time passes before the next one
            self.slow_poll_at = None
            self.clock.now += self.slow_poll_s
        return count

    def connects(self) -> int:
        return 1

    def underruns(self) -> int:
        return 0

    def log_line(self) -> str:
        return "fake"


class RunnerMainWatchdog(unittest.TestCase):
    """QA4-1: the watchdog as main() runs it, without GNU Radio or a clock."""

    def run_main(self, duration: str, *argv: str, **fake) -> tuple[int, str]:
        clock = self.clock = _Clock()
        run = _FakeRun(clock, **fake)
        out = io.StringIO()
        with mock.patch.object(run_oob_tx.ps, "HAVE_GR", True), \
                mock.patch.object(run_oob_tx, "build", lambda a: (run, run, None)), \
                mock.patch.object(run_oob_tx, "time", clock), \
                mock.patch.object(run_oob_tx, "signal") as self.signal, \
                mock.patch.object(run_oob_tx, "stop_signals") as stop_signals, \
                contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            stop_signals.Catcher.return_value.by = None
            code = run_oob_tx.main(["--duration", duration, *argv])
        return code, out.getvalue()

    def assert_only_stall(self, code: int, out: str) -> None:
        self.assertEqual(code, rv.EXIT[rv.FAIL], out)
        self.assertIn("RESULT: FAIL", out)
        self.assertIn("(stall_gap=", out)  # first reason: no other failure
        self.assertNotIn(";", out.split("(stall_gap=")[1])

    def test_healthy_run_passes(self) -> None:
        code, out = self.run_main("10")
        self.assertEqual(code, rv.EXIT[rv.PASS], out)

    def test_mid_run_freeze_that_catches_up_fails(self) -> None:
        # The packet total is whole at the end; only the watchdog sees it.
        self.assert_only_stall(*self.run_main("10", freeze=(4.0, 7.0)))

    def test_gap_before_the_cutoff_fails(self) -> None:
        # 3 s pass between the last in-loop poll and the final sample.
        self.assert_only_stall(*self.run_main("600", slow_poll=(599.9, 3.0)))

    def test_slow_teardown_is_not_a_stall(self) -> None:
        code, out = self.run_main("10", teardown_s=5.0)
        self.assertEqual(code, rv.EXIT[rv.PASS], out)

    # --watchdog: how the host service's open-ended run ends (#37)

    def test_open_ended_run_ends_when_the_sink_stops(self) -> None:
        code, out = self.run_main("0", "--watchdog", "10", freeze=(60.0, 1e9))
        self.assertEqual(code, rv.EXIT[rv.FAIL], out)
        self.assertIn("watchdog=1", out)
        self.assertAlmostEqual(self.clock.now - 1000.0, 70.0, delta=1.0)
        # opening and teardown are bounded, by the default action of SIGALRM
        self.signal.signal.assert_called_with(self.signal.SIGALRM, self.signal.SIG_DFL)
        self.assertEqual([c.args[0] for c in self.signal.alarm.call_args_list],
                         [run_oob_tx.OPEN_S, 0, run_oob_tx.TEARDOWN_S])

    def test_open_ended_run_ends_when_the_sink_cannot_keep_up(self) -> None:
        # R208-Q5: a quarter of the rate, and a little under the 98 % floor
        for pace, within_s in ((0.25, 20.0), (0.9, 130.0), (0.97, 1010.0)):
            code, out = self.run_main("0", "--watchdog", "10", pace=pace)
            self.assertEqual(code, rv.EXIT[rv.FAIL], out)
            self.assertIn("watchdog=1", out)
            self.assertLess(self.clock.now - 1000.0, within_s, pace)

    def test_a_day_of_jitter_does_not_trip_it(self) -> None:
        # The clock at the slow end of the tolerance, and every poll off by
        # up to the largest lead the chain can hold.
        rng = random.Random(37)
        code, out = self.run_main(
            "86400", "--watchdog", "10", pace=1 - run_oob_tx.RATE_PPM_TOLERANCE * 1e-6,
            jitter=lambda t: rng.uniform(0, run_oob_tx.MAX_LEAD_S))
        self.assertNotIn("watchdog", out)
        self.assertAlmostEqual(self.clock.now - 1000.0, 86400.0, delta=1.0)

    def test_open_ended_run_ends_when_the_sink_runs_away(self) -> None:
        code, out = self.run_main("0", "--watchdog", "10", surge_at=3600.0)
        self.assertEqual(code, rv.EXIT[rv.FAIL], out)
        self.assertIn("watchdog=1", out)
        self.assertLess(self.clock.now - 1000.0, 3602.0)

    def test_watchdog_rides_out_a_shorter_stall(self) -> None:
        code, out = self.run_main("60", "--watchdog", "10", freeze=(20.0, 25.0))
        self.assert_only_stall(code, out)
        self.assertNotIn("watchdog=", out)

    def test_without_the_option_nothing_is_timed(self) -> None:
        self.run_main("10")
        self.signal.alarm.assert_not_called()

    def test_watchdog_is_off_by_default_and_bounded_below(self) -> None:
        self.assertEqual(run_oob_tx.parse([]).watchdog, 0.0)
        for bad in ("1", "2", "-5", "nan"):
            with self.assertRaises(SystemExit):
                run_oob_tx.parse(["--watchdog", bad])


class RunnerProcess(unittest.TestCase):
    """main() in a process of its own: real signals, a stand-in flowgraph.
    It starts as the unit starts it, with the stop signals blocked."""

    CODE = """
        import ctypes, sys, time
        def hang():  # as a driver does: in C, where no Python handler runs
            c, m = ctypes.CDLL(None), ctypes.create_string_buffer(256)
            c.pthread_mutex_init(m, None)
            c.pthread_mutex_lock(m)
            c.pthread_mutex_lock(m)
        def at(place):  # tell the test, then maybe stay there
            print(place, flush=True)
            if place == {hang!r}: hang()
        at("python up")
        if {when!r} == "python up": time.sleep(1)
        sys.path.insert(0, sys.argv[1])
        import run_oob_tx, signal, stop_signals
        run_oob_tx.ps.HAVE_GR = True
        run_oob_tx.OPEN_S = {open_s}
        run_oob_tx.TEARDOWN_S = 1
        class Catcher(stop_signals.Catcher):
            def __init__(self, limit_s):
                super().__init__(limit_s)
                at("catching")
                while {when!r} == "catching" and not self.by: time.sleep(0.01)
        run_oob_tx.stop_signals.Catcher = Catcher
        class Fake:
            t0 = 0
            def start(self):
                at("start")
                # return only after the signal has cut the time limit
                while {when!r} == "start" and signal.getitimer(signal.ITIMER_REAL)[0] > 1:
                    time.sleep(0.01)
                Fake.t0 = time.monotonic()
            def stop(self): at("stop")
            def wait(self): at("wait")
            def packets(self): return int((time.monotonic() - Fake.t0) * 1361.7 * {pace})
            def connects(self): return 0
            def underruns(self): return 0
            def log_line(self): return "fake"
        def build(a):
            at("build")
            return Fake(), Fake(), None
        run_oob_tx.build = build
        sys.exit(run_oob_tx.main(["--watchdog", "2.5"]))
        """

    def run_it(self, sig=None, when="", hang="", open_s=30, pace=1.0) -> tuple[int, str]:
        """Sends ``sig`` once the process says ``when`` ("ready" is what
        systemd hears). Sets ready and took_s."""
        with tempfile.TemporaryDirectory() as d, \
                socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
            path = os.path.join(d, "n")
            notify.bind(path)
            notify.settimeout(20)
            code = textwrap.dedent(self.CODE).format(
                hang=hang, open_s=open_s, pace=pace, when=when)
            p = subprocess.Popen([sys.executable, "-c", code, FG], text=True,
                                 env={**os.environ, "NOTIFY_SOCKET": path},
                                 preexec_fn=stop_signals.hold,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            out = ""
            try:
                if when == "ready":
                    self.assertEqual(notify.recv(64), b"READY=1")
                while when not in ("", "ready") and f"{when}\n" not in out:
                    line = p.stdout.readline()
                    self.assertTrue(line, f"ended before {when!r}: {out}")
                    out += line
                sent = time.monotonic()
                if sig is not None:
                    p.send_signal(sig)
                out += p.communicate(timeout=20)[0]
                self.took_s = time.monotonic() - sent
            finally:
                p.kill()
                p.wait()
            notify.setblocking(False)
            self.ready = when == "ready"
            with contextlib.suppress(BlockingIOError):
                self.ready = bool(notify.recv(64))
            return p.returncode, out

    def test_a_radio_that_hangs_while_opening_ends_the_process(self) -> None:
        # R208-Q3
        for place in ("build", "start"):
            code, _ = self.run_it(hang=place, open_s=1)
            self.assertEqual((code, self.ready), (-signal.SIGALRM, False), place)

    # R208-Q8: HUP, INT and TERM end the process at every point of the run
    SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)

    def test_a_signal_before_the_flowgraph_starts_ends_the_process(self) -> None:
        for sig in self.SIGNALS:
            code, out = self.run_it(sig, "python up")  # and still importing
            self.assertEqual((code, out), (-sig, "python up\n"), sig)
            code, out = self.run_it(sig, "build", hang="build")
            self.assertEqual((code, out), (-sig, "python up\nbuild\n"), sig)
            self.assertLess(self.took_s, 5)

    def test_after_a_signal_the_flowgraph_does_not_start(self) -> None:
        # R208-Q13: it came after the open and before the start
        for sig in self.SIGNALS:
            code, out = self.run_it(sig, "catching")
            self.assertEqual((code, out), (rv.EXIT[rv.FAIL], "python up\nbuild\ncatching\n"), sig)
            self.assertFalse(self.ready)

    def test_a_signal_while_the_flowgraph_starts(self) -> None:
        # Also when start() returns, which lifts the signal's own time limit,
        # and only the teardown blocks (R208-Q13).
        for sig in self.SIGNALS:
            for place in ("start", "stop", "wait"):
                code, _ = self.run_it(sig, "start", hang=place)
                self.assertEqual((code, self.ready), (-signal.SIGALRM, place != "start"), (sig, place))
                self.assertLess(self.took_s, 5)

    def test_hold_blocks_the_signals(self) -> None:
        # R208-Q13. A thread has a mask of its own, so this one stays as it was.
        with ThreadPoolExecutor(1) as thread:
            def mask(how, signals):
                return thread.submit(signal.pthread_sigmask, how, signals).result()
            mask(signal.SIG_UNBLOCK, self.SIGNALS)
            thread.submit(stop_signals.hold).result()
            self.assertLessEqual(set(self.SIGNALS), mask(signal.SIG_BLOCK, ()))

    def test_a_signal_stops_the_radio(self) -> None:
        # R208-Q2: HUP too. FAIL, because the endpoint never connected.
        for sig in self.SIGNALS:
            code, out = self.run_it(sig, "ready")
            self.assertEqual(code, rv.EXIT[rv.FAIL], sig)
            self.assertIn("stop\nwait\nRESULT: FAIL", out)

    def test_a_signal_ends_the_run_even_if_the_driver_never_returns(self) -> None:
        # R208-Q9; also after the watchdog gave up first
        for place in ("stop", "wait"):
            for pace, when in ((1.0, "ready"), (0.0, place)):
                code, _ = self.run_it(signal.SIGTERM, when, hang=place, pace=pace)
                self.assertEqual(code, -signal.SIGALRM, place)
                self.assertLess(self.took_s, 5)

    def test_the_watchdog_ends_the_run(self) -> None:
        self.assertEqual(self.run_it(pace=0.0)[0], rv.EXIT[rv.FAIL])
        self.assertEqual(self.run_it(pace=0.0, hang="wait")[0], -signal.SIGALRM)


if __name__ == "__main__":
    unittest.main()
