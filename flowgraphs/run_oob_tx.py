#!/usr/bin/env python3
"""OOB TX flowgraph, headless: seam pull -> coding slot -> QPSK -> RRC -> sink.

The runnable twin of ``qpsk_oob_tx.grc`` (GNU Radio 3.10). Same chain,
same defaults; ``tests/test_flowgraph_consistency.py`` keeps the two in
step. (GRC generates ``qpsk_oob_tx.py`` from the ``.grc``; that output is
not versioned, this runner is.) The flowgraph is the clock master (ADR-002 decision 2): the sink's
sample clock drains the chain and the pull source asks the seam for ``n``
packets whenever there is room.

    seam  -> oob_pull_source (bytes, whole 188-byte packets)
          -> oob_coding_slot (O7 placeholder) -> packed_to_unpacked(2 bits, MSB first) -> chunks_to_symbols (QPSK)
          -> RRC interpolating FIR (sps) -> amplitude -> sink

Sinks (``--sink``):

``null``     throttle at the sample rate, then a null sink: no RF; the
             throttle stands in for the SDR clock. Default.
``file``     throttle, then complex64 IQ to ``--file`` (32 MB/s at sps 4).
``hackrf``   gr-soapy HackRF sink (in-tree in GR 3.10; needs SoapyHackRF).
``pluto``    gr-soapy PlutoSDR sink: ADALM-Pluto or LibreSDR (needs
             SoapyPlutoSDR). USB by default; a network-attached unit
             (LibreSDR over Ethernet) by ``--uri ip:<address>``. The Pluto
             needs the AD9364 range hack at every hunt carrier.
``uhd``      gr-uhd (``--device-args``, e.g. ``type=b200``): a radio the
             bench already has ("bring what you have", Marshal 2026-11-28),
             not one of the three F4-1 primary candidates.
``osmosdr``  gr-osmosdr, an alternative HackRF path (``--device-args``).
``iio``      gr-iio FMComms2 sink, an alternative Pluto/LibreSDR path
             (``--uri``, default ``ip:192.168.2.1``).

SoapySDR is the default RF path because it is plug and play across
radios (Marshal, 2026-11-28: "Let's keep SoapySDR to keep things plug and
play, it's a 'bring what you have' kind of project.").

**Frequency check (#228).** A driver can refuse or move a frequency without
an error, so the radio is asked which one it is on before anything is sent,
with its gain at 0, and once more right after the start. A wrong answer, or
none, ends the run as failed; nothing starts it again.

=================== ================================== =======================
``pluto``           the radio's own answer             also every 10 s of a run
``uhd``             what UHD worked out while tuning;  at the start only
                    later reads never ask the radio
``hackrf``          the driver repeats what it was     a warning: NOT confirmed
                    told
``osmosdr, iio``    not examined                       a warning: NOT confirmed
=================== ================================== =======================

It shows what the radio is set to, not that a clean carrier is there: look at
the instrument. Asking stops the samples until the answer comes, so a slow one
is a gap in the signal: over ``STALL_BOUND_S`` the run ends as ``FAIL``.

Do not transmit from the ``.grc``: it has no such check. Transmit only through
the host service (``docs/runbook/oob-tx-host-service.md``), which starts this
runner.

**Closed plant (AGENTS.md §7).** An RF sink opens only with
``--closed-plant``, the operator's statement that the TX port is into a
75-ohm dummy load or terminated loopback with the level log committed. Only
after a logged leakage sweep of that path may it be the closed, terminated
plant instead. Carriers outside 70-130 MHz are refused here and in the
``.grc``.

**Verdict.** ``RESULT: PASS`` only when the run lasted ``--duration``, the
pull source moved packets at the carrier rate (within tolerance of elapsed
x rate; the upper bound is proportional to duration at 200 ppm to cover
SDR clock drift over 24 h runs), the flowgraph showed continuous progress
(the longest stall gap stayed below the fixed 2 s bound), the endpoint
connected, and (unless ``--allow-underruns``) there were zero underruns;
stopped early is ``INCOMPLETE`` (exit 3). The ``RESULT`` line prints
``surplus_ppm``: packets moved vs expected, including the pull-to-RF lead
(about +0.6 s worth on short runs; the lead is recorded as open). SDR
driver underflows are not in the verdict (see
``run_verdict.py``): a bench run must capture and check the driver's own
log.

**Unattended runs.** ``--watchdog SECONDS`` (off by default; the host
service sets it) ends the run as ``FAIL`` when the sink falls that far
behind the carrier (stopped, or too slow to keep up: ``Watchdog``), or takes
packets faster than the carrier can air them. A dead radio shows up as one
or the other, depending on its SoapySDR driver, and without this an
open-ended run would sit on it for ever. It does not fire when the seam
endpoint goes away: the pull source null-fills and packets keep moving.
Opening the radio is bounded too, by ``OPEN_S``, and teardown by
``TEARDOWN_S``. Nothing starts the run again. HUP, INT and TERM end it at
any point (``stop_signals.py``).

**Hypothesized PHY.** Symbol rate and QPSK are documented (1.024 Msym/s,
2 bits/symbol). Gray mapping, no differential coding, RRC alpha 0.5
(chosen to fit the documented 1.5 MHz bandwidth) and the coding slot's
pass-through are placeholders until O7 (SCTE 55-1) or the oracle fallback.
"""

