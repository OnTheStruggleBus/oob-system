# 2026-11-28 — OOB TX pull source and flowgraph (G0.5, #36, r6 F6-2)

**Attempted.** Build the flowgraph side of the mux ↔ PHY pull seam before
the SDR and the F3-7 chain reach the bench: a GNU Radio source block that
pulls `n` transport packets per `work()` from the oob-mux seam endpoint
(#15) over a Unix stream socket, null-fills on timeout or absence, and
feeds a QPSK 1.024 Msym/s TX chain in `flowgraphs/qpsk_oob_tx.grc`. Then
prove it box-free against `seam_serve --source stub` for as long as a dev
host allows, with the null ratio logged. The 24 h RF loopback into a dummy
load is deferred to the bench (see the end). Design record:
[the OOB TX flowgraph](../protocol/oob-tx-flowgraph.md).

Host: Apple M4 laptop, macOS 26.6, GNU Radio 3.10.12.0 from Homebrew with
its Python 3.15, Python 3.12 (uv) for the stdlib tests. No SDR attached;
every run used the software dummy load or the GR-free clock model.

**What broke.**

- *No GNU Radio on the dev host.* The protocol core went in first as pure
  stdlib Python (`SeamPuller`), with the GR block a thin wrapper, so the
  seam behaviour is tested in CI without GNU Radio. GR 3.10.12 was then
  installed from Homebrew (Marshal's go-ahead in the session) to compile
  and run the real flowgraph.
- *Homebrew's GNU Radio has no gr-osmosdr and no gr-iio.* A `.grc` that
  names a missing block's id fails to load even when the block is
  disabled. The `.grc` now uses the gr-soapy HackRF and PlutoSDR sinks,
  which are in-tree in 3.10, plus `uhd_usrp_sink`. The runner keeps
  osmosdr and iio as alternative `--sink` paths for bench hosts that have
  them.
- *Segfault at `tb.start()` (Python's crash reporter popped up on the
  host).* `build()` created the Python-implemented blocks as locals and
  returned only the top block; their Python wrappers were collected while
  the scheduler threads still used them (`PyObject_ClearWeakRefs` from
  `block_executor`). The noisy `vmcircbuf ... shmget` errors in the same
  log were a red herring: GNU Radio probing its buffer factories against
  macOS's small SysV shm limits (`kern.sysv.shmseg = 8`) before settling
  on the mmap tmpfile factory. The fix keeps every block referenced from
  the top block for its lifetime. The GRC-generated script was never
  affected, because it stores blocks as attributes.
- *The chain queued 6.6 s ahead of the antenna.* The first chain wrapped
  the coding slot in `stream_to_vector(188)` / `vector_to_stream`. GNU
  Radio rounds every buffer up to the page granularity (16 KiB here), so
  a 188-byte item buffer holds at least 4096 packets, about 3 s of
  airtime, and two of them sat in the chain. About 9,000 packets were
  queued at startup, so the pacer was being pulled more than six seconds
  ahead of airtime. The coding slot is now a byte-stream `basic_block`
  that handles whole packets; the steady-state lead fell to about 0.6 s.
  A test now refuses packet-vector blocks in the `.grc`.
- *The first long soak ran against no endpoint.* `seam_serve` was
  started with `--duration 2h3m`; its parser takes one unit only, so it
  printed a usage error and exited, and the puller null-filled for 18 min
  before the `connects=0` in its log gave it away. The run is kept as an
  absence soak (below): 91,411 null-filled requests, zero carrier gaps.
  The nominal soak was restarted with `--duration 125m` behind a check
  that the socket exists. `docs/protocol/seam.md` had the same trap in its
  24 h recipe (`--duration 24h30m`); it now says `1470m`.
- *`blocks_throttle` is deprecated in 3.10.12* (`grcc` warns); the `.grc`
  uses `blocks_throttle2`.

**Results** (stub pacer at fill 0.4, `n = 16`, reply timeout 50 ms,
buffer 200 ms, packet rate 1361.7/s, the pass-through coding slot).
Evidence logs are in `lab/captures/seam-loopback/2026-11-28/`.

| Run | Duration | Underruns | Carrier gaps | Null ratio | Notes |
| --- | --- | --- | --- | --- | --- |
| GR-free clock model (`seam_loopback.py`), nominal soak | 2 h | in progress | in progress | in progress | results land with the logs in the next commit on this PR |
| Real flowgraph (`run_oob_tx.py --sink null`), nominal soak | 1 h | in progress | n/a (throttle) | in progress | results land with the logs in the next commit on this PR |
| Real flowgraph, 30 s smoke | 30 s | 0 | n/a | 0.3998 | 1361.6 packets/s steady; seam_serve agrees packet for packet (49,984) |
| Absence drill, GR-free | 50 s, endpoint down ~10 s | 944, all during the outage | 0 | 0.5323 | 1 drop + 943 absent; reconnected within ~1 s; flat after |
| Absence drill, real flowgraph | 50 s, endpoint down ~10 s | 946, all during the outage | n/a | 0.5313 | output held at ~6,800 packets per 5 s straight through the outage |
| Absence soak, GR-free | 1074 s, endpoint never started | 91,411 (every request) | 0 | 1.0000 | `connects=0`; pure nulls at the stream rate, the carrier never gapped |
| Coding slot at 204 bytes | 20 s | 0 | n/a | 0.3993 | 1255.5 packets/s measured vs 1254.9 expected: the packet rate follows the parameter |

**Lessons.**

- A Python GR block is only as alive as its Python reference. Keep every
  block on the top block (`self.x` or an attribute tuple), the way GRC's
  generated code does.
- Queue depth is set by the whole chain, not by the source's buffer. Item
  size × page granularity decides the minimum buffer, so large vector
  items buy seconds of latency. Measure lead (packets emitted against
  elapsed × rate) in every new flowgraph build.
- Keep the seam logic GR-free. It made the failure paths testable in CI
  and let the long run start before GNU Radio was even installed.
- Read the endpoint's first log line before trusting a soak. A soak
  against a dead endpoint looks healthy for as long as nobody reads
  `connects`.
- Two failure counts, never one: `puller_underruns` (seam failures,
  allowed in a drill) and carrier gaps (never allowed). The drill proves
  the second stays zero while the first rises.

**Deferred to the bench (hardware en route).** The G0.5 evidence item is a
**24 h** loopback with zero pull underruns and the null ratio logged, with
the SDR named, TX into a 75 Ω dummy load or a terminated loopback RX
(AGENTS.md §7). On the bench: pick the SDR from the supported set by the
F4-1 level log; run `run_oob_tx.py --sink <hackrf|pluto|uhd>
--closed-plant` at minimum gain against `seam_serve` (or the daemon) for
24 h; commit both logs and the level log under `lab/captures/`; and
re-measure the chain lead with the driver's buffers included. The 55-1
coding slot stays a placeholder until O7.
