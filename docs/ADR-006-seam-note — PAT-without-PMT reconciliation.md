# ADR-006 seam note — PAT-without-PMT reconciliation

- **Status:** Accepted — Marshal, 2026-12-11 (via session
  determination; ADR-006 seam note design). **Design note**, filed
  next to ADR-006; **not an ADR** and **not a replacement** for
  ADR-006. This note does not amend ADR-006. If ADR-006's decision (6)
  needs revision, that is a separate ADR.
- **Date:** 2026-12-11
- **Author:** oob-architect
- **Addresses:** the unresolved PAT-without-PMT shape the architect
  review flagged on Downlink PR #14 (head
  `01ab4ab7ac2ed1a56fe9b51d6ded505594f84586`), and oob-pm's
  classification of issue #175 (oob-playout PAT-without-PMT bench) as
  the fail-fast comparison vs. a complete PAT+PMT fixture.
- **Builds on:** ADR-006 §1 decision (1) and decision (6) (program-feed
  wire = TS with PAT + elementary PIDs; `oob-mux` assembles
  PAT/PMT/CAT/SI downstream); `docs/architecture/downlink-seam.md` §1
  (binding row, PCR, codec pins); ADR-014 (SD/HD codec-pin scope);
  AGENTS.md §2 (box-as-oracle), §3 (same-commit docs), §10
  (`tsduck analyze` is a required CI check).
- **Does not decide:** the final acceptance of ADR-006 (that is
  Marshal's); the §8 HD amendment (ADR-014); any receiver-side verdict
  (ADR-015).

## 1. Why this note exists

ADR-006 decision (6), path (b), says:

> "Downlink emits a TS carrying PAT and the elementary PIDs (video and
> audio PES packetised inside TS; PCR in TS adaptation fields);
> `oob-mux` builds PAT/PMT/CAT/SI into the TS Oob emits (so the PAT
> Oob ships to the modulator is the one `oob-mux` composes, not
> Downlink's input PAT)."

Two PATs live in that sentence: **Downlink's input PAT** (on the
program-feed wire) and **Oob's output PAT** (on the modulator-facing
TS). The downstream PAT is clearly `oob-mux`'s to compose. The
upstream PAT is where PR #14's architect review flagged a shape
ambiguity: a PAT entry points at a PMT PID, and the seam-note spec
says the input wire **omits PMT**. A conforming MPEG-2 decoder that
sees a PAT entry and no PMT in its tuning window stalls.

That is precisely the point: `oob-playout` is not a conforming MPEG-2
decoder; it is a **codec-pin and PCR validator** that re-packetises
into `oob-mux`'s downstream TS. It must detect the PAT-without-PMT
input shape as **expected**, and reject any *other* shape **fast**.
Issue #175 is the fixture that proves it.

This note fixes the on-wire byte-level contract, the fixture pair,
and the fail-fast decision tree.

## 2. Downlink's on-wire contract (the "PAT-without-PMT" shape)

The exact bytes Downlink emits on the program-feed wire are:

- **188-byte MPEG-2 TS packets.** Sync byte `0x47`; TEI off;
  payload-unit-start-indicator per MPEG-2 rules; transport-priority
  off; `transport_scrambling_control = 00`; `adaptation_field_control`
  per content.

- **PID `0x0000` — PAT section.**
  - `table_id = 0x00`.
  - One `program_number` per virtual channel on the wire. The seam is
    one-virtual-channel-per-PID-set, so a Downlink stream carries
    **one** PAT entry whose `program_number` is the configured
    `virtual_channel_id` and whose `program_map_PID` points at a
    *declared-but-unused* PID value (see §3 for how `oob-playout`
    interprets this).
  - CRC_32 correct.
  - Repetition interval: **every 100 ms maximum** on the wire
    (standard MPEG-2 practice; `oob-playout` fails ingest if PAT is
    absent for >1 s).

- **PID = `video_pid` (binding row).** MPEG-2 video PES in TS
  packets. One stream. Codec profile pinned to one of the
  `codec_profile` enumerated values (ADR-014; SD is `mpeg2_mp_ml_480i`,
  HD values are owed to Marshal).

- **PID in `audio_pids` (binding row).** One or more AC-3 or MP2 audio
  PES streams.

- **PID = `pcr_pid` (binding row).** PCR carried in the adaptation
  field of this PID. `pcr_pid` is typically the video PID but may be
  a dedicated null-payload PID. PCR interval: 40 ms maximum.
  `oob-playout` computes PCR jitter; the pass threshold is the one
  §8 pins today (carried forward from SD; HD threshold is in ADR-014's
  "Decision owed to Marshal" list, question 6).