from __future__ import annotations

import argparse
import faulthandler
import math
import os
import signal
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import oob_pull_source as ps  # noqa: E402
import stop_signals  # noqa: E402
from run_verdict import EXIT, FAIL, RATE_FLOOR, RunFacts, result_line, verdict  # noqa: E402

# Defaults; mirrored in qpsk_oob_tx.grc (checked by the consistency test).
DEFAULTS = {
    "socket_path": "/run/oob/seam.sock",
    "n": 16,
    "reply_timeout_ms": 50,
    "buffer_ms": 200,
    "symbol_rate": 1.024e6,
    "sps": 4,
    "rrc_alpha": 0.5,
    "rrc_span_symbols": 11,
    "coded_packet_bytes": 188,
    "amplitude": 0.5,
    "freq_mhz": 104.2,
}

# The DCT2000 hunt table, box scroll order (docs/facts.yaml).
HUNT_TABLE_MHZ = (75.25, 104.20, 72.75, 92.25, 98.25, 107.75, 107.40, 110.25, 116.25, 103.75)
OOB_AGILE_MHZ = ps.OOB_AGILE_MHZ

# Gray-mapped QPSK, unit energy. Dibit (MSB first) -> point. Hypothesized.
QPSK_POINTS = (
    complex(1, 1) / math.sqrt(2),
    complex(-1, 1) / math.sqrt(2),
    complex(1, -1) / math.sqrt(2),
    complex(-1, -1) / math.sqrt(2),
)


def build(args):  # pragma: no cover - needs GNU Radio
    from gnuradio import blocks, digital, filter, gr
    from gnuradio.filter import firdes

    samp_rate = args.symbol_rate * args.sps
    stream_rate_bps = args.symbol_rate * 2 * ps.PACKET_SIZE_V1 / args.coded_packet_bytes

    tb = gr.top_block("qpsk_oob_tx")
    src = ps.oob_pull_source(
        socket_path=args.socket,
        n=args.n,
        reply_timeout_ms=args.reply_timeout_ms,
        packet_size=ps.PACKET_SIZE_V1,
        stream_rate_bps=stream_rate_bps,
        buffer_ms=args.buffer_ms,
        log_every_s=args.log_every,
    )
    coder = ps.oob_coding_slot(ps.PACKET_SIZE_V1, args.coded_packet_bytes)
    unpack = blocks.packed_to_unpacked_bb(2, gr.GR_MSB_FIRST)
    mapper = digital.chunks_to_symbols_bc(list(QPSK_POINTS), 1)
    taps = firdes.root_raised_cosine(
        args.sps, samp_rate, args.symbol_rate, args.rrc_alpha, args.rrc_span * args.sps + 1
    )
    rrc = filter.interp_fir_filter_ccf(args.sps, taps)
    amp = blocks.multiply_const_cc(args.amplitude)
    tb.connect(src, coder, unpack, mapper, rrc, amp)

    sinks, radio = make_sink(args, samp_rate, gr, blocks)
    tb.connect(amp, *sinks)
    # Python-implemented blocks (the pull source, the coding slot) must stay
    # referenced from Python for the flowgraph's life: if their wrappers are
    # collected when build() returns, the scheduler threads touch freed
    # objects and the process segfaults at start (seen on macOS, GR 3.10.12).
    tb._oob_blocks = (src, coder, unpack, mapper, rrc, amp, *sinks)
    return tb, src, radio


