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

``null``     throttle at the sample rate, then a null sink. The software
             dummy load: the throttle stands in for the SDR clock. Default.
``file``     throttle, then complex64 IQ to ``--file`` (32 MB/s at sps 4).
``uhd``      gr-uhd (``--device-args``, e.g. ``type=b200``).
``hackrf``   gr-soapy HackRF sink (in-tree in GR 3.10; needs SoapyHackRF).
``pluto``    gr-soapy PlutoSDR sink: ADALM-Pluto or LibreSDR (needs
             SoapyPlutoSDR). The Pluto needs the AD9364 range hack at
             every hunt carrier.
``osmosdr``  gr-osmosdr, an alternative HackRF path (``--device-args``).
``iio``      gr-iio FMComms2 sink, an alternative Pluto path (``--uri``).

**Closed plant (AGENTS.md §7).** An RF sink opens only with
``--closed-plant``, the operator's statement that the TX port is into a
75-ohm dummy load or terminated loopback, and the level log is committed
before the plant is connected. Carriers outside 70-130 MHz are refused.

**Hypothesized PHY.** Symbol rate and QPSK are documented (1.024 Msym/s,
2 bits/symbol). Gray mapping, no differential coding, RRC alpha 0.5
(chosen to fit the documented 1.5 MHz bandwidth) and the coding slot's
pass-through are placeholders until O7 (SCTE 55-1) or the oracle fallback.
"""

from __future__ import annotations

import argparse
import math
import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import oob_pull_source as ps  # noqa: E402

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
HUNT_TABLE_MHZ = (75.25, 104.20, 72.75, 92.25, 98.25, 107.25, 107.40, 110.25, 116.25, 103.75)
OOB_AGILE_MHZ = (70.0, 130.0)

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

    sink = make_sink(args, samp_rate, gr, blocks)
    sinks = sink if isinstance(sink, tuple) else (sink,)
    tb.connect(amp, *sinks)
    # Python-implemented blocks (the pull source, the coding slot) must stay
    # referenced from Python for the flowgraph's life: if their wrappers are
    # collected when build() returns, the scheduler threads touch freed
    # objects and the process segfaults at start (seen on macOS, GR 3.10.12).
    tb._oob_blocks = (src, coder, unpack, mapper, rrc, amp, *sinks)
    return tb, src


def make_sink(args, samp_rate, gr, blocks):  # pragma: no cover - needs GNU Radio
    freq = args.freq_mhz * 1e6
    if args.sink == "null":
        return (blocks.throttle(gr.sizeof_gr_complex, samp_rate, True, 0),
                blocks.null_sink(gr.sizeof_gr_complex))
    if args.sink == "file":
        return (blocks.throttle(gr.sizeof_gr_complex, samp_rate, True, 0),
                blocks.file_sink(gr.sizeof_gr_complex, args.file, False))
    if args.sink == "uhd":
        from gnuradio import uhd

        s = uhd.usrp_sink(args.device_args or "", uhd.stream_args(cpu_format="fc32", channels=[0]))
        s.set_samp_rate(samp_rate)
        s.set_center_freq(freq, 0)
        s.set_gain(args.gain, 0)
        s.set_antenna("TX/RX", 0)
        return s
    if args.sink in ("hackrf", "pluto"):
        from gnuradio import soapy

        dev = "driver=hackrf" if args.sink == "hackrf" else "driver=plutosdr"
        s = soapy.sink(dev, "fc32", 1, args.device_args, "", [""], [""])
        s.set_sample_rate(0, samp_rate)
        s.set_frequency(0, freq)
        if args.sink == "hackrf":
            s.set_bandwidth(0, 0)
            s.set_gain(0, "AMP", False)
            s.set_gain(0, "VGA", min(max(args.gain, 0.0), 47.0))
        else:
            s.set_bandwidth(0, 2e6)
            s.set_gain(0, min(max(args.gain, 0.0), 89.0))
        return s
    if args.sink == "osmosdr":
        import osmosdr

        s = osmosdr.sink(args=args.device_args or "hackrf=0")
        s.set_sample_rate(samp_rate)
        s.set_center_freq(freq, 0)
        s.set_gain(args.gain, 0)
        s.set_if_gain(0, 0)
        s.set_bb_gain(0, 0)
        s.set_bandwidth(0, 0)
        return s
    if args.sink == "iio":
        from gnuradio import iio

        s = iio.fmcomms2_sink_fc32(args.uri, [True, True], 32768, False)
        s.set_len_tag_key("")
        s.set_bandwidth(int(2e6))
        s.set_frequency(int(freq))
        s.set_samplerate(int(samp_rate))
        s.set_attenuation(0, float(args.attenuation_db))
        s.set_filter_params("Auto", "", 0, 0)
        return s
    raise SystemExit(f"unknown sink {args.sink}")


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
    ap.add_argument("--uri", default="ip:192.168.2.1")
    ap.add_argument("--freq-mhz", type=float, default=d["freq_mhz"])
    ap.add_argument("--gain", type=float, default=0.0, help="TX gain (dB): uhd, osmosdr, HackRF VGA, Pluto RF gain; starts at 0")
    ap.add_argument("--attenuation-db", type=float, default=60.0, help="iio TX attenuation")
    ap.add_argument("--closed-plant", action="store_true",
                    help="TX port is into a dummy load / terminated loopback (required for RF)")
    ap.add_argument("--duration", type=float, default=0.0, help="seconds; 0 = until Ctrl-C")
    ap.add_argument("--log-every", type=float, default=10.0)
    a = ap.parse_args(argv)
    check(a)
    return a


def check(a) -> None:
    if a.sink not in ("null", "file") and not a.closed_plant:
        raise SystemExit(
            "qpsk_oob_tx: refusing an RF sink without --closed-plant "
            "(AGENTS.md §7: dummy load first, terminated coax, level log committed)"
        )
    lo, hi = OOB_AGILE_MHZ
    if not lo <= a.freq_mhz <= hi:
        raise SystemExit(f"qpsk_oob_tx: {a.freq_mhz} MHz is outside the OOB agile range {lo}-{hi} MHz")
    if a.coded_packet_bytes < ps.PACKET_SIZE_V1:
        raise SystemExit("qpsk_oob_tx: --coded-packet-bytes must be >= 188")
    if a.sps < 2:
        raise SystemExit("qpsk_oob_tx: --sps must be >= 2")


def main(argv=None) -> int:  # pragma: no cover - needs GNU Radio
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
    tb, src = build(a)
    stop = {"now": False}

    def on_signal(*_):
        stop["now"] = True

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)
    tb.start()
    t0 = time.monotonic()
    while not stop["now"] and (a.duration <= 0 or time.monotonic() - t0 < a.duration):
        time.sleep(0.2)
    tb.stop()
    tb.wait()
    ok = src.underruns() == 0
    print(f"RESULT: {'PASS (zero underruns)' if ok else 'FAIL'} {src.log_line()}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