- **PID `0x0001` — CAT section.** **Omitted.** ADR-007 removed DCII
  crypto from committed scope; there is no CA on the wire.

- **SI PIDs (`0x0010` — `0x001F`).** **Omitted.** `oob-mux` composes
  all SI downstream.

- **PMT.** **Omitted.** The PAT's `program_map_PID` field is populated
  with a **sentinel PID value** (default `0x1FF9`, reserved for the
  binding row to pin) that `oob-playout` **expects to carry no
  payload**. A non-sentinel `program_map_PID` with no PMT present is
  the *bad* shape, and the fail-fast decision tree (§4) rejects it.

- **Null packets (PID `0x1FFF`).** Permitted for padding. `oob-playout`
  discards them.

### Decision — sentinel PID is a globally reserved oob-mux value

The sentinel PID is a globally reserved value in oob-mux's PID plan.
`crates/oob-mux/src/pid_plan.rs` grows a `SENTINEL_NO_PMT_PID` constant
(default `0x1FF9`), and both (a) the `pydantic` lineup-CI validator and
(b) the `oob-dac` save-path validator forbid any binding-row
`video_pid`, `audio_pids`, `pcr_pid`, or `scte35_pid` equal to the
sentinel. A lineup row that attempts a sentinel collision is rejected
at save time and at `ops/lineup.yaml` schema CI. The binding row may
override the default sentinel, but the override is still subject to the
same collision check. Implementation ships with #175 under
oob-dev-core.

## 3. What `oob-playout` is responsible for

- **Parse PAT.** One entry; `program_number` must equal the binding
  row `virtual_channel_id`. Mismatch: reject, audit `program_feed_pat_mismatch`.
- **Observe PAT's `program_map_PID` sentinel.** If equal to the
  binding row sentinel: PASS (the "PAT-without-PMT" expected shape).
  Any other value: see §4.
- **Walk the elementary PIDs.** Must find the `video_pid` carrying
  MPEG-2 PES, the `audio_pids` each carrying AC-3 or MP2 PES, and PCR
  in the `pcr_pid`.
- **Enforce codec pins (ADR-006 D5 + ADR-014).** Reject off-pin; audit
  `program_feed_codec_mismatch`.
- **Observe PCR jitter.** Reject out-of-spec; audit `program_feed_pcr_jitter`.
- **Re-packetise for `oob-mux`.** The elementary PIDs become inputs to
  `oob-mux`'s PID plan; `oob-mux` composes a fresh PAT (and PMT, CAT
  as needed, SI) into the TS Oob emits to the modulator adapter.
- **Keep no history of the input PAT.** Downlink's PAT is an input
  signal, not a configuration source. (F6-4: no cross-repo write;
  reading PAT for shape-validation is not a write.)

## 4. Fail-fast decision tree

Two time windows apply, both **binding-configurable** alongside
`transport_shape` on the seam binding row:

- `startup_grace_ms` (default **5000**) — the **startup grace** window,
  measured from the first TS packet observed. During this window the
  PAT-absence check (step 1) is **suppressed** — a cold-start stream
  that has not yet emitted its first PAT does not reject. Non-PAT
  shape checks (entry count, program-number mismatch, sentinel vs
  non-sentinel PMT) still run as soon as a PAT does arrive.
- `steady_state_pat_window_ms` (default **1000**) — the **steady
  state** window, used only after the first PAT has been seen. PAT
  absent for this window = reject; the sentinel-vs-real PMT check
  (step 5) runs **only** in steady state.

For every TS packet window:

1. **PAT present? No** → **startup grace:** continue, no reject.
   **Steady state:** audit `program_feed_pat_absent`; reject. Fast.
2. **PAT entry count ≠ 1?** → audit `program_feed_pat_entry_count`;
   reject. Fast.
3. **PAT `program_number` ≠ `virtual_channel_id`?** → audit
   `program_feed_pat_mismatch`; reject. Fast.
4. **PAT `program_map_PID` = binding sentinel?** → **the expected
   PAT-without-PMT shape**. Continue to (6).
5. **Steady state only.** **PAT `program_map_PID` ≠ sentinel**, AND
   **no PMT seen on that PID within `steady_state_pat_window_ms`?** →
   audit `program_feed_pmt_missing_nonsentinel`; reject. **Fast** —
   this is the "bad" PAT-without-PMT that the PR #14 review flagged;
   the expected shape uses the sentinel, the bad shape points at a PID
   that then has no PMT. Suppressed during startup grace so that a
   cold-start non-sentinel PAT whose PMT has not yet arrived does not
   reject on the first packet.
6. **Video PID absent / PES malformed?** → audit `program_feed_video_bad`;
   reject.
7. **Audio PID absent / PES malformed?** → audit `program_feed_audio_bad`;
   reject.
