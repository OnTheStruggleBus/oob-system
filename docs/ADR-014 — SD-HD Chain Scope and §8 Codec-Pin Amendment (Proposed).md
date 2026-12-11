# ADR-014 — SD/HD Chain Scope and §8 Codec-Pin Amendment

> **Split of work:** ADR-014 covers HD ingest/codec scope; ADR-015
> covers secondary-oracle policy. Issue #174 has one acceptance
> criterion per ADR.

- **Status:** Proposed — oob-architect, 2026-12-11 (for Marshal's
  acceptance; ADRs are owner-accepted, AGENTS.md §14 step 10). Draft
  only. Nothing in this ADR is self-passed, no gate is declared, no
  §8 pin is edited by this ADR — amending §8 is Marshal's job once he
  accepts the proposed scope.
- **Date:** 2026-12-11
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** Marshal's verbatim scope on 2026-12-11 — "Support a
  2001–2005 closed-lab SD/HD chain, including early HD DCT boxes,
  standalone in-the-clear QAM receivers, and optional retired hardware.
  Oob owns program-feed ingest validation, downstream PSI/SI, QAM/RF,
  box-facing verdicts, and cable-wide EAS plant behavior. Downlink owns
  station feed production and station-program interruptions." The
  "SD/HD chain" portion of that scope is in front of §8's current
  SD-only codec pin.
- **Builds on:** AGENTS.md §1 (milestone/feature authority — only
  Marshal authorizes scope changes), §2 (box-as-oracle), §3 (same-commit
  docs rule), §8 (pinned codec profile); ADR-006 §1 (program-feed wire —
  Downlink delivers an MPEG-2 TS whose elementary PIDs the modulator
  adapter re-timed); ADR-006 D5 (codec-pin enforcement at `oob-playout`
  ingest); ADR-007 (DCII scope correction — clear tier only); F6-3
  (insertion-bandwidth budget, ~1000 Kbps for DAC traffic, classes
  C0–C5). Pairs with ADR-015 on the non-DCT clear-QAM receiver as a
  secondary oracle.
- **Does not decide:** any codec newer than MPEG-2. H.264/AVC and HEVC
  stay out of scope. The clear-tier **playout** for the SD lineup is
  unchanged (it keeps its 480i pin). The exact HD bitrate ceiling,
  profile level, audio bitrate range, and caption carriage **are
  owed to Marshal** — this ADR enumerates the questions, not the
  answers. No HD receiver support is claimed by this ADR (ADR-015
  handles the secondary oracle; a DCT-side HD box claim still needs a
  capture under §2).

## Owner direction on record

Marshal, orchestrator session 2026-12-11 (verbatim, relayed by oob-pm):

> "Support a 2001–2005 closed-lab SD/HD chain, including early HD DCT
> boxes, standalone in-the-clear QAM receivers, and optional retired
> hardware. Oob owns program-feed ingest validation, downstream PSI/SI,
> QAM/RF, box-facing verdicts, and cable-wide EAS plant behavior.
> Downlink owns station feed production and station-program
> interruptions."

Marshal has authorized **scope**. He has not pinned HD codec parameters.
This ADR converts the scope into a proposed §8 amendment with the HD
numbers as questions, for Marshal to pin before any build work is
scheduled.

## Context

AGENTS.md §8 today pins:

> "MPEG-2 MP@ML 480i only for video (AC-3 192–384 kbps or MP2 audio);
> the fleet decodes nothing newer. ffmpeg lint runs in CI."

