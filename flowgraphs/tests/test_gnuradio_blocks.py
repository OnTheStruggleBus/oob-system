"""GNU Radio side of the flowgraph (#36, PR #91 QA-6). Skipped without GR 3.10.

The stdlib tests cover ``SeamPuller``; these run the GR blocks themselves:
``oob_coding_slot`` against the ``coding_placeholder`` helper it must match,
``oob_pull_source.work()`` against a fake endpoint, and ``run_oob_tx.build()``
(including the keep-blocks-referenced segfault fix) with the null sink. CI
runs them in the ``flowgraphs (gnuradio)`` job with Ubuntu's GNU Radio.

Run: ``python3 -m unittest discover -s flowgraphs/tests -v`` with a
``python3`` that imports ``gnuradio``.
"""

from __future__ import annotations

import os
import struct
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import oob_pull_source as ps  # noqa: E402
from test_oob_pull_source import PKT, Base, FakeEndpoint  # noqa: E402

if ps.HAVE_GR:
    from gnuradio import blocks, gr

    import run_oob_tx


@unittest.skipUnless(ps.HAVE_GR, "GNU Radio 3.10 not importable")
class CodingSlotBlock(unittest.TestCase):
    def run_slot(self, coded: int, packets: list[bytes]) -> bytes:
        tb = gr.top_block()
        src = blocks.vector_source_b(list(b"".join(packets)), False)
        slot = ps.oob_coding_slot(PKT, coded)
        sink = blocks.vector_sink_b()
        tb.connect(src, slot, sink)
        tb._keep = (src, slot, sink)
        tb.run()
        return bytes(sink.data())

    def test_block_matches_the_helper(self) -> None:
        pkts = [bytes((0x47, 0x01, 0x00, 0x10 | i)) + bytes([i]) * (PKT - 4) for i in range(16)]
        for coded in (188, 204, 1000):
            want = b"".join(ps.coding_placeholder(p, coded) for p in pkts)
            self.assertEqual(self.run_slot(coded, pkts), want, coded)


@unittest.skipUnless(ps.HAVE_GR, "GNU Radio 3.10 not importable")
class PullSourceBlock(Base):
    def test_work_emits_the_endpoint_packets_in_order(self) -> None:
        n, pulls = 4, 25
        self.ep = FakeEndpoint(self.sock, pacer_nulls=1)
        tb = gr.top_block()
        src = ps.oob_pull_source(socket_path=self.sock, n=n, reply_timeout_ms=100.0,
                                 log_every_s=3600.0)
        head = blocks.head(gr.sizeof_char, n * PKT * pulls)
        sink = blocks.vector_sink_b()
        tb.connect(src, head, sink)
        tb._keep = (src, head, sink)
        tb.run()
        out = bytes(sink.data())
        self.assertEqual(len(out), n * PKT * pulls)
        for k in range(pulls):
            chunk = out[k * n * PKT:(k + 1) * n * PKT]
            self.assertEqual(chunk[:PKT], ps.null_packet())  # the pacer's null
            self.assertEqual(struct.unpack("<I", chunk[PKT + 4:PKT + 8])[0], k + 1)
        self.assertEqual(src.underruns(), 0)

    def test_absent_endpoint_fills_with_nulls(self) -> None:
        n = 4
        tb = gr.top_block()
        src = ps.oob_pull_source(socket_path=self.sock, n=n, log_every_s=3600.0)
        head = blocks.head(gr.sizeof_char, n * PKT * 10)
        sink = blocks.vector_sink_b()
        tb.connect(src, head, sink)
        tb._keep = (src, head, sink)
        tb.run()
        self.assertEqual(bytes(sink.data()), ps.null_packet() * (n * 10))
        self.assertGreaterEqual(src.underruns(), 10)


@unittest.skipUnless(ps.HAVE_GR, "GNU Radio 3.10 not importable")
class RunnerBuild(Base):
    def test_null_sink_chain_runs_at_the_carrier_rate(self) -> None:
        self.ep = FakeEndpoint(self.sock, pacer_nulls=1)
        a = run_oob_tx.parse(["--socket", self.sock, "--log-every", "3600"])
        tb, src, _ = run_oob_tx.build(a)
        tb.start()
        t0 = time.monotonic()
        time.sleep(3.0)
        elapsed = time.monotonic() - t0
        tb.stop()
        tb.wait()
        rate = ps.packet_rate(a.symbol_rate, a.coded_packet_bytes)
        self.assertEqual(src.underruns(), 0)
        self.assertGreater(src.connects(), 0)
        # the throttle paces the chain: about elapsed x rate plus the lead
        self.assertGreater(src.packets(), 0.9 * elapsed * rate)
        self.assertLess(src.packets(), (elapsed + run_oob_tx.MAX_LEAD_S) * rate)


if __name__ == "__main__":
    unittest.main()
