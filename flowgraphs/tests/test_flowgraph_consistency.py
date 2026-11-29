"""Keeps qpsk_oob_tx.grc and run_oob_tx.py in step (#36). Stdlib only.

The .grc is the GRC view of the flowgraph; run_oob_tx.py is the versioned
headless runner. Both must carry the same chain and defaults, and the .grc
must ship with only the null sink (no RF) enabled (AGENTS.md §7: an RF
sink is enabled by hand at the bench, into a physical 75-ohm dummy load).
"""

from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FG = os.path.dirname(HERE)
sys.path.insert(0, FG)

import oob_pull_source as ps  # noqa: E402
import run_oob_tx  # noqa: E402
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


class ProgressGap(unittest.TestCase):
    """QA3-1: max_progress_gap is a pure function, tested without GR."""

    def test_healthy_200ms_spaced_no_stall(self) -> None:
        # 50 samples at ~200 ms with monotonically increasing counts.
        samples = [(i * 0.2, (i + 1) * 16) for i in range(50)]
        self.assertLess(run_oob_tx.max_progress_gap(samples), 0.3)

    def test_freeze_near_end_detected(self) -> None:
        # Healthy for 5 s, then a 3 s freeze, then one more sample.
        samples = [(i * 0.2, (i + 1) * 16) for i in range(25)]
        last_t = samples[-1][0]
        samples.append((last_t + 3.0, 25 * 16))  # count unchanged — freeze
        samples.append((last_t + 3.2, 26 * 16))   # progress resumes
        self.assertGreater(run_oob_tx.max_progress_gap(samples), 2.5)

    def test_tail_gap_counted(self) -> None:
        # Progress stops and measurement ends 2.5 s later.
        samples = [(0.0, 0), (0.2, 16), (0.4, 32)]
        samples.append((2.9, 32))  # count unchanged for 2.5 s tail
        self.assertGreater(run_oob_tx.max_progress_gap(samples), 2.0)

    def test_single_sample_returns_zero(self) -> None:
        self.assertEqual(run_oob_tx.max_progress_gap([(0.0, 0)]), 0.0)

    def test_empty_returns_zero(self) -> None:
        self.assertEqual(run_oob_tx.max_progress_gap([]), 0.0)


if __name__ == "__main__":
    unittest.main()
