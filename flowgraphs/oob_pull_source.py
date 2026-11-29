"""OOB TX pull source: the flowgraph side of the mux <-> PHY seam (#36).

The GNU Radio OOB TX flowgraph is the clock master (ADR-002 decision 2,
r6 F6-2). This module is the block that pulls transport packets from the
oob-mux seam endpoint (``crates/oob-mux/src/seam``, #15) over an
``AF_UNIX`` ``SOCK_STREAM`` socket, speaking seam protocol v1 exactly as
``docs/protocol/seam.md`` defines it. The frames are the #15 design note
§2's. The late-reply rule below follows ``seam.md``, which supersedes the
note's discard-by-``seq`` rule (PR #91 QA-1, QA-2, A-11).

Two layers, so the seam behaviour is testable without GNU Radio:

``SeamPuller``
    Pure stdlib. Exactly one request outstanding, ever (``seam.md``). A
    request that misses its reply timeout stays outstanding: that pull and
    every pull until the reply lands return ``n`` local null packets at
    once, without sending or waiting, so a stalled endpoint costs the
    carrier nothing (QA-1). The late reply, when it lands, is aired in the
    next pull's slot rather than thrown away, because the pacer has already
    released its packets (QA-2). So a late reply's packets can air up to
    about ``stall_drop_s`` after their request was sent (plus the chain's
    steady lead). A time-bearing packet the endpoint stamped before the
    stall airs that much older than its stamp. That case is open with the
    pull-to-air lead (``docs/protocol/oob-tx-flowgraph.md``, ADR-002
    decision 2 / F6-16; A-11). A request outstanding for longer than
    ``stall_drop_s`` drops the connection and reconnects. Absence or a
    dropped/refused connection -> local nulls with a reconnect about once
    per ``reconnect_interval_s``; the two cumulative counters ride in every
    request. The Rust reference puller
    (``crates/oob-mux/examples/support/puller.rs``) still waits a full
    timeout per request during a stall; aligning it is a follow-up.

``oob_pull_source`` / ``oob_coding_slot``
    GNU Radio 3.10 Python blocks (byte stream in and out), defined only when ``gnuradio`` and
    ``numpy`` import. ``oob_pull_source`` emits a byte stream of whole
    188-byte packets, exactly ``n`` per ``work()`` call. ``oob_coding_slot``
    is where SCTE 55-1 coding, interleaving and randomization go (F6-2:
    they stay in the flowgraph). Until O7 it is a rate placeholder, not
    55-1: see its docstring.

Null packets made here are the flowgraph's own fill for seam failure;
pacer fill arrives from the endpoint already inside the reply. The two are
counted apart (``puller_nulls`` vs ``pacer_nulls``) so the G0.5 null ratio
separates normal fill from an underrun.

All integers on the wire are little-endian. The 188-byte packet size is
the r4 MPEG-TS lead and stays ``hypothesized`` until a capture verifies it.
"""

from __future__ import annotations

import errno
import socket
import struct
import sys
import time
from dataclasses import dataclass

# --- seam protocol v1 (mirrors crates/oob-mux/src/seam/proto.rs) ----------

REQUEST_LEN = 24
RESPONSE_HEADER_LEN = 16
VERSION = 1
REQUEST_MAGIC = b"OOBP"
RESPONSE_MAGIC = b"OOBR"
STATUS_OK = 0
STATUS_BAD_REQUEST = 1
PACKET_SIZE_V1 = 188
SYNC_BYTE = 0x47
NULL_PID = 0x1FFF

_REQ = struct.Struct("<4sHHIHHII")
_RSP = struct.Struct("<4sHHIHH")
_U32 = 0xFFFFFFFF


def encode_request(
    seq: int, n: int, packet_size: int, puller_underruns: int, puller_nulls: int
) -> bytes:
    """The 24-byte request frame (flags reserved, zero)."""
    return _REQ.pack(
        REQUEST_MAGIC,
        VERSION,
        0,
        seq & _U32,
        n,
        packet_size,
        puller_underruns & _U32,
        puller_nulls & _U32,
    )


@dataclass(frozen=True)
class ResponseHeader:
    """A decoded 16-byte response header."""

    status: int
    seq: int
    n: int
    pacer_nulls: int


class ProtoError(ValueError):
    """A frame that violates seam protocol v1."""


