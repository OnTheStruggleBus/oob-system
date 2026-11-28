"""Keeps qpsk_oob_tx.grc and run_oob_tx.py in step (#36). Stdlib only.

The .grc is the GRC view of the flowgraph; run_oob_tx.py is the versioned
headless runner. Both must carry the same chain and defaults, and the .grc
must ship with only the software dummy load enabled (AGENTS.md §7: an RF
sink is enabled by hand at the bench, into a dummy load).
"""

from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FG = os.path.dirname(HERE)
sys.path.insert(0, FG)

import run_oob_tx  # noqa: E402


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

    def test_only_the_software_dummy_load_is_enabled(self) -> None:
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

    def test_default_sink_is_software(self) -> None:
        self.assertEqual(run_oob_tx.parse([]).sink, "null")


if __name__ == "__main__":
    unittest.main()
