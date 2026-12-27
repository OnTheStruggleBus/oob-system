"""run_oob_tx.py asks the radio which frequency it is on (#228). Stdlib only:
a fake radio behind a fake GNU Radio, so main() runs as it is, from the
driver calls to the exit status. Nothing here can transmit.
"""

from __future__ import annotations

import contextlib
import ctypes
import io
import math
import os
import subprocess
import sys
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
FG = os.path.dirname(HERE)
sys.path.insert(0, FG)

import oob_pull_source as ps  # noqa: E402
import run_oob_tx  # noqa: E402
import run_verdict as rv  # noqa: E402

ASKED = 104_200_000
OLD = 2_450_000_000  # where SoapyPlutoSDR leaves the radio when it opens it


class Clock:
    """Stands in for the ``time`` module inside run_oob_tx."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.now += s
        assert self.now < 10_000, "a run that nothing ended"


class Radio:
    """The sink block. ``answer(set_hz, t)`` is what a read gives, ``t``
    seconds into the run (None before it); an exception is raised. ``events``
    also gets the flowgraph's start and stop."""

    def __init__(self, clock, answer, tuning_error=None) -> None:
        self.clock, self.answer, self.tuning_error = clock, answer, tuning_error
        self.events: list = []
        self.set_hz = float(OLD)
        self.t0 = self.t1 = None

    def _tune(self, hz: float) -> None:
        self.events.append("tune")
        if self.tuning_error:
            raise self.tuning_error
        self.set_hz = hz

    def _read(self) -> float:
        t = None if self.t0 is None else self.clock.monotonic() - self.t0
        self.events.append("read")
        got = self.answer(self.set_hz, t)
        if isinstance(got, Exception):
            raise got
        return got

    # gr-soapy
    def set_frequency(self, _ch, hz): self._tune(hz)
    def get_frequency(self, _ch): return self._read()
    def set_sample_rate(self, *_): self.events.append("rate")
    def set_bandwidth(self, *_): self.events.append("bandwidth")

    # gr-uhd
    def set_center_freq(self, hz, _ch): self._tune(hz)
    def get_center_freq(self, _ch): return self._read()
    def set_samp_rate(self, *_): self.events.append("rate")
    def set_antenna(self, *_): self.events.append("antenna")

    def set_gain(self, a, b, *rest):
        # (channel, dB) in gr-soapy, (dB, channel) in gr-uhd: channel is 0
        self.events.append(("gain", rest[0] if rest else a + b))

    # the top block
    def connect(self, *_): pass
    def wait(self): pass

    def start(self):
        self.events.append("start")
        self.t0 = self.clock.monotonic()

    def stop(self):
        self.events.append("stop")
        self.t1 = self.clock.monotonic()

    # the pull source
    def packets(self) -> int:
        end = self.clock.monotonic() if self.t1 is None else self.t1
        return int((end - self.t0) * ps.packet_rate(1.024e6, 188))

    def connects(self): return 1
    def underruns(self): return 0
    def log_line(self): return "fake"


@contextlib.contextmanager
def fake_gnuradio(radio: Radio):
    gr = mock.MagicMock()
    for make in (gr.soapy.sink, gr.uhd.usrp_sink, gr.gr.top_block):
        make.return_value = radio
    with mock.patch.dict(sys.modules, {"gnuradio": gr, "gnuradio.filter": gr.filter,
                                       "osmosdr": mock.MagicMock(), "gnuradio.iio": gr.iio}), \
            mock.patch.object(ps, "HAVE_GR", True), \
            mock.patch.object(ps, "oob_pull_source", lambda **_: radio, create=True), \
            mock.patch.object(ps, "oob_coding_slot", mock.Mock(), create=True), \
            mock.patch.object(run_oob_tx, "notify_ready", lambda: radio.events.append("READY")):
        yield


def right(hz, _t):
    return hz


