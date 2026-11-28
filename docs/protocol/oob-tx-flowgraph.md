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
     ──► sink                   software dummy load, or an SDR from the supported set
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
| Carrier | 104.20 MHz default, any hunt carrier by parameter | primary decided at census; 70–130 MHz enforced |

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
timeout, absence or refusal. A reply that arrives after its timeout
carries an old `seq` and is read off the socket in full and discarded.
While the endpoint is gone the block emits nulls at the sink's pace and
retries the connection about once a second. The carrier never gaps.

The protocol core, `SeamPuller`, is pure stdlib Python, so its behaviour
is tested without GNU Radio; the GR block is a thin `gr.sync_block`
around it. It mirrors the Rust reference puller
(`crates/oob-mux/examples/support/puller.rs`) field for field.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `socket_path` | `/run/oob/seam.sock` | Layer 1 install setting (ADR-003) |
| `n` | 16 | packets per request (11.75 ms of airtime at the default rate) |
| `reply_timeout_ms` | 50 | longest the block waits for a reply before null-filling |
| `buffer_ms` | 200 | the block's output buffer, in airtime |
| `packet_size` | 188 | fixed in v1; another size is a protocol version bump |
| `log_every_s` | 10 | period of the evidence log line |

### Timeout versus buffer: why a late reply is not a carrier gap

The design note sets the reply timeout to no more than half the airtime of
the flowgraph's downstream buffer. The block makes that concrete: it asks
GNU Radio for an output buffer of `buffer_ms` of airtime
(`set_min_output_buffer`), and warns if `reply_timeout_ms` exceeds half of
it. In steady state backpressure keeps that buffer nearly full, so while
the block waits on a slow reply the downstream blocks keep draining queued
packets. When the timeout fires the block writes `n` nulls at once and the
buffer is still more than half full.

The cost is latency: the pacer is pulled ahead of airtime by everything
queued downstream, not just this block's buffer. Measured on GNU Radio
3.10.12 (macOS, 16 KiB pages) with the software dummy load, the chain runs
about **0.6 s** ahead of the sink clock in steady state: the 200 ms source
buffer (rounded up to whole pages) plus the default byte, symbol and
sample buffers behind it. A DAC message therefore leaves the antenna
about 0.6 s after the pacer releases it, which is inside period behaviour.
The chain stays on byte streams for this reason: a first version wrapped
the coding slot in 188-byte vectors, GNU Radio rounded each vector buffer
up to 4096 packets, and the chain queued about 6.6 s ahead. The SDR
driver's own buffers add to the figure on the bench, where it is measured
again.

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
sink**, the software dummy load, where the throttle stands in for the SDR
clock. Three RF sinks sit in the file disabled, one per SDR family in the
supported set (AGENTS.md §10):

| Sink block | SDR | Note |
| --- | --- | --- |
| `soapy_hackrf_sink` | HackRF One clone | gr-soapy (in-tree in GR 3.10) + SoapyHackRF; covers the whole hunt table in spec; starts with amp off, VGA 0 dB |
| `soapy_plutosdr_sink` | ADALM-Pluto, LibreSDR | gr-soapy + SoapyPlutoSDR; AD9364 range hack needed at every hunt carrier (stock floor 325 MHz); level metered, never assumed; starts at gain 0 |
| `uhd_usrp_sink` | UHD devices (B2xx-class) | in case the bench uses one; starts at gain 0 |

The gr-soapy blocks are used in the `.grc` because they ship with GNU Radio
3.10 itself, so the file loads on any 3.10 install; gr-osmosdr and gr-iio
are separate packages that not every install has (Homebrew's has neither).
The runner also offers `--sink osmosdr` and `--sink iio` as alternative
HackRF and Pluto paths for a bench host that has them.

The headless runner `flowgraphs/run_oob_tx.py` carries the same chain (a
test keeps the two in step) and picks the sink at run time with
`--sink null|file|uhd|hackrf|pluto|osmosdr|iio`. It refuses any RF sink without
`--closed-plant`, the operator's statement that the TX port is into a 75 Ω
dummy load or terminated loopback with the level log committed first, and
refuses any carrier outside 70–130 MHz. OOB carriers sit in the FM
broadcast band; termination is policy (AGENTS.md §7).

## Validation

Three layers, all box-free:

1. **Unit tests** (`flowgraphs/tests/`, stdlib `unittest`, CI job
   `flowgraphs (python)`): request layout and u32 wrap; response header
   rejections; exactly-n with seq echo; timeout → nulls → stale reply
   discarded → next request served; counters reported in the next request;
   absence → endpoint appears → served, with underruns only during
   absence; endpoint dies mid-stream; refusal treated as absence; and the
   `.grc` ↔ runner consistency (defaults, chain order, QPSK table, RF
   sinks disabled, hunt table matching `docs/facts.yaml`).
2. **The GR-free loopback** `flowgraphs/seam_loopback.py`: the block's
   `SeamPuller` inside a model of the flowgraph clock (a bounded buffer of
   `buffer_ms` with backpressure, drained one request per airtime by a
   sink-clock thread), against `seam_serve --source stub`. It checks every
   served packet's sync byte and continuity counter, and passes only with
   zero carrier gaps and zero underruns. CI runs it for 120 s.
3. **The real flowgraph** `run_oob_tx.py --sink null` against the same
   endpoint, with GNU Radio 3.10 installed.

The representative runs, the absence drill and what broke are in the
runbook entry for #36
([2026-11-28 — OOB TX pull source](../runbook/2026-11-28-oob-tx-pull-source.md)).

### The 24 h RF loopback is a bench step

The G0.5 exit evidence is a **24 h loopback with zero pull underruns and
the null ratio logged** (F6-2), with the SDR named. It runs on the bench
host once the SDR and the F3-7 chain are there: the real block through
`run_oob_tx.py --sink <sdr> --closed-plant` into a 75 Ω dummy load or a
terminated loopback RX, pulling from `seam_serve` (or the daemon), both
logs committed under `lab/captures/` and referenced from the gate. The
box-free runs here are not that evidence; they prove the software ahead
of it.