def decode_response_header(b: bytes) -> ResponseHeader:
    """Parse a response header; raises ``ProtoError`` on a bad frame."""
    if len(b) != RESPONSE_HEADER_LEN:
        raise ProtoError(f"header is {len(b)} bytes, not {RESPONSE_HEADER_LEN}")
    magic, version, status, seq, n, nulls = _RSP.unpack(b)
    if magic != RESPONSE_MAGIC:
        raise ProtoError(f"bad magic {magic!r}")
    if version != VERSION:
        raise ProtoError(f"unsupported version {version}")
    if status not in (STATUS_OK, STATUS_BAD_REQUEST):
        raise ProtoError(f"unknown status {status}")
    if nulls > n:
        raise ProtoError(f"{nulls} pacer nulls in {n} packets")
    return ResponseHeader(status=status, seq=seq, n=n, pacer_nulls=nulls)


def null_packet(packet_size: int = PACKET_SIZE_V1) -> bytes:
    """One MPEG-2 null packet: PID 0x1FFF, payload only, CC 0, 0xFF fill."""
    return bytes((SYNC_BYTE, 0x1F, 0xFF, 0x10)) + b"\xff" * (packet_size - 4)


# --- the puller ------------------------------------------------------------

SERVED = "served"
LATE = "late"
TIMEOUT = "timeout"
STALLED = "stalled"
ABSENT = "absent"
DROPPED = "dropped"
#: Deliveries that carry the endpoint's packets (not local fill).
FROM_ENDPOINT = (SERVED, LATE)