class Main(unittest.TestCase):
    """What main() does with the radio's answers, on a fake clock."""

    def go(self, answer=right, sink="pluto", duration="60", **kw) -> tuple[int, list]:
        """Returns the exit status and the radio's events; ``said`` is all
        output."""
        clock = Clock()
        self.radio = radio = Radio(clock, answer, **kw)
        out = io.StringIO()
        with fake_gnuradio(radio), \
                mock.patch.object(run_oob_tx, "time", clock), \
                mock.patch.object(run_oob_tx, "signal"), \
                mock.patch.object(run_oob_tx, "stop_signals") as stop_signals, \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            stop_signals.Catcher.return_value.by = None
            rf = [] if sink in ("null", "file") else ["--closed-plant"]
            try:
                code = run_oob_tx.main(["--sink", sink, "--gain", "7", "--watchdog", "10",
                                        "--duration", duration, *rf])
            except SystemExit as e:  # what sys.exit() does with a message
                print(e.code, file=out)
                code = 1
        self.said = out.getvalue()
        return code, radio.events

    def assert_refused(self, *words: str, **kw) -> None:
        """Nothing sent, never reported as running, gain left at 0."""
        code, events = self.go(**kw)
        self.assertNotIn("start", events, self.said)
        self.assertNotIn("READY", events)
        self.assertEqual({e for e in events if e[0] == "gain"}, {("gain", 0)})
        self.assertEqual(code, 1)
        for w in (*words, "nothing was sent", "keep the dummy load on", "cut the radio's power"):
            self.assertIn(w, self.said)
        self.assertNotIn("confirmed", self.said)

    def assert_ended(self, kind: str, *words: str, **kw) -> None:
        """Ended with the driver's own shutdown, and failed. A radio that did
        not answer is never said to be off (R233-Q2)."""
        code, events = self.go(**kw)
        self.assertEqual((code, events[-1]), (rv.EXIT[rv.FAIL], "stop"), self.said)
        self.assertIn("RESULT: FAIL", self.said)
        self.assertIn(f"{kind}=1", self.said)
        silent = "gave no frequency" in words
        for w in (*words, "STILL TRANSMITTING" if silent else "Turning the transmitter off"):
            self.assertIn(w, self.said)
        self.assertEqual("Turning the transmitter off" in self.said, not silent)
        self.assertRegex(self.said, "[Ll]ook at the instrument")

    # at the start

    def test_a_right_frequency_runs(self) -> None:
        for off in (0, -2, 2, 10, -10):
            code, events = self.go(lambda hz, _t, off=off: hz + off)
            self.assertEqual(code, 0, self.said)
            self.assertIn(f"frequency confirmed: asked {ASKED} Hz, radio reports {ASKED + off} Hz\n",
                          self.said)
            # the gain goes up only once the frequency is known to be right
            self.assertEqual(events[:8], [("gain", 0), "rate", "bandwidth", "tune", "read",
                                          ("gain", 7), "start", "read"])
            self.assertEqual(events[8], "READY")

    def test_a_little_too_far_off_is_refused(self) -> None:
        for off in (11, -11, 350_000):
            self.assert_refused(f"radio reports {ASKED + off} Hz", answer=lambda hz, _t, off=off: hz + off)

    def test_a_refused_change_is_not_transmitted_on(self) -> None:
        self.assert_refused(f"asked {ASKED} Hz, radio reports {OLD} Hz", "325 MHz",
                            "altvoltage1 frequency_available", answer=lambda _hz, _t: OLD)

    def test_no_usable_answer_is_a_refusal(self) -> None:
        for bad in (0.0, -1.0, math.nan, math.inf, None, OSError("timed out")):
            self.assert_refused(f"asked {ASKED} Hz", "gave no frequency", answer=lambda _hz, _t, bad=bad: bad)
        self.assertIn("timed out", self.said)

    def test_wrong_right_after_the_start(self) -> None:
        for bad, words in ((OLD, f"radio reports {OLD} Hz"), (0.0, "gave no frequency")):
            self.assert_ended("frequency", words, answer=lambda hz, t, bad=bad: hz if t is None else bad)
            self.assertNotIn("READY", self.radio.events)
            self.assertEqual(self.radio.t1, self.radio.t0)  # at once

    # during a run

    def test_a_change_during_the_run_ends_it(self) -> None:
        self.assert_ended("frequency", f"asked {ASKED} Hz, radio reports {OLD} Hz",
                          answer=lambda hz, t: OLD if (t or 0) > 31 else hz, duration="0")
        self.assertLess(self.radio.t1 - self.radio.t0, 31 + run_oob_tx.FREQ_EVERY_S + 1)
        self.assertNotIn("watchdog=", self.said)

    def test_it_is_asked_every_ten_seconds(self) -> None:
        self.assertEqual(run_oob_tx.FREQ_EVERY_S, 10)
        _, events = self.go(duration="600")
        self.assertAlmostEqual(events.count("read"), 60, delta=3)

    def test_one_missed_answer_is_forgiven(self) -> None:
        # twice, but never two in a row
        code, _ = self.go(lambda hz, t: 0.0 if 15 < (t or 0) < 25 or 35 < (t or 0) < 45 else hz)
        self.assertEqual(code, 0, self.said)
        self.assertEqual(self.said.count("asking again in 10 s"), 2)

    def test_a_slow_answer_is_said_at_once_and_fails_the_run(self) -> None:
        # R233-Q1: libiio waits 5 s for a lost answer, and no packets are
        # made meanwhile.
        for slow, answer in ((5, 0.0), (2.5, float(ASKED))):
            def late(hz, t, slow=slow, answer=answer):
                if t is None or not 15 < t < 25:
                    return hz
                self.radio.clock.sleep(slow)
                return answer
            code, _ = self.go(late)
            self.assertEqual(code, rv.EXIT[rv.FAIL], self.said)
            self.assertGreaterEqual(self.radio.t1 - self.radio.t0, 60)  # it went on
            self.assertEqual(self.said.count("RESULT will be FAIL"), 1)
            said, result = self.said.split("RESULT: FAIL")
            self.assertIn(f"took {slow:.1f} s to answer", said)
            self.assertIn("stall_gap=", result)
            self.assertNotIn("frequency=1", result)

    def test_an_answer_within_the_stall_bound_costs_nothing(self) -> None:
        def answer(hz, t):
            if t:
                self.radio.clock.sleep(1.5)
            return hz
        code, _ = self.go(answer)
        self.assertEqual(code, 0, self.said)
        self.assertNotIn("WARNING", self.said)

    def test_two_missed_answers_in_a_row_end_it(self) -> None:
        for bad in (0.0, OSError("timed out")):
            self.assert_ended("frequency", "gave no frequency",
                              answer=lambda hz, t, bad=bad: bad if (t or 0) > 15 else hz, duration="0")
            self.assertLess(self.radio.t1 - self.radio.t0, 15 + 2 * 11)

    # UHD: the answer is real at the start only

    def test_uhd_is_asked_before_and_after_the_start_only(self) -> None:
        code, events = self.go(sink="uhd", duration="600")
        self.assertEqual(code, 0, self.said)
        self.assertEqual(events, [("gain", 0), "rate", "antenna", "tune", "read", ("gain", 7),
                                  "start", "read", "READY", "stop"])
        self.assertIn(f"radio reports {ASKED} Hz (checked at the start only)", self.said)

    def test_uhd_moved_the_frequency(self) -> None:
        self.assert_refused("radio reports 325000000 Hz", sink="uhd", answer=lambda _hz, _t: 325e6)
        self.assertNotIn("iio_attr", self.said)

    def test_uhd_could_not_tune(self) -> None:
        self.assert_refused("the radio refused it", "PLL not locked", sink="uhd",
                            tuning_error=RuntimeError("PLL not locked"))

    # radios that cannot answer, and none at all

    def test_a_radio_that_cannot_answer_runs_with_a_warning(self) -> None:
        for sink in ("hackrf", "osmosdr", "iio"):
            code, events = self.go(sink=sink)
            self.assertEqual((code, events.count("read")), (0, 0), self.said)
            self.assertIn("READY", events)
            self.assertIn("WARNING: frequency NOT confirmed", self.said)
            self.assertIn("104.2 MHz on the instrument before you raise the gain", self.said)
            self.assertNotIn("frequency confirmed", self.said)

    def test_no_radio_no_question(self) -> None:
        for sink in ("null", "file"):
            code, events = self.go(sink=sink)
            self.assertEqual((code, events), (0, ["start", "READY", "stop"]))
            self.assertNotIn("frequency", self.said)


