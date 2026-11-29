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
every run used the null sink (no RF) or the GR-free clock model.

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
  them. The PR #91 architect review flagged gr-soapy as a departure from
  the documented gr-osmosdr/gr-iio stack (A-1). Marshal kept it
  (2026-11-28): "Let's keep SoapySDR to keep things plug and play, it's a
  'bring what you have' kind of project." The docs moved to match.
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
- *The chain queued 6.6 s ahead of the RF port.* The first chain wrapped
  the coding slot in `stream_to_vector(188)` / `vector_to_stream`. GNU
  Radio rounds every buffer up to the page granularity (16 KiB here), so
  a 188-byte item buffer holds at least 4096 packets, about 3 s of
  airtime, and two of them sat in the chain. About 9,000 packets were
  queued at startup, so the pacer was being pulled more than six seconds
  ahead of airtime. The coding slot is now a byte-stream `basic_block`
  that handles whole packets; the steady-state lead fell to about
  0.58–0.60 s (the flowgraph rows below: packets moved minus expected,
  over the rate).
  A test now refuses packet-vector blocks in the `.grc`.
- *The first long soak ran against no endpoint.* `seam_serve` was
  started with `--duration 2h3m`; its parser takes one unit only, so it
  printed a usage error and exited, and the puller null-filled for 18 min
  before the `connects=0` in its log gave it away. That run was
  discarded: its endpoint log survived only as a re-typed line, and it
  ran pre-fix code. A deliberate 10 min absence soak on the fixed code
  (`--allow-absent`, below) replaces it.
  The nominal soak was restarted with `--duration 125m` behind a check
  that the socket exists. `docs/protocol/seam.md` had the same trap in its
  24 h recipe (`--duration 24h30m`); it now says `1470m`.