That pin was correct when the committed fleet was DCT2000-class only.
Marshal's 2026-12-11 scope widens the committed fleet to a
**2001–2005 SD/HD chain**: early HD DCT boxes, standalone clear-QAM
receivers, and optional retired hardware. The committed fleet is
pinned at acceptance time (see "Decision owed to Marshal" question
10); until Marshal enumerates the models, this ADR speaks in terms of
*class* (early HD DCT) rather than model. Early HD boxes of that
period decode **MPEG-2 MP@HL** (Main Profile, High Level) at
1920×1080i or 1280×720p with AC-3 audio. SCTE 40 (digital cable
service multiplex) / SCTE 142 (MPEG-2 HD service encoding guidance) /
A/65 (PSIP) govern cable; operator practice in 2001–2005 capped
per-service HD MPEG-2 at roughly 15–19 Mb/s. The ADR pins the
per-service ceiling by operator practice, not by a standard document.
The **multiplex ceiling** on an RF channel is the J.83 Annex B 256-QAM
payload (≈38.8 Mb/s per RF channel). No early-HD DCT of that era
decodes H.264/AVC. Nothing in the 2001–2005 window asks for HEVC.

Three CI jobs today enforce the SD pin: the ffmpeg lint referenced in
§8, `oob-playout`'s ingest validator (ADR-006 D5), and the pydantic
schema CI on `ops/lineup.yaml`. Promoting HD to a *permitted* ingest
profile — not a replacement for SD — needs:

1. An §8 amendment accepted by Marshal (rule 1/§1 authority).
2. A second row in the codec-pin table at the ingest validator.
3. A bandwidth review named as a dependency (see Forces below). HD
   program TS is in-band on the QAM 256 carrier; F6-3 covers the
   separate OOB QPSK DAC insertion budget. The two are distinct.
4. A capture-first evidence plan (§2): no HD receiver behaviour claim
   lands without a capture from a DCT-class fleet box, same as the
   current SD discipline.

Nothing here changes HRC/STD, Annex B (DCII mode), the 860 MHz box
tuner ceiling (SEM 861 MHz headroom), DCII-flavored PSI/SI, EMM
provider IDs `0x0000`/`0x0001`, or the OOB QPSK carrier plan.

Forces:

- **Period fidelity.** 2001–2005 is the HD-into-cable window. Supporting
  SD-only across that window is ahistorical for the early HD fleet.
- **Codec floor, not ceiling.** The permission is to decode MPEG-2 at
  HL, not to accept newer codecs. Keeping the ceiling at MPEG-2 is the
  entire point of the pin.
- **Ingest gates everything.** ADR-006 D5 puts pin enforcement at
  `oob-playout`. Admitting HD is a validator change, not a modulator
  change; ADR-008's modulator trait is codec-agnostic.
- **Budget honesty — carrier distinction first.** HD program TS is
  in-band on the QAM 256 carrier (≈19 Mb/s per service against a
  ≈38.8 Mb/s QAM payload ceiling). F6-3 governs the OOB QPSK DAC
  insertion budget (~1 Mb/s C0–C5), not in-band TS. The two are
  separate budgets; neither replaces the other. The per-QAM payload
  review (see Decision 7 below) is a question for Marshal to cost.

## Decision (proposed)

1. **Admit MPEG-2 MP@HL as a second permitted ingest profile**, in
   parallel with the existing MPEG-2 MP@ML 480i profile. SD stays the
   default where the lineup row does not say otherwise. Nothing newer
   than MPEG-2 is admitted.

2. **Codec-pin table at `oob-playout` ingest grows one row.** The pin
   is now a *table*, not a single value:

   | Profile ID (proposed) | Video | Resolution / cadence | Audio | Scope |
   | --- | --- | --- | --- | --- |
   | `mpeg2_mp_ml_480i` | MPEG-2 MP@ML | 720×480i @ 29.97 | AC-3 192–384 kbps or MP2 | SD lineup (unchanged) |
   | `mpeg2_mp_hl_1080i` (owed) | MPEG-2 MP@HL | 1920×1080i @ 29.97 | AC-3 (bitrate owed) | HD lineup (if Marshal pins) |
   | `mpeg2_mp_hl_720p` (owed) | MPEG-2 MP@HL | 1280×720p @ 59.94 | AC-3 (bitrate owed) | HD lineup (if Marshal pins; may be deferred) |

   The validator rejects off-pin ingest with an audit entry on
   `history_event`, matching ADR-006 D5.