class SeamPuller:
    """Seam protocol v1 client with the flowgraph block's failure behaviour.

    ``pull()`` always returns exactly ``n * packet_size`` bytes: the
    endpoint's packets, or local null packets when it could not answer in
    time. Only a pull that sends a new request waits, and for at most
    ``reply_timeout_s`` (plus one connect attempt bounded by the same
    timeout); while that request is still unanswered, later pulls read
    without blocking and return at once. So the wait per pull is bounded,
    a stall cannot slow the block below the carrier's rate, and the
    endpoint never sees a second request while one is outstanding.

    Delivery kinds (``last_delivery``): ``served`` (the reply to the
    request this pull sent), ``late`` (a reply that missed its timeout,
    aired in this later slot), ``timeout`` (this pull's request missed the
    timeout), ``stalled`` (a request is still outstanding from an earlier
    pull), ``absent``, ``dropped``. All but ``served`` and ``late`` are
    null-filled and count as underruns.
    """

    def __init__(
        self,
        socket_path: str,
        n: int = 16,
        reply_timeout_s: float = 0.05,
        packet_size: int = PACKET_SIZE_V1,
        reconnect_interval_s: float = 1.0,
        stall_drop_s: float = 10.0,
    ) -> None:
        if not 1 <= n <= 0xFFFF:
            raise ValueError(f"n must be 1..=65535, not {n}")
        if packet_size != PACKET_SIZE_V1:
            # A different size is a protocol version bump (design note §5).
            raise ValueError(f"seam v1 carries {PACKET_SIZE_V1}-byte packets")
        if reply_timeout_s <= 0:
            raise ValueError("reply_timeout_s must be positive")
        if stall_drop_s < reply_timeout_s:
            raise ValueError("stall_drop_s must be >= reply_timeout_s")
        self.socket_path = socket_path
        self.n = n
        self.packet_size = packet_size
        self.reply_timeout_s = reply_timeout_s
        self.reconnect_interval_s = reconnect_interval_s
        self.stall_drop_s = stall_drop_s
        self._sock: socket.socket | None = None
        self._inbuf = bytearray()
        self._seq = 0
        # The one outstanding request: its seq is self._seq, sent at this
        # monotonic time. None when nothing is outstanding.
        self._pending_since: float | None = None
        self._last_attempt: float | None = None
        self._nulls_chunk = null_packet(packet_size) * n
        self._frame_len = RESPONSE_HEADER_LEN + n * packet_size
        # cumulative counters
        self.underruns = 0  # u32 on the wire
        self.puller_nulls = 0  # u32 on the wire
        self.pacer_nulls = 0
        self.packets = 0
        self.stale_discarded = 0
        self.timeouts = 0
        self.stalls = 0
        self.late_served = 0
        self.stall_drops = 0
        self.absences = 0
        self.drops = 0
        self.connects = 0
        self.last_delivery: str | None = None

    # -- public ------------------------------------------------------------

    @property
    def connected(self) -> bool:
        return self._sock is not None

    @property
    def chunk_len(self) -> int:
        """Bytes per ``pull()``: ``n * packet_size``."""
        return self.n * self.packet_size

    def null_ratio(self) -> float:
        """(pacer nulls + own nulls) / packets emitted: the F6-2 null ratio."""
        if self.packets == 0:
            return 0.0
        return (self.pacer_nulls + self.puller_nulls) / self.packets

    def log_line(self) -> str:
        return (
            f"packets={self.packets} puller_underruns={self.underruns} "
            f"puller_nulls={self.puller_nulls} pacer_nulls={self.pacer_nulls} "
            f"stale_discarded={self.stale_discarded} timeouts={self.timeouts} "
            f"stalls={self.stalls} late_served={self.late_served} "
            f"stall_drops={self.stall_drops} absent={self.absences} dropped={self.drops} "
            f"connects={self.connects} null_ratio={self.null_ratio():.4f}"
        )

    def pull(self) -> bytes:
        """Exactly ``n * packet_size`` bytes for the next ``n`` packet slots."""
        try:
            kind, body, pacer_nulls = self._try_pull()
        except _Fail as why:
            self.last_delivery = why.kind
            if why.kind == TIMEOUT:
                self.timeouts += 1
            elif why.kind == STALLED:
                self.stalls += 1
            elif why.kind == ABSENT:
                self.absences += 1
            else:
                self.drops += 1
            self.underruns = (self.underruns + 1) & _U32
            self.puller_nulls = (self.puller_nulls + self.n) & _U32
            self.packets += self.n
            return self._nulls_chunk
        self.last_delivery = kind
        if kind == LATE:
            self.late_served += 1
        self.pacer_nulls += pacer_nulls
        self.packets += self.n
        return body

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
        self._sock = None
        self._inbuf.clear()
        self._pending_since = None

    # -- internals -----------------------------------------------------------

    def _drop(self) -> None:
        self.close()
        self._last_attempt = time.monotonic()

    def _connect(self) -> None:
        now = time.monotonic()
        if (
            self._last_attempt is not None
            and now - self._last_attempt < self.reconnect_interval_s
        ):
            raise _Fail(ABSENT)
        self._last_attempt = now
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.reply_timeout_s)
        try:
            s.connect(self.socket_path)
        except OSError:
            s.close()
            raise _Fail(ABSENT) from None
        self._sock = s
        self._inbuf.clear()
        self._pending_since = None
        self.connects += 1

    def _try_pull(self) -> tuple[str, bytes, int]:
        if self._sock is None:
            self._connect()
        sock = self._sock
        assert sock is not None
        if self._pending_since is not None:
            return self._poll_pending(sock)
        self._seq = (self._seq + 1) & _U32
        req = encode_request(
            self._seq, self.n, self.packet_size, self.underruns, self.puller_nulls
        )
        try:
            sock.settimeout(self.reply_timeout_s)
            sock.sendall(req)
        except OSError:
            self._drop()
            raise _Fail(DROPPED) from None
        sent = time.monotonic()
        self._pending_since = sent
        deadline = sent + self.reply_timeout_s
        while True:
            got = self._parse()
            if got is not None:
                self._pending_since = None
                return (SERVED, *got)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise _Fail(TIMEOUT)
            if not self._recv(sock, remaining):
                raise _Fail(TIMEOUT)

    def _poll_pending(self, sock: socket.socket) -> tuple[str, bytes, int]:
        """A request is already outstanding: never send another, never wait.
        Return its reply if it has landed, else fill locally."""
        while True:
            got = self._parse()
            if got is not None:
                self._pending_since = None
                return (LATE, *got)
            if not self._recv(sock, 0.0):
                break
        assert self._pending_since is not None
        if time.monotonic() - self._pending_since > self.stall_drop_s:
            self.stall_drops += 1
            self._drop()
            raise _Fail(DROPPED)
        raise _Fail(STALLED)

    def _recv(self, sock: socket.socket, wait_s: float) -> bool:
        """Read what is there into the input buffer, waiting up to
        ``wait_s`` (0 = do not wait). ``False`` when nothing arrived in
        time; a closed or failed connection is dropped and raises."""
        try:
            if wait_s > 0:
                sock.settimeout(wait_s)
            else:
                sock.setblocking(False)
            chunk = sock.recv(65536)
        except (socket.timeout, BlockingIOError, InterruptedError):
            return False
        except OSError as e:
            if e.errno in (errno.EAGAIN, errno.EWOULDBLOCK):
                return False
            self._drop()
            raise _Fail(DROPPED) from None
        if not chunk:
            self._drop()
            raise _Fail(DROPPED)
        self._inbuf += chunk
        return True

    def _parse(self) -> tuple[bytes, int] | None:
        """Consume whole frames: a frame that does not answer the
        outstanding request is discarded (with one request outstanding this
        is a protocol fault, counted in ``stale_discarded``); the answer is
        returned. ``None`` means more bytes are needed."""
        while True:
            if len(self._inbuf) < RESPONSE_HEADER_LEN:
                return None
            try:
                h = decode_response_header(bytes(self._inbuf[:RESPONSE_HEADER_LEN]))
            except ProtoError:
                self._drop()
                raise _Fail(DROPPED) from None
            if h.status != STATUS_OK:
                # Refusal: the endpoint closes; treat as absence (null-fill).
                self._drop()
                raise _Fail(DROPPED)
            frame = RESPONSE_HEADER_LEN + h.n * self.packet_size
            if len(self._inbuf) < frame:
                return None
            if self._pending_since is None or h.seq != self._seq:
                del self._inbuf[:frame]
                self.stale_discarded += 1
                continue
            if h.n != self.n:
                self._drop()
                raise _Fail(DROPPED)
            body = bytes(self._inbuf[RESPONSE_HEADER_LEN:frame])
            del self._inbuf[:frame]
            return body, h.pacer_nulls