def make_sink(args, samp_rate, gr, blocks):
    """The sink's blocks, and its ``FrequencyCheck`` if the radio can answer."""
    freq = args.freq_mhz * 1e6
    if args.sink == "null":
        return (blocks.throttle(gr.sizeof_gr_complex, samp_rate, True, 0),
                blocks.null_sink(gr.sizeof_gr_complex)), None
    if args.sink == "file":
        return (blocks.throttle(gr.sizeof_gr_complex, samp_rate, True, 0),
                blocks.file_sink(gr.sizeof_gr_complex, args.file, False)), None
    if args.sink == "uhd":
        from gnuradio import uhd

        s = uhd.usrp_sink(args.device_args or "", uhd.stream_args(cpu_format="fc32", channels=[0]))
        return (s,), tune_uhd(s, args, samp_rate)
    if args.sink in ("hackrf", "pluto"):
        from gnuradio import soapy

        s = soapy.sink(soapy_device(args), "fc32", 1, args.device_args, "", [""], [""])
        if args.sink == "pluto":
            return (s,), tune_pluto(s, args, samp_rate)
        s.set_sample_rate(0, samp_rate)
        s.set_frequency(0, freq)
        s.set_bandwidth(0, 0)
        s.set_gain(0, "AMP", False)
        s.set_gain(0, "VGA", min(max(args.gain, 0.0), 47.0))
        warn_unconfirmed(args, "this radio's driver only repeats what it was told")
        return (s,), None
    if args.sink == "osmosdr":
        import osmosdr

        s = osmosdr.sink(args=args.device_args or "hackrf=0")
        s.set_sample_rate(samp_rate)
        s.set_center_freq(freq, 0)
        # HackRF via gr-osmosdr: set_gain() is the on/off 14 dB RF amp and
        # set_if_gain() the TX VGA, so --gain steps the VGA and the amp stays
        # off, as with --sink hackrf (QA-8).
        s.set_gain(0, 0)
        s.set_if_gain(min(max(args.gain, 0.0), 47.0), 0)
        s.set_bb_gain(0, 0)
        s.set_bandwidth(0, 0)
        warn_unconfirmed(args, "nobody has examined what this driver reports")
        return (s,), None
    if args.sink == "iio":
        from gnuradio import iio

        s = iio.fmcomms2_sink_fc32(args.uri or IIO_DEFAULT_URI, [True, True], 32768, False)
        s.set_len_tag_key("")
        s.set_bandwidth(int(2e6))
        s.set_frequency(int(freq))
        s.set_samplerate(int(samp_rate))
        s.set_attenuation(0, float(args.attenuation_db))
        s.set_filter_params("Auto", "", 0, 0)
        warn_unconfirmed(args, "nobody has examined what this driver reports")
        return (s,), None
    raise SystemExit(f"unknown sink {args.sink}")


# --- the frequency check (#228) ----------------------------------------------

#: Hz the radio's answer may differ from what it was told. The AD936x tunes in
#: steps under 1 Hz at our carriers and its driver reports in steps of 2 Hz, so
#: a right answer is about 2 Hz off at most. The closest two hunt carriers are
#: 350,000 Hz apart. The error of the radio's own clock is not in its answer.
FREQ_TOLERANCE_HZ = 10

