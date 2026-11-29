"""Tests for the seam pull block's protocol core (#36). Stdlib only.

Run: ``python3 -m unittest discover -s flowgraphs/tests -v``

A fake endpoint written here speaks seam protocol v1, so the block's
failure paths (timeout + late reply, multi-second stall, absence + reconnect, refusal,
counter reporting) are exercised without Rust or GNU Radio. Set
``OOB_SEAM_SERVE`` to a built ``seam_serve`` example binary to also run a
short loopback against the real Rust endpoint.
"""

from __future__ import annotations

import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import oob_pull_source as ps  # noqa: E402

N = 4
PKT = ps.PACKET_SIZE_V1


def payload_packet(seq: int, i: int) -> bytes:
    # PID 0x0100, CC = i, payload tagged with the seq
    return bytes((0x47, 0x01, 0x00, 0x10 | (i & 0x0F))) + struct.pack("<I", seq) + b"\x00" * (PKT - 8)


class FakeEndpoint:
    """A single-connection seam v1 endpoint with scripted misbehaviour."""

    def __init__(self, path: str, delay_for_seq: dict[int, float] | None = None,
                 refuse: bool = False, pacer_nulls: int = 1):
        self.path = path
        self.delay_for_seq = delay_for_seq or {}
        self.refuse = refuse
        self.pacer_nulls = pacer_nulls
        self.requests: list[tuple] = []
        self._stop = threading.Event()
        self._srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._srv.bind(path)
        self._srv.listen(1)
        self._srv.settimeout(0.1)
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._srv.accept()
            except (socket.timeout, OSError):
                continue
            with conn:
                conn.settimeout(0.1)
                buf = b""
                while not self._stop.is_set():
                    try:
                        chunk = conn.recv(4096)
                    except socket.timeout:
                        continue
                    except OSError:
                        break
                    if not chunk:
                        break
                    buf += chunk
                    while len(buf) >= ps.REQUEST_LEN:
                        req, buf = buf[: ps.REQUEST_LEN], buf[ps.REQUEST_LEN :]
                        f = struct.unpack("<4sHHIHHII", req)
                        self.requests.append(f)
                        _, _, _, seq, n, _, _, _ = f
                        if self.refuse:
                            hdr = struct.pack("<4sHHIHH", b"OOBR", 1, 1, seq, n, 0)
                            conn.sendall(hdr)
                            return self._close_quietly(conn)
                        d = self.delay_for_seq.get(seq)
                        if d:
                            time.sleep(d)
                        hdr = struct.pack("<4sHHIHH", b"OOBR", 1, 0, seq, n, self.pacer_nulls)
                        body = b"".join(
                            ps.null_packet() if i < self.pacer_nulls else payload_packet(seq, i)
                            for i in range(n)
                        )
                        try:
                            conn.sendall(hdr + body)
                        except OSError:
                            break

    @staticmethod
    def _close_quietly(conn: socket.socket) -> None:
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def close(self) -> None:
        self._stop.set()
        self._t.join(timeout=2)
        self._srv.close()
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass


class Base(unittest.TestCase):
    def setUp(self) -> None:
        # AF_UNIX paths are short (104 bytes on macOS): keep the dir short.
        self._dir = tempfile.mkdtemp(prefix="oobs", dir="/tmp" if os.path.isdir("/tmp") else None)
        self.sock = os.path.join(self._dir, "s")
        self.ep: FakeEndpoint | None = None

    def tearDown(self) -> None:
        if self.ep:
            self.ep.close()
        try:
            os.rmdir(self._dir)
        except OSError:
            pass

    def puller(self, **kw) -> ps.SeamPuller:
        kw.setdefault("reply_timeout_s", 0.1)
        kw.setdefault("reconnect_interval_s", 0.2)
        return ps.SeamPuller(self.sock, n=N, **kw)


