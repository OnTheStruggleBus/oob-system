# The OOB TX flowgraph: seam pull, QPSK 1.024 Msym/s

The GNU Radio 3.10 flowgraph that stands in for the OM 1000/2000 OOB
modulator. It is the **clock master** (ADR-002 decision 2, r6 F6-2): the
SDR's sample clock drains the chain, and a custom source block pulls
transport packets from oob-mux's pacer over [the pull seam](seam.md)
whenever there is room. Built by issue #36; the code is under `flowgraphs/`
(see `flowgraphs/README.md` for the file list and commands).

Nothing on this page is a box claim. The symbol rate and modulation are
documented; every coding and shaping choice below them is a placeholder or
`hypothesized` until O7 (SCTE 55-1) or the oracle fallback (Reproduction
Plan §3) fixes it, and the box is the referee (AGENTS.md §2).

## The chain

```text
seam ──► oob_pull_source        bytes; exactly n whole 188-byte packets per work()
     ──► oob_coding_slot        bytes in/out; SCTE 55-1 FEC / interleave / randomize slot (O7 placeholder)
     ──► packed_to_unpacked     2 bits per symbol, MSB first
     ──► chunks_to_symbols      QPSK
     ──► interp FIR (RRC, sps)  pulse shaping
     ──► multiply_const         baseband amplitude
     ──► sink                   null sink (no RF), or an SDR into a 75 Ω dummy load
```

| Stage | Value | Status |
| --- | --- | --- |
| Symbol rate | 1.024 Msym/s | documented (ADR-001; `docs/facts.yaml`) |
| Modulation | QPSK, 2 bits/symbol (2.048 Mb/s on air) | documented |
| Packet unit | 188-byte MPEG-2 transport packet | `hypothesized` (r4 lead; the seam carries the size) |
| 55-1 FEC, interleaving, randomization, framing | none yet: the coding slot is a rate placeholder | pending O7; stays in the flowgraph (F6-2) |
| Symbol mapping | Gray, unit energy, no differential coding | `hypothesized` |
| Pulse shape | root-raised-cosine, α = 0.5, 11-symbol span | `hypothesized`: α chosen so (1 + α) × 1.024 MHz ≈ the documented 1.5 MHz bandwidth |
| Samples per symbol | 4 (4.096 MS/s) | lab choice, inside every supported SDR's range |
| Carrier | 104.20 MHz default, any hunt carrier by parameter | primary decided at census; 70–130 MHz enforced by `run_oob_tx.py` and by a range snippet in the `.grc` |

**Why the coding slot exists now.** F6-2 keeps 55-1 coding, interleaving
and randomization in the flowgraph, not the Rust seam. The slot marks
where they go, and until O7 it does one honest thing: it pads each packet
to `coded_packet_bytes` of airtime with zero filler. That makes the
**packet rate a flowgraph parameter**, as F6-2 requires until O7:

```text
packet_rate = symbol_rate × 2 / (8 × coded_packet_bytes)
            = 1361.7 packets/s at the default 188 (pass-through)
```

Whatever 55-1 turns out to specify replaces the slot's body. The seam
does not change, and nor do the blocks on either side of the slot.

## The pull block