#: Seconds one answer may take before the process is ended.
FREQ_READ_S = 10

#: Seconds between two questions during a run.
FREQ_EVERY_S = 10


def usable_frequency(reported: float) -> bool:
    """SoapyPlutoSDR returns 0 for a read that failed."""
    return math.isfinite(reported) and reported > 0


def right_frequency(asked_hz: float, reported: float) -> bool:
    return abs(reported - asked_hz) <= FREQ_TOLERANCE_HZ


class FrequencyCheck:
    """Asks the radio which frequency it is on. ``repeats`` says whether its
    answer is still a real one during a run."""

    def __init__(self, args, read, repeats: bool) -> None:
        self.asked_hz = round(args.freq_mhz * 1e6)
        self.repeats = repeats
        self.unanswered = False  # the last problem was a missing answer
        self.reported = 0.0
        self.took_s = 0.0  # how long the last answer took
        self._read = read

    def problem(self) -> str | None:
        """What is wrong with the radio's frequency, or None."""
        asked = f"asked {self.asked_hz} Hz"
        # gr-soapy holds the GIL while the driver waits for the radio, so
        # neither a Python thread nor the watchdog could end a read that hangs.
        # This can: it needs no GIL. Not SIGALRM, whose cancelling could undo
        # the time limit that a stop signal has just set (R208-Q9).
        faulthandler.dump_traceback_later(FREQ_READ_S, exit=True, file=2)
        t = time.monotonic()
        try:
            self.reported = float(self._read())
        except Exception as e:  # noqa: BLE001 - whatever the driver raises
            self.unanswered = True
            return f"{asked}, but the radio gave no frequency ({type(e).__name__}: {e})"
        finally:
            faulthandler.cancel_dump_traceback_later()
            self.took_s = time.monotonic() - t
        self.unanswered = not usable_frequency(self.reported)
        if self.unanswered:
            return f"{asked}, but the radio gave no frequency (it answered {self.reported:g})"
        if not right_frequency(self.asked_hz, self.reported):
            return f"{asked}, radio reports {self.reported:.0f} Hz"
        return None

    def warn_if_slow(self) -> None:
        """While the flowgraph runs, asking holds the GIL, so the pull source
        makes no packets. The verdict counts that gap (R233-Q1); say so now,
        not at the end of a 24 h run."""
        if self.took_s > STALL_BOUND_S:
            print(f"qpsk_oob_tx: WARNING: the radio took {self.took_s:.1f} s to answer the "
                  "frequency question, and the signal stopped meanwhile. The run goes on, but its "
                  "RESULT will be FAIL. If you need a PASS, stop it and start again",
                  file=sys.stderr, flush=True)

    def tune(self, set_frequency, hint: str = "") -> None:
        """Tune the radio and make sure it did, or end the program. Call it
        with the gain at 0 and everything else set: nothing is sent yet."""
        print(f"qpsk_oob_tx: asking the radio for its frequency; if no answer comes in "
              f"{FREQ_READ_S} s, this program ends itself (\"Timeout\")", file=sys.stderr, flush=True)
        try:
            set_frequency(float(self.asked_hz))
        except Exception as e:  # noqa: BLE001 - UHD: the oscillator did not lock
            why = f"asked {self.asked_hz} Hz, but the radio refused it ({type(e).__name__}: {e})"
        else:
            why = self.problem()
        if why:
            raise SystemExit(
                f"qpsk_oob_tx: frequency not right: {why}. The start is refused and nothing was "
                f"sent.{hint} The radio still has power and may give off a weak signal: keep the "
                "dummy load on, and cut the radio's power before you touch an RF connector.")
        print(f"qpsk_oob_tx: frequency confirmed: asked {self.asked_hz} Hz, radio reports "
              f"{self.reported:.0f} Hz" + ("" if self.repeats else " (checked at the start only)"),
              file=sys.stderr, flush=True)