class Proto(unittest.TestCase):
    def test_request_layout(self) -> None:
        b = ps.encode_request(0x01020304, 16, 188, 7, 112)
        self.assertEqual(len(b), 24)
        self.assertEqual(b[:4], b"OOBP")
        self.assertEqual(b[4:6], b"\x01\x00")  # version 1, LE
        self.assertEqual(b[6:8], b"\x00\x00")  # flags reserved
        self.assertEqual(b[8:12], b"\x04\x03\x02\x01")
        self.assertEqual(b[12:14], (16).to_bytes(2, "little"))
        self.assertEqual(b[14:16], (188).to_bytes(2, "little"))
        self.assertEqual(b[16:20], (7).to_bytes(4, "little"))
        self.assertEqual(b[20:24], (112).to_bytes(4, "little"))

    def test_counters_wrap_as_u32(self) -> None:
        b = ps.encode_request(2**32 + 5, 1, 188, 2**32 + 1, 2**33 + 2)
        self.assertEqual(struct.unpack("<I", b[8:12])[0], 5)
        self.assertEqual(struct.unpack("<I", b[16:20])[0], 1)
        self.assertEqual(struct.unpack("<I", b[20:24])[0], 2)

    def test_header_rejections(self) -> None:
        ok = struct.pack("<4sHHIHH", b"OOBR", 1, 0, 9, 4, 2)
        self.assertEqual(ps.decode_response_header(ok), ps.ResponseHeader(0, 9, 4, 2))
        for bad in (
            struct.pack("<4sHHIHH", b"OOBX", 1, 0, 9, 4, 2),
            struct.pack("<4sHHIHH", b"OOBR", 2, 0, 9, 4, 2),
            struct.pack("<4sHHIHH", b"OOBR", 1, 7, 9, 4, 2),
            struct.pack("<4sHHIHH", b"OOBR", 1, 0, 9, 4, 5),
            ok[:15],
        ):
            with self.assertRaises(ps.ProtoError):
                ps.decode_response_header(bad)

    def test_null_packet(self) -> None:
        p = ps.null_packet()
        self.assertEqual(len(p), 188)
        self.assertEqual(p[:4], b"\x47\x1f\xff\x10")
        self.assertEqual(((p[1] & 0x1F) << 8) | p[2], ps.NULL_PID)

    def test_v1_refuses_other_packet_sizes(self) -> None:
        with self.assertRaises(ValueError):
            ps.SeamPuller("/nonexistent", n=1, packet_size=204)
        with self.assertRaises(ValueError):
            ps.SeamPuller("/nonexistent", n=0)

    def test_coding_placeholder_and_rate(self) -> None:
        pkt = ps.null_packet()
        self.assertEqual(ps.coding_placeholder(pkt, 188), pkt)
        coded = ps.coding_placeholder(pkt, 204)
        self.assertEqual(len(coded), 204)
        self.assertEqual(coded[188:], bytes(16))
        # 1.024 Msym/s QPSK = 2.048 Mb/s; uncoded 188-byte packets
        self.assertAlmostEqual(ps.packet_rate(1.024e6, 188), 2.048e6 / 1504)
        with self.assertRaises(ValueError):
            ps.coding_placeholder(pkt, 100)