3. **ADR-006 program-feed wire is unchanged.** Downlink still emits
   188-byte TS with PAT and the elementary PIDs; `oob-mux` still
   assembles PAT/PMT/CAT/SI downstream (ADR-006 D6). The HD admission
   is a codec-profile question inside the TS payload, not a seam
   question. See the ADR-006 seam note (same-commit) for the
   PAT-without-PMT reconciliation that #175 benches.

4. **F6-3 recost named as a dependency.** This ADR does **not** propose
   new class-budget numbers. F6-3 is strictly the **OOB QPSK** DAC
   insertion budget, not the in-band program-TS budget. It names the
   recost — "what does any ride-along SCTE-35 cue traffic the
   Trafficking overlay inspects imply for the C0–C5 budget split?" —
   as a dependency owed to SUB-B before any HD bench work is
   scheduled. HD program-TS bitrates sit on the QAM 256 carrier, not
   on the OOB QPSK carrier, and are governed by Decision 7 below.

5. **Clear tier only.** ADR-007 removed DCII crypto from committed
   scope. HD services under this ADR are clear-tier. No encrypted-tier
   claim lands through this ADR.

6. **§8 amendment proposed, not made.** This ADR proposes replacing
   the first bullet of AGENTS.md §8 with text of roughly this shape
   (Marshal's wording prevails; numbers in angle brackets are the ones
   owed to Marshal under "Decision owed to Marshal" below):

   > "MPEG-2 only for video. Permitted profiles: MP@ML 480i (SD) with
   > AC-3 192–384 kbps or MP2 audio, and MP@HL \<1080i / 720p\> (HD)
   > with AC-3 at \<HD bitrate range\> — the 2001–2005 fleet decodes
   > nothing newer. ffmpeg lint and `oob-playout` ingest enforce both
   > profiles."

   The amendment to §8 itself is Marshal's edit, after he accepts this
   ADR; agents do not touch §8 (per the task's constraint).

7. **Per-QAM payload-sum validator.** `oob-dac` save-path and
   `ops/lineup.yaml` schema CI sum the per-service bitrates sharing
   one RF carrier and reject when the sum exceeds the J.83 Annex B
   256-QAM payload ceiling (≈38.8 Mb/s) minus a PSI/SI reserve.
   Service bitrate = the codec-pin ceiling for the service's profile
   (SD or HD) until a fixed-CBR or statmux bitrate is pinned on the
   lineup row. The PSI/SI reserve percentage of QAM payload, and
   whether service bitrate is fixed CBR or statmux, are both owed to
   Marshal under "Decision owed to Marshal" below.

## Options considered

### Option A — Admit MP@HL alongside MP@ML (SELECTED PROPOSAL)

Adds a second permitted profile. Keeps the ceiling at MPEG-2. Honours
the 2001–2005 fleet span. Keeps ADR-006 and ADR-008 untouched.

**Pros:** faithful to the window Marshal named; minimal seam churn;
one validator-table row; F6-3 recost is well-scoped.

**Cons:** two permitted profiles double the ingest-fixture matrix;
HD content-authoring takes more CPU than SD (same-commit docs rule
means we also commit a sample HD loop, which is a bigger file — needs
Git LFS or a seam-exported loop).

### Option B — Keep SD-only, bench HD externally

Rejected: contradicts the 2026-12-11 owner scope. Early-HD DCTs then
never see in-band HD from Oob; the chain Marshal asked for does not
exist in-repo.

### Option C — Admit H.264/AVC "to future-proof"

Rejected: outside the 2001–2005 window; no fleet box of that era
decodes H.264. The ceiling is the pin.

## Consequences (if accepted)

- AGENTS.md §8 grows a second permitted profile row (Marshal edits §8).
- `oob-playout` ingest validator grows a codec-profile *table* and a
  per-virtual-channel binding field `codec_profile` already present in
  the ADR-006 seam-note binding row; the enumerated values grow.
- `ops/lineup.yaml` gains per-row HD-vs-SD declarations; its pydantic
  schema and the lineup-consistency CI gain cases.
- `docs/Encoding & Transport Specification — mini-headend.md` grows an
  HD section — same-commit with the first HD-bench work, not with this
  ADR (this ADR is design only).
- A new runbook entry (one minimum per gate) will land when the first
  HD bench attempt runs; it is not written yet.
- F6-3 recost is listed as SUB-B dependency before any HD bench is
  claimed (oob-pm classification permitted planning but not bench or
  impl).

## Non-goals

- No codec newer than MPEG-2 is authorized.
- No HD receiver behaviour claim is made in this ADR. Early-HD DCT
  behaviour is only claimed with a capture under §2.
- The SD **clear-tier playout** is unchanged. SD lineups stay 480i.
- EAS carriage is Marshal's domain (his 2026-12-11 scope names
  "cable-wide EAS plant behavior" as Oob-owned); EAS wire format is a
  separate ADR after Marshal pins HD.