def tune_pluto(s, args, samp_rate: float) -> FrequencyCheck:
    """SoapyPlutoSDR drops the radio's refusal of a frequency, but its
    read-back asks the radio."""
    s.set_gain(0, 0.0)  # the lowest: another program may have left more
    s.set_sample_rate(0, samp_rate)
    s.set_bandwidth(0, 2e6)
    radio = FrequencyCheck(args, lambda: s.get_frequency(0), repeats=True)
    radio.tune(lambda hz: s.set_frequency(0, hz),
               " Some radio firmware cannot tune below 325 MHz. To see what this radio allows: iio_attr -u "
               "<its address> -c ad9361-phy altvoltage1 frequency_available.")
    s.set_gain(0, min(max(args.gain, 0.0), 89.0))
    return radio


def tune_uhd(s, args, samp_rate: float) -> FrequencyCheck:
    """UHD raises an error if the oscillator does not lock, and moves a
    frequency outside the radio's range without one. Its read-back is the
    number it stored then, so it proves nothing later on."""
    s.set_gain(0, 0)
    s.set_samp_rate(samp_rate)
    s.set_antenna("TX/RX", 0)
    radio = FrequencyCheck(args, lambda: s.get_center_freq(0), repeats=False)
    radio.tune(lambda hz: s.set_center_freq(hz, 0))
    s.set_gain(args.gain, 0)
    return radio


def warn_unconfirmed(args, why: str) -> None:
    print(f"qpsk_oob_tx: WARNING: frequency NOT confirmed: {why}. Look for the carrier at "
          f"{args.freq_mhz} MHz on the instrument before you raise the gain or leave it alone.",
          file=sys.stderr, flush=True)


IIO_DEFAULT_URI = "ip:192.168.2.1"


def soapy_device(args) -> str:
    """The SoapySDR device string for ``--sink hackrf|pluto``. ``--uri``
    addresses a network-attached Pluto-family radio (LibreSDR over
    Ethernet, A-9); without it SoapyPlutoSDR finds a USB unit."""
    if args.sink == "hackrf":
        return "driver=hackrf"
    return "driver=plutosdr" + (f",uri={args.uri}" if args.uri else "")


def parse(argv=None):
    d = DEFAULTS
    ap = argparse.ArgumentParser(description="OOB TX flowgraph (seam pull, QPSK 1.024 Msym/s)")
    ap.add_argument("--socket", default=d["socket_path"])
    ap.add_argument("--n", type=int, default=d["n"])
    ap.add_argument("--reply-timeout-ms", type=float, default=d["reply_timeout_ms"])
    ap.add_argument("--buffer-ms", type=float, default=d["buffer_ms"])
    ap.add_argument("--symbol-rate", type=float, default=d["symbol_rate"])
    ap.add_argument("--sps", type=int, default=d["sps"])
    ap.add_argument("--rrc-alpha", type=float, default=d["rrc_alpha"])
    ap.add_argument("--rrc-span", type=int, default=d["rrc_span_symbols"],
                    help="RRC span in symbols (taps = span * sps + 1)")
    ap.add_argument("--coded-packet-bytes", type=int, default=d["coded_packet_bytes"],
                    help="airtime per packet in bytes; sets the packet rate until O7")
    ap.add_argument("--amplitude", type=float, default=d["amplitude"])
    ap.add_argument("--sink", choices=("null", "file", "uhd", "hackrf", "pluto", "osmosdr", "iio"), default="null")
    ap.add_argument("--file", default="oob_tx.cf32")
    ap.add_argument("--device-args", default="")
    ap.add_argument("--uri", default=None,
                    help="Pluto/LibreSDR address, e.g. ip:192.168.2.1 (pluto: optional, "
                         f"USB if unset; iio: default {IIO_DEFAULT_URI})")
    ap.add_argument("--freq-mhz", type=float, default=d["freq_mhz"])
    ap.add_argument("--gain", type=float, default=0.0,
                    help="TX gain (dB), starts at 0: UHD gain; HackRF VGA (hackrf, osmosdr; "
                         "the RF amp stays off); Pluto RF gain")
    ap.add_argument("--attenuation-db", type=float, default=60.0, help="iio TX attenuation")
    ap.add_argument("--closed-plant", action="store_true",
                    help="TX port is into a dummy load / terminated loopback, or into the "
                         "closed plant after a logged leakage sweep (required for RF)")
    ap.add_argument("--duration", type=float, default=0.0,
                    help="seconds; 0 = until Ctrl-C (open-ended: a signal ends it normally)")
    ap.add_argument("--allow-underruns", action="store_true",
                    help="absence or stall drill: underruns do not fail the run")
    ap.add_argument("--watchdog", type=float, default=0.0, metavar="SECONDS",
                    help="end the run (FAIL) when the sink is this far behind the carrier, or "
                         "takes packets faster than it airs them; also bounds opening the "
                         "radio; 0 = off")
    ap.add_argument("--log-every", type=float, default=10.0)
    a = ap.parse_args(argv)
    check(a)
    return a