class Behaviour(Base):
    def test_nominal_exactly_n_and_seq_echo(self) -> None:
        self.ep = FakeEndpoint(self.sock)
        p = self.puller()
        for k in range(1, 501):
            chunk = p.pull()
            self.assertEqual(len(chunk), N * PKT)
            self.assertEqual(p.last_delivery, ps.SERVED)
            # the payload packet carries the seq it answered
            self.assertEqual(struct.unpack("<I", chunk[PKT + 4 : PKT + 8])[0], k)
            for off in range(0, len(chunk), PKT):
                self.assertEqual(chunk[off], 0x47)
        self.assertEqual(p.underruns, 0)
        self.assertEqual(p.puller_nulls, 0)
        self.assertEqual(p.pacer_nulls, 500)
        self.assertEqual(p.packets, 500 * N)
        self.assertAlmostEqual(p.null_ratio(), 0.25)
        p.close()

    def test_timeout_then_late_reply_is_aired(self) -> None:
        # QA-2: the late reply is not thrown away; no second request is
        # sent while it is outstanding.
        self.ep = FakeEndpoint(self.sock, delay_for_seq={3: 0.25})
        p = self.puller(reply_timeout_s=0.1)
        p.pull(); p.pull()
        t0 = time.monotonic()
        chunk = p.pull()  # seq 3: endpoint sleeps past the timeout
        self.assertLess(time.monotonic() - t0, 0.2)
        self.assertEqual(p.last_delivery, ps.TIMEOUT)
        self.assertEqual(chunk, ps.null_packet() * N)
        self.assertEqual((p.underruns, p.puller_nulls), (1, N))
        time.sleep(0.3)  # the late reply lands
        chunk = p.pull()
        self.assertEqual(p.last_delivery, ps.LATE)
        self.assertEqual(struct.unpack("<I", chunk[PKT + 4 : PKT + 8])[0], 3)
        self.assertEqual((p.late_served, p.stale_discarded), (1, 0))
        chunk = p.pull()  # a fresh request, seq 4
        self.assertEqual(p.last_delivery, ps.SERVED)
        self.assertEqual(struct.unpack("<I", chunk[PKT + 4 : PKT + 8])[0], 4)
        self.assertEqual(p.underruns, 1)
        self.assertEqual([r[3] for r in self.ep.requests], [1, 2, 3, 4])
        p.close()

    def test_multi_second_stall_never_starves(self) -> None:
        # QA-1: a connected endpoint that stops answering for 2 s. Only the
        # pull that sent the request may wait (one reply timeout); every
        # other pull returns at once, and exactly one request is sent.
        stall = 2.0
        self.ep = FakeEndpoint(self.sock, delay_for_seq={3: stall})
        p = self.puller(reply_timeout_s=0.05)
        p.pull(); p.pull()
        durations: list[float] = []
        kinds: list[str] = []
        t_start = time.monotonic()
        while time.monotonic() - t_start < stall - 0.3:
            t0 = time.monotonic()
            p.pull()
            durations.append(time.monotonic() - t0)
            kinds.append(p.last_delivery)
            time.sleep(0.002)
        self.assertEqual(kinds[0], ps.TIMEOUT)
        self.assertTrue(set(kinds[1:]) == {ps.STALLED}, set(kinds))
        self.assertLess(max(durations), 0.05 + 0.04)  # only the first waits
        self.assertLess(sum(durations[1:]), 0.25)  # the rest do not wait
        self.assertEqual(len(self.ep.requests), 3)  # nothing new was sent
        # recovery: the stalled reply is aired, then normal service
        deadline = time.monotonic() + stall + 1.0
        while p.last_delivery != ps.LATE and time.monotonic() < deadline:
            p.pull()
            time.sleep(0.01)
        self.assertEqual(p.last_delivery, ps.LATE)
        time.sleep(0.1)
        self.assertEqual(len(self.ep.requests), 3)  # nothing was queued behind it
        p.pull()
        self.assertEqual(p.last_delivery, ps.SERVED)
        self.assertEqual((p.stale_discarded, p.stall_drops), (0, 0))
        self.assertEqual(p.underruns, 1 + p.stalls)
        p.close()

    def test_stall_past_bound_drops_and_reconnects(self) -> None:
        self.ep = FakeEndpoint(self.sock, delay_for_seq={2: 1.0})
        p = self.puller(reply_timeout_s=0.05, stall_drop_s=0.3, reconnect_interval_s=10.0)
        p.pull()
        t0 = time.monotonic()
        while p.last_delivery != ps.DROPPED and time.monotonic() - t0 < 1.0:
            p.pull()
            time.sleep(0.01)
        self.assertEqual(p.last_delivery, ps.DROPPED)
        self.assertEqual(p.stall_drops, 1)
        self.assertGreaterEqual(time.monotonic() - t0, 0.3)
        self.assertFalse(p.connected)
        self.assertEqual(len(p.pull()), N * PKT)
        self.assertEqual(p.last_delivery, ps.ABSENT)  # reconnect is rate-limited
        p.close()

    def test_stall_drop_bound_validated(self) -> None:
        with self.assertRaises(ValueError):
            ps.SeamPuller("/nonexistent", n=1, reply_timeout_s=0.1, stall_drop_s=0.05)

    def test_counters_ride_in_every_request(self) -> None:
        self.ep = FakeEndpoint(self.sock, delay_for_seq={2: 0.25})
        p = self.puller(reply_timeout_s=0.1)
        p.pull(); p.pull()  # seq 2 times out
        time.sleep(0.3)
        p.pull()  # seq 2's late reply
        p.pull()  # seq 3
        time.sleep(0.05)
        reqs = {r[3]: r for r in self.ep.requests}
        self.assertEqual(reqs[1][6:], (0, 0))
        self.assertEqual(reqs[2][6:], (0, 0))
        self.assertEqual(reqs[3][6:], (1, N))  # puller_underruns, puller_nulls
        for r in self.ep.requests:
            self.assertEqual(r[:3], (b"OOBP", 1, 0))
            self.assertEqual(r[4:6], (N, 188))
        p.close()

    def test_absence_then_endpoint_appears(self) -> None:
        p = self.puller(reconnect_interval_s=0.2)
        for _ in range(5):
            self.assertEqual(p.pull(), ps.null_packet() * N)
            self.assertEqual(p.last_delivery, ps.ABSENT)
        self.assertEqual(p.underruns, 5)
        self.ep = FakeEndpoint(self.sock)
        deadline = time.monotonic() + 2.0
        while p.last_delivery != ps.SERVED and time.monotonic() < deadline:
            p.pull()
            time.sleep(0.02)
        self.assertEqual(p.last_delivery, ps.SERVED)
        before = p.underruns
        for _ in range(20):
            p.pull()
        self.assertEqual(p.underruns, before)  # underruns only during absence
        self.assertEqual(p.connects, 1)
        p.close()

    def test_absent_pull_never_blocks(self) -> None:
        p = self.puller(reconnect_interval_s=10.0)
        t0 = time.monotonic()
        for _ in range(200):
            p.pull()
        self.assertLess(time.monotonic() - t0, 0.5)

    def test_endpoint_dies_mid_stream(self) -> None:
        self.ep = FakeEndpoint(self.sock)
        p = self.puller()
        for _ in range(10):
            p.pull()
        self.ep.close()
        self.ep = None
        kinds = set()
        for _ in range(5):
            self.assertEqual(len(p.pull()), N * PKT)
            kinds.add(p.last_delivery)
        self.assertTrue(kinds <= {ps.DROPPED, ps.ABSENT, ps.TIMEOUT})
        self.assertFalse(p.connected)
        self.assertGreaterEqual(p.underruns, 5)

    def test_refusal_is_absence(self) -> None:
        self.ep = FakeEndpoint(self.sock, refuse=True)
        p = self.puller()
        self.assertEqual(p.pull(), ps.null_packet() * N)
        self.assertEqual(p.last_delivery, ps.DROPPED)
        self.assertFalse(p.connected)
        self.assertEqual(p.underruns, 1)
        p.close()