class _Fail(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


# --- coding slot (rate placeholder until O7) --------------------------------


def coding_placeholder(packet: bytes, coded_packet_bytes: int) -> bytes:
    """The O7 rate placeholder: the packet, then zero filler to
    ``coded_packet_bytes``. This is **not** SCTE 55-1 coding, interleaving
    or randomization; it only lets the airtime per packet (and therefore the
    packet rate) be set before O7 lands. With ``coded_packet_bytes == 188``
    it is a pass-through."""
    if coded_packet_bytes < len(packet):
        raise ValueError("coded_packet_bytes must be >= the packet size")
    return packet + bytes(coded_packet_bytes - len(packet))


#: The OOB agile tuning range of the DCT2000 OOB receiver (MHz). Both the
#: runner and the ``.grc`` refuse a carrier outside it (QA-7).
OOB_AGILE_MHZ = (70.0, 130.0)


def check_carrier_mhz(freq_mhz: float) -> float:
    """``freq_mhz`` if it is inside the OOB agile range, else ``ValueError``."""
    lo, hi = OOB_AGILE_MHZ
    if not lo <= freq_mhz <= hi:
        raise ValueError(
            f"{freq_mhz} MHz is outside the OOB agile range {lo:g}-{hi:g} MHz"
        )
    return freq_mhz


def packet_rate(symbol_rate: float, coded_packet_bytes: int) -> float:
    """Packets per second the QPSK carrier drains: 2 bits per symbol."""
    return symbol_rate * 2 / (8 * coded_packet_bytes)


# --- GNU Radio blocks (only when GNU Radio is present) ----------------------

try:  # pragma: no cover - exercised on hosts with GNU Radio 3.10
    import numpy as np
    from gnuradio import gr

    HAVE_GR = True
except ImportError:  # the pure-Python layer above stays usable
    HAVE_GR = False


if HAVE_GR:  # pragma: no cover

    class oob_pull_source(gr.sync_block):  # noqa: N801 - GR block naming
        """Pulls ``n`` transport packets per ``work()`` from the seam.

        Output: ``uint8`` stream, whole packets, ``n * packet_size`` bytes
        per call. ``buffer_ms`` sizes this block's output buffer in airtime;
        the reply timeout must stay at or under half of it (design note
        §2), so the wait before a timeout is covered by bytes already
        queued downstream; after it, pulls do not wait (``SeamPuller``),
        so the carrier never gaps.
        """

        def __init__(
            self,
            socket_path: str = "/run/oob/seam.sock",
            n: int = 16,
            reply_timeout_ms: float = 50.0,
            packet_size: int = PACKET_SIZE_V1,
            stream_rate_bps: float = 2.048e6,
            buffer_ms: float = 200.0,
            log_every_s: float = 10.0,
        ):
            gr.sync_block.__init__(
                self, name="oob_pull_source", in_sig=None, out_sig=[np.uint8]
            )
            self._puller = SeamPuller(
                socket_path,
                n=int(n),
                reply_timeout_s=float(reply_timeout_ms) / 1000.0,
                packet_size=int(packet_size),
            )
            chunk = self._puller.chunk_len
            self.set_output_multiple(chunk)
            want = int(stream_rate_bps / 8 * buffer_ms / 1000.0)
            self.set_min_output_buffer(max(2 * chunk, (want // chunk + 1) * chunk))
            if reply_timeout_ms > buffer_ms / 2:
                _log(
                    f"WARNING reply_timeout_ms={reply_timeout_ms} exceeds half "
                    f"of buffer_ms={buffer_ms}: a late reply can gap the carrier"
                )
            self._log_every = float(log_every_s)
            self._t0 = time.monotonic()
            self._next_log = self._t0 + self._log_every
            _log(
                f"start socket={socket_path} n={n} reply_timeout_ms="
                f"{reply_timeout_ms} buffer_ms={buffer_ms} "
                f"stream_rate_bps={stream_rate_bps:.0f}"
            )

        def work(self, input_items, output_items):
            out = output_items[0]
            chunk = self._puller.chunk_len
            if len(out) < chunk:
                return 0
            out[:chunk] = np.frombuffer(self._puller.pull(), dtype=np.uint8)
            now = time.monotonic()
            if now >= self._next_log:
                _log(f"{now - self._t0:8.0f}s {self._puller.log_line()}")
                self._next_log += self._log_every
            return chunk

        def stop(self):
            _log(
                f"{time.monotonic() - self._t0:8.0f}s FINAL "
                f"{self._puller.log_line()}"
            )
            self._puller.close()
            return True

        # read-only probes (GRC "variable function probe", tests)
        def underruns(self) -> int:
            return self._puller.underruns

        def null_ratio(self) -> float:
            return self._puller.null_ratio()

        def log_line(self) -> str:
            return self._puller.log_line()

        def packets(self) -> int:
            return self._puller.packets

        def connects(self) -> int:
            return self._puller.connects

    class oob_coding_slot(gr.basic_block):  # noqa: N801
        """SCTE 55-1 coding slot: whole 188-byte packets in, coded packets
        out, both as byte streams.

        **Placeholder until O7, not 55-1.** It appends zero filler so each
        packet takes ``coded_packet_bytes`` of airtime, which makes the
        packet rate a flowgraph parameter (F6-2: packet rate parameterized
        until O7). When SCTE 55-1 (or the oracle fallback, Plan §3) fixes
        the FEC, interleaving, randomization and framing, they replace this
        block's body; the seam does not change.

        Byte streams, not 188-byte vectors, on purpose: GNU Radio rounds a
        buffer up to its page granularity, so a 188-byte item buffer holds
        at least 4096 packets (3 s of airtime) on a 16 KiB-page host, and
        two of them made the chain queue ~6.6 s ahead of the RF port.
        """

        def __init__(
            self, packet_size: int = PACKET_SIZE_V1, coded_packet_bytes: int = 188
        ):
            if coded_packet_bytes < packet_size:
                raise ValueError("coded_packet_bytes must be >= packet_size")
            gr.basic_block.__init__(
                self, name="oob_coding_slot", in_sig=[np.uint8], out_sig=[np.uint8]
            )
            self._p = int(packet_size)
            self._c = int(coded_packet_bytes)
            self.set_output_multiple(self._c)

        def forecast(self, noutput_items, ninputs):
            return [noutput_items // self._c * self._p] * ninputs

        def general_work(self, input_items, output_items):
            inp, out = input_items[0], output_items[0]
            k = min(len(inp) // self._p, len(out) // self._c)
            if k == 0:
                return 0
            o = out[: k * self._c].reshape(k, self._c)
            o[:, : self._p] = inp[: k * self._p].reshape(k, self._p)
            o[:, self._p :] = 0
            self.consume(0, k * self._p)
            return k * self._c


def _log(msg: str) -> None:
    print(f"oob_pull_source: {msg}", file=sys.stderr, flush=True)