8. **PCR absent / jitter out-of-spec?** → audit `program_feed_pcr_jitter`;
   reject.
9. **Codec off-pin?** → audit `program_feed_codec_mismatch`; reject.
10. **All pass** → accept window; forward elementary PIDs to `oob-mux`.

Every rejection is **fast** (within the 1 s window), and every
rejection is **audited** (an `oob-dac` `history_event` row with
`source = program_feed` per the seam note §1 audit rule).

## 5. Fixture pair for #175 — fail-fast comparison

#175 produces a **pair** of TS fixtures, committed under
`lab/captures/downlink-seam/` (new subdirectory, self-authored,
no third-party content, no key material — these are our own synthesized
loops):

**git-crypt status.** `lab/captures/downlink-seam/` is **plaintext**.
The fixtures are self-authored synthetic loops with no box-identifying
content and do not ride the §5 git-crypt tier. `.gitattributes` must
not attach `filter=git-crypt diff=git-crypt` to this folder.

- **Fixture A — `pat-sentinel-no-pmt.ts`**
  (the *expected* PAT-without-PMT shape).
  - PAT: one entry, `program_number = 1`, `program_map_PID = 0x1FF9`
    (sentinel).
  - Video PID `0x0100`: MPEG-2 MP@ML 480i, self-authored 10-second
    loop (SD; HD bench waits on ADR-014's §8 amendment).
  - Audio PID `0x0101`: AC-3 192 kbps.
  - PCR on `0x0100`, 40 ms interval.
  - No PMT, no CAT, no SI, no sentinel-PID payload.
  - Duration: 10 s.

- **Fixture B — `pat-plus-pmt.ts`** (the *complete* PAT+PMT shape, a
  conformance reference that `oob-playout` must also parse without
  stalling and must then **reject at step 5 of §4** because its
  `program_map_PID` is not the sentinel).
  - PAT: one entry, `program_number = 1`, `program_map_PID = 0x0102`.
  - PMT on `0x0102`: video `0x0100`, audio `0x0101`, PCR `0x0100`.
  - Elementary streams: same 10-second loop and AC-3 track as A.
  - Duration: 10 s.

**Analyze both with `tsduck analyze`:**

```sh
# Expected shape
tsp -I file lab/captures/downlink-seam/pat-sentinel-no-pmt.ts -P analyze --normalized -O drop
# Expect: 1 service in PAT, 0 PMTs, 1 video ES, 1 audio ES, PCR present

# Complete shape
tsp -I file lab/captures/downlink-seam/pat-plus-pmt.ts -P analyze --normalized -O drop
# Expect: 1 service in PAT, 1 PMT referenced at 0x0102, 1 video ES, 1 audio ES

# Byte-level service listing (both)
tstables --all-sections --invalid-sections --pid 0x0000 lab/captures/downlink-seam/pat-sentinel-no-pmt.ts
tstables --all-sections --invalid-sections --pid 0x0000 lab/captures/downlink-seam/pat-plus-pmt.ts
```

The CI job `tsduck analyze` (AGENTS.md §6 required-check list) runs
both invocations and asserts:
- A reports **PMT count = 0** and **sentinel PID = `0x1FF9`** in the
  PAT entry.
- B reports **PMT count = 1** and **PMT PID = `0x0102`** in the PAT
  entry.
- Neither reports CAT or SI.

## 6. Acceptance criteria for #175 (Backlog → Ready)

Before #175 may leave `Backlog`, the following must be true:

1. **This design note is accepted by Marshal.** Until then #175 stays
   Backlog (and this note is Proposed).
2. **ADR-006 is accepted.** The seam-note sits under an accepted ADR.
3. **Fixture pair committed** under `lab/captures/downlink-seam/`,
   self-authored, no third-party content, no key material, both
   10-second SD loops. HD fixtures wait on ADR-014.
4. **`oob-playout` parser skeleton** (in the authoring commit)
   implements the §4 fail-fast decision tree against both fixtures:
   A accepts at step 4, B rejects at step 5. No actual re-packetisation
   to `oob-mux` yet; that is #175's follow-up. The parser exposes
   `startup_grace_ms` and `steady_state_pat_window_ms` as
   binding-row fields alongside `transport_shape`.
5. **CI `tsduck analyze` check** covers both fixtures (same commit).
6. **Fixtures exercise both windows.** The #175 harness runs a
   **cold-start-ok** path (PAT absent for 2 s from first packet,
   under the 5 s `startup_grace_ms` default, with no reject) and a
   **steady-state-reject** path (PAT present then absent for more
   than `steady_state_pat_window_ms`, reject).
7. **lineup-CI and oob-dac save-path validators reject sentinel
   collisions.** A lineup row whose `video_pid`, `audio_pids`,
   `pcr_pid`, or `scte35_pid` equals `SENTINEL_NO_PMT_PID` (or any
   binding-row sentinel override) is rejected at save time and at
   `ops/lineup.yaml` schema CI; a test fixture in each validator
   covers the collision.
8. **No behaviour claim against any receiver.** #175 is a wire-side
   test; receiver-side verdicts live in ADR-015's scope.
9. **PO acceptance** records which of the §4 audit codes #175 ships
   (full list vs. minimum viable).

## 7. Cross-references

- **ADR-014** (SD/HD codec-pin amendment): the HD side of the scope
  pair; HD fixtures for #175 wait on Marshal pinning §8.
- **ADR-015** (non-DCT clear-QAM receiver as secondary oracle): the
  secondary-oracle lens on the same clear-tier TS; #175 does not need
  a receiver to pass.
- **ADR-006 D6**: this note is **consistent with**, and does not
  amend, decision (6). The sentinel-PID convention is the shape
  `oob-playout` reads *within* the ADR-006 contract; it does not change
  the contract.
- **PR #14** (Downlink draft): the architect review finding that
  flagged the PAT-without-PMT shape is resolved by **(a)** the sentinel
  convention in §2 and **(b)** the fail-fast tree in §4. The review
  finding itself stays with PR #14; this note is the spec it targets.
- **Issue #175**: the fail-fast comparison; this note is its design
  spec and acceptance-criteria source.

## 8. Not decided here

- Any ADR-006 amendment. If decision (6) changes shape — say, if
  Marshal rules that Downlink emits PMT after all — that is a new
  ADR, not an edit to this note.
- The sentinel PID's exact value. `0x1FF9` is the proposal default;
  Marshal may pin a different reserved PID, and the binding row may
  override it per install under the collision-check rule in §2.
- The `tsduck analyze` required-check wiring. The CI job already
  exists per §6's required-check list; the invocation lines in §5
  are proposed for a follow-up PR that adds the fixture pair.

## 9. Acceptance pins — Marshal, 2026-12-11

Marshal walked through the nine open determinations for this seam in an
orchestrator session on 2026-12-11 and pinned each. These supersede the
"Proposed" defaults wherever they differ; everything else in §§1–8 stands.

- **(1) ADR-006 accepted.** Status flipped Proposed → Accepted on the
  same date; the seam note sits under an accepted ADR, clearing
  acceptance-criterion #175.2.
- **(2) Seam shape path (b) confirmed.** Downlink emits PAT and the
  elementary PIDs; `oob-mux` composes PMT, CAT and SI downstream. This
  is the contract §2 already describes.
- **(3) Sentinel PID pinned to `0x1FF9`.** One bit of headroom away from
  the `0x1FFB` PSIP MGT neighborhood; supersedes the proposal default
  the earlier draft carried, and the initial `0x1FFE` draft that
  collided with `oob-mux` PID tests per r7 F7-1. Every reference in
  §§1–8 now reads `0x1FF9`. The `SENTINEL_NO_PMT_PID` constant name is
  unchanged; only its value moves.
- **(4) Fail-fast windows pinned.** `startup_grace_ms = 5000` and
  `steady_state_pat_window_ms = 1000` are the accepted defaults. Both
  remain binding-row fields; §4 still governs their behaviour.
- **(5) Fixture custody plaintext.** `lab/captures/downlink-seam/` is
  **plaintext**, not on the §5 git-crypt tier. §5 already records this;
  the acceptance confirms it.
- **(6) Validator work bundled under #175.** The `SENTINEL_NO_PMT_PID`
  constant in `crates/oob-mux/src/pid_plan.rs`, the pydantic lineup-CI
  collision validator, the `oob-dac` save-path collision validator, the
  `oob-playout` fail-fast parser, and both fixtures all ship in **one**
  PR under issue #175. No precursor PR splits the validator from the
  parser or the fixtures.
- **(7) Seam note accepted.** This note's status is flipped Proposed →
  Accepted by Marshal 2026-12-11 (orchestrator session determination;
  ADR-006 seam note design).
- **(8) ADR-014 stays Proposed.** No change to ADR-014's status. The
  HD seam pass waits on ADR-014 acceptance; **this acceptance covers
  SD only** (see scope note below).
- **(9) ADR-015 stays Proposed.** No change to ADR-015's status.
  Clear-QAM receiver scope waits on Marshal's model and policy call.

**Scope at the seam, this acceptance: SD-only.** HD seam work — HD
codec pin, HD PCR-jitter threshold, HD fixture pair — waits on ADR-014
pinning §8. #175's fixture pair is the SD pair in §5; an HD pair is a
later pass once ADR-014 lands.