class LoopbackVerdict(Base):
    """QA-3: seam_loopback.py prints PASS only for a run that happened."""

    LOOP = os.path.join(os.path.dirname(HERE), "seam_loopback.py")

    def run_loop(self, *args: str, interrupt_after: float | None = None,
                 sig: int = 2) -> tuple[int, str]:
        cmd = [sys.executable, self.LOOP, "--socket", self.sock, "--log-every", "60s", *args]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if interrupt_after is not None:
            time.sleep(interrupt_after)
            proc.send_signal(sig)
        out, _ = proc.communicate(timeout=60)
        return proc.returncode, out

    def test_full_short_run_passes(self) -> None:
        self.ep = FakeEndpoint(self.sock, pacer_nulls=0)
        code, out = self.run_loop("--duration", "3s")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"RESULT: PASS elapsed=3\.\ds requested=3\.0s expected=\d+ moved=\d+")

    def test_sigint_early_is_incomplete(self) -> None:
        self.ep = FakeEndpoint(self.sock, pacer_nulls=0)
        code, out = self.run_loop("--duration", "24h", interrupt_after=2.0)
        self.assertEqual(code, 3, out)
        self.assertIn("RESULT: INCOMPLETE", out)
        self.assertNotIn("RESULT: PASS", out)

    def test_sigterm_early_is_incomplete(self) -> None:
        self.ep = FakeEndpoint(self.sock, pacer_nulls=0)
        code, out = self.run_loop("--duration", "24h", interrupt_after=2.0, sig=15)
        self.assertEqual(code, 3, out)
        self.assertIn("RESULT: INCOMPLETE", out)

    def test_never_connected_fails_unless_absent_run(self) -> None:
        code, out = self.run_loop("--duration", "2s", "--allow-underruns")
        self.assertEqual(code, 1, out)
        self.assertIn("never connected", out)
        code, out = self.run_loop("--duration", "2s", "--allow-absent")
        self.assertEqual(code, 0, out)

    def test_dead_producer_thread_fails(self) -> None:
        # QA-3: an exception killing the producer must not read as PASS.
        import io
        from contextlib import redirect_stdout

        sys.path.insert(0, os.path.dirname(HERE))
        import seam_loopback

        class Broken(ps.SeamPuller):
            def pull(self) -> bytes:
                raise RuntimeError("injected")

        self.ep = FakeEndpoint(self.sock, pacer_nulls=0)
        real = seam_loopback.SeamPuller
        seam_loopback.SeamPuller = Broken
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                code = seam_loopback.main(["--socket", self.sock, "--duration", "2s",
                                           "--log-every", "60s"])
        finally:
            seam_loopback.SeamPuller = real
        out = buf.getvalue()
        self.assertEqual(code, 1, out)
        self.assertIn("worker thread 'producer' died", out)


@unittest.skipUnless(os.environ.get("OOB_SEAM_SERVE"), "set OOB_SEAM_SERVE to a seam_serve binary")
class AgainstRustEndpoint(Base):
    def test_short_loopback_zero_underruns(self) -> None:
        serve = subprocess.Popen(
            [os.environ["OOB_SEAM_SERVE"], "--socket", self.sock, "--fill", "0.4",
             "--log-every", "60s", "--duration", "20s"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            loop = os.path.join(os.path.dirname(HERE), "seam_loopback.py")
            for _ in range(50):
                if os.path.exists(self.sock):
                    break
                time.sleep(0.05)
            r = subprocess.run(
                [sys.executable, loop, "--socket", self.sock, "--duration", "10s",
                 "--log-every", "5s"],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("RESULT: PASS", r.stdout)
        finally:
            serve.terminate()
            serve.wait(timeout=5)
            try:
                os.unlink(self.sock)
            except FileNotFoundError:
                pass


if __name__ == "__main__":
    unittest.main()