def check(a) -> None:
    if a.sink not in ("null", "file") and not a.closed_plant:
        raise SystemExit(
            "qpsk_oob_tx: refusing an RF sink without --closed-plant "
            "(AGENTS.md §7: dummy load first, level log committed, leakage sweep, "
            "and only then the closed, terminated plant)"
        )
    try:
        ps.check_carrier_mhz(a.freq_mhz)
    except ValueError as e:
        raise SystemExit(f"qpsk_oob_tx: {e}") from None
    if a.coded_packet_bytes < ps.PACKET_SIZE_V1:
        raise SystemExit("qpsk_oob_tx: --coded-packet-bytes must be >= 188")
    if a.sps < 2:
        raise SystemExit("qpsk_oob_tx: --sps must be >= 2")
    if a.watchdog != 0 and not a.watchdog > STALL_BOUND_S:
        raise SystemExit(f"qpsk_oob_tx: --watchdog must be 0 (off) or over {STALL_BOUND_S:.0f} s")


def main(argv=None) -> int:
    a = parse(argv)
    if not ps.HAVE_GR:
        print("qpsk_oob_tx: GNU Radio 3.10 is not importable here", file=sys.stderr)
        return 2
    if round(a.freq_mhz, 2) not in HUNT_TABLE_MHZ:
        print(f"qpsk_oob_tx: note: {a.freq_mhz} MHz is not a hunt-table carrier", file=sys.stderr)
    rate = ps.packet_rate(a.symbol_rate, a.coded_packet_bytes)
    print(
        f"qpsk_oob_tx: sink={a.sink} freq={a.freq_mhz}MHz symbol_rate={a.symbol_rate:.0f} "
        f"sps={a.sps} samp_rate={a.symbol_rate * a.sps:.0f} packet_rate={rate:.2f}/s",
        file=sys.stderr, flush=True,
    )
    stop_signals.default()
    if a.watchdog > 0:
        # A driver can hang for ever opening a radio that still answers on
        # USB, where no Python handler runs. The default action of SIGALRM
        # ends the process even so.
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.alarm(OPEN_S)
    tb, src, radio = build(a)
    stop = stop_signals.Catcher(TEARDOWN_S if a.watchdog > 0 else 0)
    if stop.by:
        return EXIT[FAIL]
    tb.start()
    t0 = time.monotonic()
    fault, kind = radio.problem() if radio else None, "frequency"
    if a.watchdog > 0:
        signal.alarm(0)
    if not fault:
        notify_ready()
        if radio:
            radio.warn_if_slow()
    next_check, missed = t0 + FREQ_EVERY_S, False
    progress = ProgressTracker(t0)
    watchdog = Watchdog(a.watchdog, rate, a.n)
    while not fault and not stop.by and (a.duration <= 0 or time.monotonic() - t0 < a.duration):
        time.sleep(0.2)
        now, packets = time.monotonic(), src.packets()
        progress.sample(now, packets)
        if a.watchdog > 0:
            fault, kind = watchdog.sample(now - t0, packets), "watchdog"
        if radio and radio.repeats and not fault and now >= next_check:
            fault, kind = radio.problem(), "frequency"
            # One lost answer does not end the run; the second in a row does.
            # If the driver waited long for it, the verdict is FAIL even so.
            if fault and radio.unanswered and not missed:
                print(f"qpsk_oob_tx: frequency: {fault}; asking again in {FREQ_EVERY_S} s",
                      file=sys.stderr, flush=True)
                fault, missed = None, True
            else:
                missed = False
            if not fault:
                radio.warn_if_slow()
            next_check = time.monotonic() + FREQ_EVERY_S
    # The last sample is the measurement cutoff, before tb.stop(), so a
    # stall running into the end counts and teardown time does not.
    now = time.monotonic()
    elapsed = now - t0
    progress.sample(now, src.packets())
    if fault:
        if kind == "watchdog":
            more = ""
        elif radio.unanswered:
            # The driver ignores whether its "off" reached the radio (R233-Q2).
            more = (". The radio does not answer, so it may not get the order to turn off. TREAT IT "
                    "AS STILL TRANSMITTING: look at the instrument, or cut the radio's power")
        else:
            more = (". Another program may be using the radio. Turning the transmitter off; it stays "
                    "off until a person starts it. Look at the instrument")
        print(f"qpsk_oob_tx: {kind}: {fault}; ending the run{more}", file=sys.stderr, flush=True)
    if a.watchdog > 0:
        # A blocked driver can hang the teardown, or its own destructor at
        # exit. The default SIGALRM action ends the process even then; it
        # stays armed until the process is gone.
        signal.alarm(TEARDOWN_S)
    tb.stop()
    tb.wait()
    if stop.by:
        print(f"qpsk_oob_tx: stopped by {stop.by}", file=sys.stderr, flush=True)
    facts = runner_facts(a, elapsed, stop.by is not None, src.packets(),
                         src.connects(), src.underruns(), rate,
                         max_stall_s=progress.max_gap_s)
    if fault:
        facts.failures[kind] = 1
    v, reasons = verdict(facts)
    if fault:
        v = FAIL  # also when it cut a --duration short
    ppm_extra = f"surplus_ppm={facts.measured_ppm:+.1f}" if facts.measured_ppm != 0.0 else ""
    print(result_line(v, reasons, facts,
                      extra=f"unit=packets {ppm_extra} {src.log_line()}".strip()), flush=True)
    if a.sink not in ("null", "file"):
        print("qpsk_oob_tx: note: SDR driver underflows are not in this verdict; "
              "check the driver's log", flush=True)
    return EXIT[v]