- *A stalled endpoint starved the carrier (PR #91 QA-1, QA-2).* The
  drills killed the endpoint, so the socket hit EOF and the block filled
  locally at once. QA instead froze `seam_serve` with SIGSTOP for 5 s.
  The socket stayed open, so every pull sent a new request and waited
  the full 50 ms timeout again. The block then made 16 packets per
  50 ms, about a quarter of the carrier's rate. The clock model counted
  311 carrier gaps, and the real flowgraph fell to about 23 % of rate.
  The abandoned requests also queued in the socket. On recovery the
  endpoint pulled about 1,550 packets (over 1 s of pacer traffic) from
  the pacer for them, and the block discarded them as stale. The fix
  keeps exactly one request outstanding. While it is unanswered, pulls
  read without waiting and fill with nulls at once. The late reply is
  aired when it lands, and a request outstanding past 10 s drops the
  connection. The stall drill below is now part of the evidence set.
- *Both harnesses printed PASS for runs that did not happen (QA-3).* The
  verdict looked only at failure counters, so a soak cut short by a
  signal, a sink that stopped draining or a dead producer thread all
  printed `RESULT: PASS`. `flowgraphs/run_verdict.py` now requires the
  full duration (an early stop is `INCOMPLETE`, exit 3), throughput
  within tolerance of elapsed × rate, a connection and live threads, and
  the `RESULT` line prints elapsed and the expected and moved counts.
- *The first evidence set was not reproducible (QA-4, A-5).* The smoke
  row claimed 49,984 packets in 30 s, a figure from the pre-fix chain that
  queued ~6.6 s ahead. Two rows had no log, four listed logs were never
  committed, and one log was re-typed by hand. Every run below was redone
  on commit `b4719b4` with unedited logs. The new verdict's upper bound
  now fails an impossible count like that one.
- *`blocks_throttle` is deprecated in 3.10.12* (`grcc` warns); the `.grc`
  uses `blocks_throttle2`.

**Results** (stub pacer at fill 0.4, `n = 16`, reply timeout 50 ms,
buffer 200 ms, packet rate 1361.7/s, the pass-through coding slot unless
noted; all on commit `b4719b4`). Every row has an unedited log in
`lab/captures/seam-loopback/2026-11-28/` (index in its `README.md`).
"Expected" is elapsed × rate, in sink ticks for the clock model and in
packets for the flowgraph. The flowgraph's surplus over expected is the
pull-to-RF-port lead.

| Run | Duration | Underruns | Carrier gaps | Null ratio | Notes |
| --- | --- | --- | --- | --- | --- |
| GR-free clock model (`seam_loopback.py`), nominal soak | 1 h | 0 | **0** | 0.4000 | 306,388 sink ticks against 306,386 expected; `seam_serve` served 4,902,480 packets, the puller's count exactly; no sync or CC break |
| Real flowgraph (`run_oob_tx.py --sink null`), nominal soak | 1 h | 0 | n/a (throttle) | 0.4000 | 4,902,944 packets against 4,902,160 expected (+784, the ~0.58 s lead); `seam_serve` agrees packet for packet |
| Real flowgraph, smoke | 30 s | 0 | n/a | 0.3994 | 41,760 packets (40,968 expected + ~0.58 s lead); `seam_serve` served exactly 41,760 |
| Coding slot at 204 bytes, real flowgraph | 20 s | 0 | n/a | 0.4000 | 26,000 packets at 1254.9/s expected (25,248 + lead): the packet rate follows the parameter |
| Stall drill, GR-free: endpoint SIGSTOP 5 s | 50 s | 426: 1 timeout + 425 stalls | **0** | 0.4595 | `late_served=1`, `stale_discarded=0`; one request sent during the stall |
| Stall drill, real flowgraph | 50 s | 427: 1 timeout + 426 stalls | n/a | 0.4590 | 69,088 packets; endpoint served 62,256 = packets − own nulls, so no pacer traffic was lost |
| Stall past the bound, GR-free: SIGSTOP 15 s | 40 s | 1,364 | **0** | 0.6387 | dropped after 10 s (`stall_drops=1`), reconnected (one attempt refused while the frozen endpoint still held the old connection); the endpoint's write of the abandoned request hit a broken pipe, one request of pacer traffic that never aired |
| Absence drill, GR-free: endpoint down 10 s | 50 s | 858, all during the outage | **0** | 0.5202 | reconnected within ~1 s of the restart |
| Absence drill, real flowgraph | 50 s | 860, all during the outage | n/a | 0.5193 | 69,056 packets against 68,269 expected: rate held through the outage |
| Absence soak, GR-free, no endpoint (`--allow-absent`) | 10 min | 51,082 (every request) | **0** | 1.0000 | `connects=0` on purpose; nulls at the stream rate |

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
- Kill the endpoint *and* freeze it. A dead peer and a stopped one fail
  differently: EOF fills at once, but a silent open socket made every
  pull wait. A drill that only kills tests half of the failure space.
- A verdict must check that the run happened, not only that nothing
  failed. Print elapsed time and expected counts beside PASS.
- Two failure counts, never one: `puller_underruns` (seam failures,
  allowed in a drill) and carrier gaps (never allowed). The drill proves
  the second stays zero while the first rises.

**Deferred to the bench (hardware en route).** The G0.5 evidence item is a
**24 h** loopback with zero pull underruns and the null ratio logged, with
the SDR named, TX into a 75 Ω dummy load or a terminated loopback RX
(AGENTS.md §7). On the bench: pick the SDR from the supported set by the
F4-1 level log; run `run_oob_tx.py --sink <hackrf|pluto> --closed-plant --duration 86400`
(`--uri ip:<address>` for a LibreSDR on Ethernet) at minimum gain against `seam_serve` (or the daemon) for
24 h; commit both logs, the SDR driver's own output (underflows are not in the
harness verdict) and the level log under `lab/captures/`; and re-measure
the chain lead with the driver's buffers included. The lead stays open
against ADR-002 decision 2 until it is bounded or compensated. The 55-1
coding slot stays a placeholder until O7.