`flowgraphs/oob_pull_source.py` implements the flowgraph side of seam
protocol v1 exactly as [the seam chapter](seam.md#semantics) defines it:
one request outstanding, exactly `n` packets out per `work()`, the two
cumulative counters (`puller_underruns`, `puller_nulls`) in every request,
and null fill — MPEG-2 null packets made by the block itself — on reply
timeout, stall, absence or refusal. While the endpoint is gone the block
emits nulls at the sink's pace and retries the connection about once a
second. The carrier never gaps.

**A request that misses its timeout stays outstanding.** The block never
sends a second request while one is unanswered, so the endpoint never
sees more than one (PR #91 QA-1, QA-2):

1. A pull sends request `seq` and waits up to `reply_timeout_ms`. The
   reply → served. No reply → `n` nulls, one underrun (`timeouts`).
2. Each later pull while `seq` is still unanswered reads the socket
   **without waiting** and, finding nothing whole, returns `n` nulls at
   once (`stalls`, one underrun each). The block keeps pace with the sink
   for as long as the stall lasts, as it does during absence.
3. When the reply to `seq` lands it is aired in the next pull's slot
   (`late_served`), not thrown away: the pacer has already released those
   packets and counted them sent. Then the next pull sends `seq + 1`.
4. A request outstanding for more than `stall_drop_s` (10 s by default)
   drops the connection and reconnects. A wedged endpoint is then
   absence. The endpoint may still serve the abandoned request into the
   closed socket when it wakes, losing one request's packets; a 10 s
   bound keeps that to real faults.

A frame whose `seq` is not the outstanding request's cannot occur under
this rule. If one does, it is read off in full, discarded and counted in
`stale_discarded`, as a protocol fault.

The protocol core, `SeamPuller`, is pure stdlib Python, so its behaviour
is tested without GNU Radio; the GR block is a thin `gr.sync_block`
around it. It follows the Rust reference puller
(`crates/oob-mux/examples/support/puller.rs`) field for field, except
during a stall: the Rust puller still waits a full timeout per request.
Aligning it is a follow-up outside #36.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `socket_path` | `/run/oob/seam.sock` | Layer 1 install setting (ADR-003) |
| `n` | 16 | packets per request (11.75 ms of airtime at the default rate) |
| `reply_timeout_ms` | 50 | longest the block waits for a reply before null-filling |
| `buffer_ms` | 200 | the block's output buffer, in airtime |
| `packet_size` | 188 | fixed in v1; another size is a protocol version bump |
| `log_every_s` | 10 | period of the evidence log line |
| `stall_drop_s` | 10 | `SeamPuller` only: how long a request may stay outstanding before the block drops the connection |

### Timeout versus buffer: why a late reply is not a carrier gap

The design note sets the reply timeout to no more than half the airtime of
the flowgraph's downstream buffer. The block makes that concrete: it asks
GNU Radio for an output buffer of `buffer_ms` of airtime
(`set_min_output_buffer`), and warns if `reply_timeout_ms` exceeds half of
it. In steady state backpressure keeps that buffer nearly full, so while
the block waits on a slow reply the downstream blocks keep draining queued
packets. When the timeout fires the block writes `n` nulls at once and the
buffer is still more than half full.

That argument covers one late reply. It covers a stall of any length only
because later pulls do not wait (step 2 above): before that rule, each
pull during a 5 s endpoint stall waited a full timeout again, the block
ran at about a quarter of the carrier's rate and the clock model counted
311 carrier gaps. The stall drill in the runbook entry is the regression
check.

**Pull-to-air lead (open).** The pacer is pulled ahead of airtime by
everything queued downstream, not just this block's buffer. Measured on
GNU Radio 3.10.12 (macOS, 16 KiB pages) with the null sink, the chain runs
about **0.58–0.60 s** ahead of the sink clock in steady state: the 200 ms
source buffer (rounded up to whole pages) plus the default byte, symbol
and sample buffers behind it. The figure is packets moved minus elapsed ×
rate, over the rate, from the committed logs in
`lab/captures/seam-loopback/2026-11-28/`: `soak-flowgraph.log`, +784
packets in 1 h at 1361.7/s, 0.58 s; `coded204-flowgraph.log`, +752 at
1254.9/s, 0.60 s. A DAC message therefore reaches the RF port about 0.6 s
after the pacer releases it, plus whatever the SDR driver buffers on the
bench.

**A late reply adds to that, once.** Under the one-outstanding rule a
reply that misses its timeout is still aired when it lands (step 3
above), so its packets reach the RF port up to about `stall_drop_s`
(10 s by default) plus the steady lead after the request was sent. When
the endpoint stamped them before the stall rather than after it, a
time-bearing message among them airs that much older than its stamp. A
stall the endpoint itself causes delays the stamp too, so the packets
leave fresh. Only a stall between stamping and the reply's arrival
ages them (a slow socket or a descheduled flowgraph host). No source bounds what the box tolerates, so the
lead is **not** claimed acceptable. It is queue latency on every
time-bearing message that ADR-002 decision 2 stamps at pull (F6-16), and
it stays open against that decision. Before a time-bearing message
reaches a box at G1, the steady lead must be bounded (smaller buffers) or
compensated (a stamp offset in `oob-mux`) and measured again with the
driver's buffers included. The late-reply case needs its own answer, in
the same place: either a bound on how old a late reply may be when it
airs, below `stall_drop_s`, or the block dropping a late reply that
carries time-bearing packets. Follow-up for oob-po (PR #91 A-4). The chain
stays on byte streams for the same reason: a first version wrapped the
coding slot in 188-byte vectors, GNU Radio rounded each vector buffer up
to 4096 packets, and the chain queued about 6.6 s ahead.

### Two failure counts, kept apart

- **`puller_underruns`**: requests the block null-filled itself. They are
  seam failures, so a nominal run must show zero (G0.5). An absence drill
  (endpoint killed) shows them rising, as it should.
- **Carrier gaps**: moments the sink found nothing to send. On air a gap
  reads as `E 01` on the box. A gap must never happen, nominal run or not.
  On hardware the SDR driver reports it (UHD `U`, HackRF/Pluto underflow
  messages); in the box-free harness the sink-clock model counts it.

The null ratio logged for G0.5 is (pacer nulls + the block's own nulls) /
packets emitted, with both terms printed, so pacer fill (normal) is never
confused with seam failure.

## Sinks and the closed plant

The `.grc` ships with exactly one sink path enabled: **throttle → null
sink** (no RF), where the throttle stands in for the SDR clock. "Dummy
load" on this page always means the physical 75 Ω termination of
AGENTS.md §7, never the null sink. RF sinks sit in the file disabled:

| Sink block | SDR | Note |
| --- | --- | --- |
| `soapy_hackrf_sink` | HackRF One clone (supported set) | gr-soapy + SoapyHackRF; covers the whole hunt table in spec; starts with amp off, VGA 0 dB |
| `soapy_plutosdr_sink` | ADALM-Pluto, LibreSDR (supported set) | gr-soapy + SoapyPlutoSDR; USB by default, a network-attached LibreSDR by the `pluto_uri` parameter (`ip:<address>`); AD9364 range hack needed on a Pluto at every hunt carrier (stock floor 325 MHz); level metered, never assumed; starts at gain 0 |
| `uhd_usrp_sink` | UHD devices (B2xx-class) | a radio the bench already has; not one of the three F4-1 primary candidates; starts at gain 0 |

**SoapySDR is the default RF path, by owner ruling.** Marshal,
2026-11-28: "Let's keep SoapySDR to keep things plug and play, it's a
'bring what you have' kind of project." gr-soapy is in-tree in GNU Radio
3.10, so the `.grc` loads on any 3.10 install, and one sink block reaches
any radio that has a SoapySDR module. The ruling amends the Gates §6 tool
stack, the Hardware list's Pluto-family entries and ADR-004's tier table
(SoapySDR stays inside the flowgraph process, never in the Rust binary).
It does not change the supported set: the G0.5 primary is still chosen
among the HackRF One clone, ADALM-Pluto and LibreSDR by the F4-1 level
log. A UHD radio, or any other SoapySDR radio, can run the flowgraph on a
bench that has one; its level log is metered the same way.

The runner also offers `--sink osmosdr` (gr-osmosdr, an out-of-tree
module) and `--sink iio` (gr-iio, an optional in-tree component of 3.10
that needs libiio at build time; Homebrew's build leaves it out) as
alternative HackRF and Pluto-family paths for a bench host that has them.

The headless runner `flowgraphs/run_oob_tx.py` carries the same chain (a
test keeps the two in step) and picks the sink at run time with
`--sink null|file|hackrf|pluto|uhd|osmosdr|iio`; `--uri ip:<address>`
reaches a network-attached LibreSDR on `pluto` (and `iio`). It refuses any
RF sink without `--closed-plant`, the operator's statement that the TX
port is into a 75 Ω dummy load or terminated loopback with the level log
committed first; only after a logged leakage sweep of that path may it be the
closed, terminated plant instead. The runner and the `.grc` (a snippet that runs before any
block is made) both refuse a carrier outside 70–130 MHz. OOB carriers sit
in the FM broadcast band; termination is policy (AGENTS.md §7).

### The frequency check

**Do not transmit from the `.grc`: it does not check the frequency.** Transmit
only through [the host service](../runbook/oob-tx-host-service.md), which starts
the runner. The runner asks the radio which frequency it is on (#228), because a driver can
refuse or move a frequency without an error:

| `--sink` | What the answer is worth | What the runner does |
| --- | --- | --- |
| `pluto` | real: the radio's own driver reads the chip. SoapyPlutoSDR ignores a refused change, and gives 0 for a failed read | asks before the start, right after it, and every 10 s |
| `uhd` | real at the start only: UHD stores what it tuned to after its lock check. A lock failure is an error, but a frequency outside the radio's range is moved without one (read in UHD 4.8.0.0, for the B200 family) | asks before the start and right after it; the log says `checked at the start only` |
| `hackrf` | none: SoapyHackRF repeats the number it was given | warns `frequency NOT confirmed` and goes on |
| `osmosdr`, `iio` | not examined | the same warning |
| `null`, `file` | no radio | nothing |

Before the start the gain is at 0, and the configured gain is set only when the
answer is right. A wrong frequency, a tuning error or no usable answer ends the
program with status 1 before the stream starts. After the start, a wrong one ends
the run at once. During the run one missing answer does not end it, and the second
in a row does. The verdict is then `FAIL` with `frequency=1`. A read that never
returns ends the process after 10 s, without the driver's shutdown.

**Asking stops the samples.** gr-soapy holds Python's lock until the radio has
answered, so the pull source makes no packets meanwhile. An answer that takes more
than the 2 s stall bound is a real gap: the run goes on, the log says so at once,
and the verdict is `FAIL` with `stall_gap`. That is the likely end of one lost
answer on a networked radio, because libiio waits 5 s for it by default (read in
its source; not seen on a radio). `uhd` is asked only around the start.

**A radio that does not answer may not get the order to turn off** either:
SoapyPlutoSDR ignores whether that order worked. The log then says to treat the
radio as still transmitting.

**10 Hz of difference is allowed.** The AD936x tunes in steps under 1 Hz at our
carriers and its driver reports in steps of 2 Hz (calculated from the driver
source), so a right answer is about 2 Hz off at most. The closest two hunt
carriers are 350,000 Hz apart. The error of the radio's own clock does not show
in its answer, and neither does a missing or unclean carrier: the instrument
shows those.

## Validation

Three layers, all box-free:

1. **Unit tests** (`flowgraphs/tests/`, stdlib `unittest`, CI job
   `flowgraphs (python)` on the pinned Python 3.12): request layout and
   u32 wrap; response header rejections; exactly-n with seq echo;
   timeout → nulls → late reply aired → next request served; a 2 s stall
   with one request sent and no pull waiting past the first; the stall
   bound dropping the connection; counters reported in the next request;
   absence → endpoint appears → served, with underruns only during
   absence; endpoint dies mid-stream; refusal treated as absence; the
   harness verdicts (full run, SIGINT/SIGTERM early, never connected, a
   dead producer thread, a sink that stops draining, an impossible packet
   count); the runner's stall watchdog as `main()` runs it (a fake
   flowgraph on a fake clock: a mid-run freeze that catches up, a gap just
   before the measurement cutoff, a slow teardown); the frequency check
   (`test_frequency_check.py`: `main()` with a fake radio); and the `.grc` ↔
   runner consistency (defaults, chain order, QPSK table, RF sinks
   disabled, the carrier range snippet, hunt table matching
   `docs/facts.yaml`).
2. **The GNU Radio blocks** (`tests/test_gnuradio_blocks.py`, CI job
   `flowgraphs (gnuradio)` with Ubuntu 24.04's GNU Radio 3.10): the coding
   slot block against the helper it must match, the pull source's
   `work()` against a fake endpoint and with none, and `run_oob_tx.build()`
   with the null sink at the carrier's rate. The same job compiles the
   `.grc` with `grcc`, checks the generated script refuses an
   out-of-range carrier, and runs `run_oob_tx.py --sink null` against
   `seam_serve`.
3. **The loopbacks** against `seam_serve --source stub`:
   `flowgraphs/seam_loopback.py` runs the block's `SeamPuller` inside a
   model of the flowgraph clock (a bounded buffer of `buffer_ms` with
   backpressure, drained one request per airtime by a sink-clock thread)
   and checks every served packet's sync byte and continuity counter; CI
   runs it for 120 s. `run_oob_tx.py --sink null` runs the real flowgraph.

**What `RESULT: PASS` means** (`flowgraphs/run_verdict.py`, both
harnesses): the run lasted the requested duration (stopped early is
`INCOMPLETE`, exit 3); items moved at the carrier's rate within tolerance
of elapsed × rate (sink ticks in the clock model, packets in the runner,
with an upper bound proportional to duration at 200 ppm to cover SDR
clock drift over 24 h runs); the flowgraph showed continuous progress
(the longest stall gap stayed below the fixed 2 s bound); the endpoint
connected (unless an absence run says otherwise); every worker thread was
alive; and zero carrier gaps, sync or CC breaks, and (unless the run
allows them) underruns. The `RESULT` line prints elapsed, expected and
moved counts, and `surplus_ppm` — packets moved versus expected, including
the pull-to-RF lead (about +0.6 s worth on short runs; the lead is
recorded as open). SDR driver underflows are
**not** in the verdict: a bench log captures the driver's output and
checks it separately.

**Open-ended runs** (`--duration 0`, how the
[host service](../runbook/oob-tx-host-service.md) runs) add `--watchdog
SECONDS`, off by default. It ends the run as `FAIL` when the sink falls that
far behind the carrier, or takes more than the upper bound above allows.
Nothing starts it again: the transmitter stays off until a person has looked
at the plant. Both signs are needed because the SoapySDR drivers fail
differently: a sink whose write times out or errors consumes nothing, while SoapyPlutoSDR drops the samples of a
failed buffer push and keeps accepting more (read from the driver source,
not yet seen on a radio). A lost seam endpoint does not trip it, since the
pull source null-fills. The [frequency check](#the-frequency-check) ends a run
the same way. After either, teardown has 10 s before `SIGALRM`
ends the process, and opening the radio has 60 s. After a signal, teardown
has 10 s too. A signal during a frequency question first waits for the answer, 10 s
at most, so a stop can take up to 20 s.

"Behind" is a running debt: 98 % of elapsed airtime (the verdict's floor)
minus the airtime the sink took, never below zero. A stopped sink reaches
10 s in 10.2 s, one at a quarter of the rate in about 14 s, one at 90 % in
about 2 min, and any lasting rate below 98 % gets there. Jitter does not add
up over a long run, because the 2 % allowance keeps paying it back: that is
100 times the 200 ppm clock tolerance, and buffering can move the count by at
most the 2 s lead. A simulated 24 h run with jitter of that size stays clear
of the limit, and in 300 s with the null sink the debt peaked at 0.16 s.

HUP, INT and TERM end the run. Until the radio is open they end the process
at once.

The representative runs, the absence drill and what broke are in the
runbook entry for #36
([2026-11-28 — OOB TX pull source](../runbook/2026-11-28-oob-tx-pull-source.md)).

### The 24 h RF loopback is a bench step

The G0.5 exit evidence is a **24 h loopback with zero pull underruns and
the null ratio logged** (F6-2), with the SDR named. It runs on the bench
host once the SDR and the F3-7 chain are there: the real block on the
supported-set radio the F4-1 level log picks, into a 75 Ω dummy load or a
terminated loopback RX, pulling from `seam_serve` (or the daemon), both
logs committed under `lab/captures/` and referenced from the gate.

Run it as the [host service](../runbook/oob-tx-host-service.md#the-24-h-run),
never by hand: `systemctl stop` does not stop a `run_oob_tx.py` that someone
started, so the service could read "off" while the radio transmits.

The box-free runs here are not that evidence; they prove the software
ahead of it.