## Decision owed to Marshal

The following are **questions for Marshal to pin** before this ADR
leaves Proposed. Each has a default below in square brackets, but the
default is the author's best-guess only; Marshal names the pin.

1. **HD profile.** Confirm MPEG-2 Main Profile at High Level
   (MP@HL). (default: MP@HL)
2. **HD cadence.** 1080i @ 29.97 only, 720p @ 59.94 only, or both?
   (default: 1080i first; 720p deferred to a later ADR unless Marshal
   wants both admitted now)
3. **HD per-service bitrate ceiling.** 15 Mb/s? 17 Mb/s? 19 Mb/s?
   Pin by operator practice (SCTE 40 / SCTE 142 / A/65 govern the
   service multiplex; no standard pins the ceiling). (default: 19 Mb/s)
4. **HD audio profile.** AC-3 only at what bitrate range? (default:
   AC-3 192–448 kbps, matching cable practice; no MP2 for HD)
5. **Caption carriage.** EIA-608 in the MPEG-2 video user-data only,
   EIA-708 in cable-formatted user-data, or both? (default: EIA-608
   first; EIA-708 deferred to a caption ADR)
6. **PCR jitter / buffer model.** Carry the SD numbers forward or
   state a different HD figure? (default: same as SD)
7. **Whether 720p ships at all** or 1080i is the only HD cadence.
   (default: 1080i-only in v1)
8. **F6-3 recost owner.** SUB-B dependency? Who costs it, and does
   it block HD bench work in #174? (default: SUB-B costs it before
   #174 leaves Backlog)
9. **§8 amendment wording.** Marshal edits §8 himself; the amendment
   bullet above is a proposal, not a patch.
10. **Committed fleet.** Which DCT HD box types enter the committed
    fleet under this ADR? Enumerate by model + firmware image id.
    Candidate models to pick from (architect does not pick): DCT6208,
    DCT6412, DCT3416, DCT1700 HD. `ops/units.yaml` grows a row per
    committed model, in the same commit as the §8 edit.
11. **PSI/SI reserve percentage of QAM payload.** The payload-sum
    validator in Decision 7 subtracts this reserve from the ≈38.8
    Mb/s QAM payload ceiling. Candidate 5–10%. (default: 8%)
12. **Statmux posture at ship.** Fixed-CBR per service on day one,
    or statmux earlier? The payload-sum validator uses the codec-pin
    ceiling until this is pinned. (default: fixed-CBR day one;
    statmux as a follow-up ADR.)

## Addressed issues

- #174 — HD ingest + clear-QAM design (Backlog; this ADR is the design
  side of it). Nothing in this ADR schedules its bench; that is on
  Marshal and oob-pm after acceptance.

## Action items

1. [ ] Marshal: accept, amend, or reject; pin the HD codec questions
   listed in "Decision owed to Marshal"; edit AGENTS.md §8 when ready.
2. [ ] oob-pm: once Marshal pins, update #174's acceptance criteria
   against the pinned numbers and schedule F6-3 recost under SUB-B.
3. [ ] oob-architect: once §8 is amended, add the second codec-pin
   row to `docs/Encoding & Transport Specification — mini-headend.md`
   in the same commit as the first HD ingest-validator change.
4. [ ] oob-dev-core: *not yet* — build is blocked until §8 is amended.