def real_run(sink: str, hang_at: int, limit_s: float) -> None:  # pragma: no cover - own process
    """A radio that never answers the question number ``hang_at`` (1 is before
    the start, 2 right after it, 0 is never). It hangs as gr-soapy does: in C,
    with the GIL held."""
    asked = 0

    def hang() -> None:
        c, m = ctypes.PyDLL(None), ctypes.create_string_buffer(256)
        c.pthread_mutex_init(m, None)
        c.pthread_mutex_lock(m)
        c.pthread_mutex_lock(m)

    def answer(hz, _t):
        nonlocal asked
        asked += 1
        if asked == hang_at:
            print("asked", flush=True)
            hang()
        return hz

    run_oob_tx.FREQ_READ_S, run_oob_tx.FREQ_EVERY_S = limit_s, 0.3
    radio = Radio(time, answer)
    radio.events = mock.Mock(append=lambda e: print(e, flush=True))
    with fake_gnuradio(radio):
        sys.exit(run_oob_tx.main(["--sink", sink, "--closed-plant", "--watchdog", "3",
                                  "--duration", "2"]))


class TimeLimit(unittest.TestCase):
    """The limit on one answer, in a process of its own."""

    def run_it(self, *args) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-c",
                               f"import test_frequency_check as t; t.real_run{args!r}"],
                              cwd=HERE, capture_output=True, text=True, timeout=20)

    def test_a_healthy_run_outlives_the_limit(self) -> None:
        # R233-Q4: a UHD radio is not asked again, so nothing but the answer
        # itself can lift the limit.
        p = self.run_it("uhd", 0, 1)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("RESULT: PASS", p.stdout)
        self.assertNotIn("Timeout (", p.stderr)

    def test_a_read_that_never_returns_ends_the_process(self) -> None:
        for hang_at in (1, 3):
            p = self.run_it("pluto", hang_at, 1)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertEqual(p.stdout.splitlines()[-1], "asked", p.stdout)
            self.assertEqual("READY" in p.stdout, hang_at == 3)
            self.assertIn("asking the radio for its frequency; if no answer", p.stderr)
            self.assertIn("Timeout (0:00:01)!", p.stderr)
            self.assertIn("in problem", p.stderr)


if __name__ == "__main__":
    unittest.main()