def notify_ready() -> None:
    """Tell systemd the flowgraph is running (sd_notify READY=1); a no-op
    when nothing asked for it."""
    addr = os.environ.get("NOTIFY_SOCKET")
    if addr:
        if addr.startswith("@"):
            addr = "\0" + addr[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(b"READY=1", addr)


#: The chain may run this far ahead of airtime (pull-to-RF-port lead, about
#: 0.58-0.60 s measured with the null sink in the committed logs, plus
#: driver buffers) before the verdict calls the count impossible.
MAX_LEAD_S = 2.0

#: SDR clock tolerance for the upper-bound check: 200 ppm covers every
#: radio in the supported set (HackRF ~20 ppm crystal, Pluto ~25 ppm TCXO,
#: LibreSDR 0.5 ppm VCTCXO) with margin for temperature drift over a 24 h
#: soak.
RATE_PPM_TOLERANCE = 200

#: Fixed stall bound (seconds): a gap longer than this without packet
#: progress means the pull block or the sink has stalled.  Well above the
#: 200 ms poll interval and observed gaps (12–18 ms); a fault in the last
#: ~2 s could slip through — acceptable (fixes QA3-1).
STALL_BOUND_S = 2.0


#: Seconds a ``--watchdog`` run gets to tear down, after a fault or a
#: signal, before the process is ended without the driver's shutdown.
TEARDOWN_S = 10

#: Seconds ``--watchdog`` allows for opening the radio and starting the
#: flowgraph. Not measured on a radio yet; the drivers' own scans and
#: timeouts are a few seconds.
OPEN_S = 60


class ProgressTracker:
    """The stall watchdog: the longest time without packet progress.

    ``sample(t, count)`` takes a monotonic time and the cumulative packet
    count; ``max_gap_s`` is the longest interval seen with no change in the
    count, including one still open at the latest sample. It keeps three
    numbers, however long the run (24 h soaks, open-ended runs).
    """

    def __init__(self, start_t: float, start_count: int = 0) -> None:
        self._progress_t = start_t
        self._count = start_count
        self.max_gap_s = 0.0

    def sample(self, t: float, count: int) -> None:
        self.max_gap_s = max(self.max_gap_s, t - self._progress_t)
        if count != self._count:
            self._progress_t = t
            self._count = count


def max_packets(elapsed: float, rate: float, n: int) -> float:
    """The most packets the chain can have pulled after ``elapsed`` seconds."""
    return elapsed * rate * (1.0 + RATE_PPM_TOLERANCE * 1e-6) + MAX_LEAD_S * rate + n


class Watchdog:
    """``--watchdog``: says why the run must end, or None.

    A driver that blocks or errors on a lost radio stops the packets; one
    that drops samples on a failed write (SoapyPlutoSDR) lets them run far
    ahead of airtime.

    ``behind_s`` is how much airtime the sink owes against the verdict's
    floor (``RATE_FLOOR``, 98 % of the carrier rate), never below zero. A
    stopped sink owes about a second per second and one at 90 % a second
    every 12.5 s, so any lasting rate under the floor ends the run in the
    end. At the carrier rate the 2 % allowance pays the debt back. That is
    100 times the clock tolerance and buffering moves at most ``MAX_LEAD_S``,
    so jitter cannot add up over a long run.
    """

    def __init__(self, limit_s: float, rate: float, n: int) -> None:
        self.limit_s, self.rate, self.n = limit_s, rate, n
        self.behind_s = 0.0
        self._elapsed, self._packets = 0.0, 0

    def sample(self, elapsed: float, packets: int) -> str | None:
        owed = RATE_FLOOR * (elapsed - self._elapsed) - (packets - self._packets) / self.rate
        self.behind_s = max(0.0, self.behind_s + owed)
        self._elapsed, self._packets = elapsed, packets
        if self.behind_s >= self.limit_s:
            return f"the sink is {self.behind_s:.1f} s behind the carrier"
        limit = max_packets(elapsed, self.rate, self.n)
        if packets > limit:
            return f"the sink took {packets} packets, more than the {limit:.0f} the carrier can air"
        return None


def runner_facts(a, elapsed, interrupted, packets, connects, underruns, rate,
                 max_stall_s: float = 0.0) -> RunFacts:
    """The verdict inputs for one runner run (pure: unit-tested)."""
    expected = elapsed * rate
    max_items = max_packets(elapsed, rate, a.n)
    stall_bound = STALL_BOUND_S
    failures: dict[str, int] = {}
    if not a.allow_underruns:
        failures["puller_underruns"] = underruns
    if max_stall_s > stall_bound and elapsed > stall_bound:
        failures["stall_gap"] = int(max_stall_s * 1000)
    measured_ppm = ((packets / expected) - 1.0) * 1e6 if expected > 0 else 0.0
    return RunFacts(
        requested_s=a.duration,
        elapsed_s=elapsed,
        interrupted=interrupted,
        expected_items=expected,
        moved_items=packets,
        max_items=max_items,
        connected=connects > 0,
        failures=failures,
        measured_ppm=measured_ppm,
    )


if __name__ == "__main__":
    sys.exit(main())
