# ADR-006 — Downlink Seam and Station/Headend Split

- **Status:** Accepted — Marshal, 2026-12-11 (orchestrator session
  determination; ADRs are owner-accepted, AGENTS.md §14 step 10).
  Authored under Marshal's direction and the 20 rulings recorded in
  the "Owner direction on record" subsection below.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** the graphics-engine / master-control split explored in
  the oob-architect design review of 2026-12-08; Marshal's rulings of
  2026-12-09 that create a sister project **Downlink** on the station side
  and freeze the seam between it and Oob.
- **Builds on:** ADR-001 (reproduction basis, discovery order), ADR-002
  (runtime architecture — oob-mux as the clock master, the modulator
  adapter as the downstream seam per ADR-008), ADR-003 (one write path per
  repo; F6-4), ADR-005 (Console shell and applet contract); AGENTS.md §4
  (crate layout), §7 (closed-plant discipline), §8 (codec and PSI/SI
  constraints).
- **Does not decide:** Downlink's internal ingest pipe (SDI/IP capture);
  the Amiga-emulation implementation details for the Prevue backend (ADR-013);
  the Downlink repo's own gate numbering.

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- Sister repo name: *"I am calling it downlink because I like that name
  better"* — the station side that sends via uplink to the plant's
  downlink. **Downlink**.
- Clean split with the carve-out: *"all interactive box guides will be
  managed by Oob still"*.
- Prevue-style channel: *"Prevue is emulatable via Amiga so that could be
  worked into either stack. Probably live on oob side and take the data
  fed from Downlink to create the guide SOT."*
- Schedule DB lives in Downlink; `oob-playout` consumes it.
- Programming Director: hybrid — authoritative in Downlink; Oob gains a
  narrow **Trafficking overlay** applet (as-run reconciliation + SCTE-35
  cue inspection against lineup; writes only Oob-local trafficking state).
- VueGuide+ Studio stays Oob (narrowed board item #114).
- Prevue callsign slot is empty-and-optional per deployment; the Prevue
  renderer runs without one (blank strip or placeholder).
- PCR clock master: Downlink drives PCR; downstream modulator adapter
  honours it (SEM reclocks on its path, software QAM honours directly).
- Library/listings wire has three transports from day one: JSON/HTTPS
  pull (default), file-drop/rsync, FTP (Tribune TMS style; passive
  default, active opt-in per binding; anonymous allowed per binding).
- R12 fallback cache: **local file cache** of the Downlink listings feed
  with a TTL; derived cache is not a write path.
- PMT ownership: `oob-mux` assembles (path b of the architect
  recommendation on 2026-12-09); simpler now that ADR-007 removes DCII
  crypto from committed scope.
- Trafficking overlay is a new Console slot **C6**.
- Brand-skin slot stays Oob; Downlink supplies the asset.
- Shared role roster, independent gate stacks.

## Context

The draft "Oob Console & On-Air Graphics" work gathered concerns that do
not belong in the OOB plant: SDI/IP capture, program scheduling, a
theme-pack renderer, Master Control operator workflow, library/metadata,
listings authoring. Keeping those in Oob would collapse the station and
the plant into one program, break the closed-plant discipline (§7) by
pushing station-ops surfaces into the headend operator's console, and
bloat the admin API surface `oob-dac` has to validate.

A sister project — **Downlink** — carries the station-side work. Oob
stays the faithful lab headend: unit DB, OOB carrier, PSI/SI, code
download (CDL, clear), STARVUE return, VueGuide+ and interactive-guide
services. The seam must be narrow enough that neither side becomes a
hidden control plane for the other (F6-4, one write path per repo).

Forces at play:

- **Period fidelity.** Real cable stations emitted essence into a headend
  that handled PSI/SI. The seam should land where real plants put it.
- **One control plane each (F6-4).** Downlink's `dl-dac` holds station
  config; Oob's `oob-dac` holds plant config. No cross-repo write-back.
- **Interactive guides stay Oob.** VueGuide+ (feed carousel, Studio
  authoring), the R12 fallback grid, and the Prevue-style video guide
  channel renderer are box-facing and depend on Oob's PID plan, EMM
  provider IDs and PSI/SI wiring.
- **Codec pins (§8).** MPEG-2 MP@ML 480i video; AC-3 192–384 kbps or MP2
  audio. Pins are enforced at Oob ingest, regardless of what Downlink
  claims.
- **Three transports from day one.** The historical spread is
  JSON-over-HTTP, Tribune-style FTP, and file-drop/rsync; the wire
  abstraction presents one shape to consumers across all three.

## Decision

1. **The seam is at the modulator adapter, with three sideband wires and
   a fixed program-feed wire.** Downlink delivers content to Oob through
   exactly these four inbound contracts and nothing else. The
   2026-12-12 amendment adds one outbound-only Oob → Downlink report
   wire; it does not add a fifth Downlink → Oob content contract:

   1. **Program-feed wire (primary).** Downlink emits a **MPEG-2
      Transport Stream (188-byte TS packets)** carrying **PAT and the
      elementary-stream PIDs** (video + audio PES packetised inside TS,
      with PCR in TS adaptation fields of the PCR-bearing PID) for one
      virtual channel per PID set, targeted at `oob-playout`, which is
      the modulator adapter host (ADR-008). **PMT, CAT and SI are
      omitted on the wire;** `oob-mux` assembles PAT/PMT/CAT/SI into
      the TS Oob emits to the modulator adapter (decision 6). (PIDs
      and PCR are MPEG-TS header concepts; Downlink's wire is TS whose
      elementary PIDs carry PES, not raw PES.) PCR is driven by
      Downlink; the SEM reclocks on its downstream path; software QAM
      honours Downlink's PCR directly (ADR-008 clock-master note). The
      full binding shape is in `docs/architecture/downlink-seam.md` §1.
   2. **Library/metadata wire.** Read-only pull from Downlink exposing
      clip IDs, durations, parental flags, content-type tags and
      listings-level art blob references. Three transports, selectable
      per-install and per-binding in `oob-dac`:
      - **JSON/HTTPS pull** (default; versioned; OpenAPI-pinned on the
        Downlink side).
      - **File-drop/rsync** (offline-friendly; fixed on-disk layout
        documented in `docs/architecture/downlink-seam.md`).
      - **FTP** (Tribune TMS-shaped layout; **passive default**; active
        opt-in per binding; anonymous allowed per binding).
      The `oob-guide` consumer sees one stable record shape regardless of
      transport.
   3. **Listings-feed wire.** Same three transports, same consumer
      abstraction; produces the schedule grid
      (channel × time × program-id).
   4. **Lineup/VCM read-only mirror (Oob → Downlink).** Oob exposes
      `/lineup`, `/vcm` and brand-skin slot metadata read-only so
      Downlink can align channel numbers, carrier plan and on-air
      branding. Downlink never writes these.

2. **Clean split with the interactive-guide carve-out.**

   | Concern | Owner |
   | --- | --- |
   | Unit DB, enrollment, entitlements, EMMs (clear tier only per ADR-007) | Oob (`oob-dac`) |
   | OOB QPSK carrier, hunt-table, flowgraphs | Oob (`oob-mux`, flowgraphs) |
   | Code download (CDL clear per ADR-007; sacrificial-only lock) | Oob (`oob-cdl`) |
   | PSI/SI assembly, PID plan | Oob (`oob-mux`) |
   | Modulator adapter host, codec-pin enforcement | Oob (`oob-playout` + `oob-mod` per ADR-008) |
   | STARVUE/STARFONE return | Oob (`oob-starfone`) |
   | VueGuide+ feed carousel, R12 fallback grid, VueGuide+ Studio | Oob (`oob-guide`) — carve-out |
   | Prevue-style video guide channel renderer | Oob (`oob-guide-prevue`, pluggable backend per ADR-013) |
   | Brand-skin slot (ADR-003) | Oob; asset supplied by Downlink |
   | **Trafficking overlay applet (C6)** — read schedule + write Oob-local reconciliation state only | Oob Console |
   | **Operator Wall journey** (ADR-011) — poppable at `/wall` | Oob Console |
   | Library/clip store, transcoding to pinned codec | Downlink (`dl-library`) |
   | Program scheduling, Schedule DB (source of truth) | Downlink (`dl-schedule`) |
   | Theme-pack / render-job store (Downlink side) | Downlink (`dl-graphics`) |
   | Art Director / Programming Director / Master Control applets | Downlink Console |
   | Ingest (SDI/IP capture) | Downlink |
   | Station brand / callsign identity (optional slot) | Downlink |

3. **Schedule DB lives in Downlink.** `oob-playout` reads schedule rows
   and library IDs from the listings/library wires. Oob keeps a
   derived **local-file R12 snapshot cache** of the listings feed with a
   TTL so VueGuide+ and the Prevue renderer degrade faithfully when
   Downlink is offline (r3 F3-4). The cache is read-only, machine-
   generated and does not form a write path.

4. **One write path per repo (F6-4 reaffirmed).** Neither repo exposes a
   write endpoint the other calls. Downlink pulls lineup/VCM; Oob pulls
   schedule/library/listings. The Trafficking overlay (C6) reads schedule
   and writes only Oob-local reconciliation state — never the Downlink
   schedule.

5. **Codec-pin enforcement at Oob ingest.** `oob-playout` validates each
   program-feed input against §8 (MPEG-2 MP@ML 480i; AC-3 192–384 kbps or
   MP2 audio) at the ingest boundary, before any modulator adapter sees
   it. Off-pin content is rejected with an audit entry. HDMI-input
   modulators (ADR-008) take their input from `oob-playout`'s already-
   pinned output; pin enforcement is upstream of the adapter.

6. **PMT ownership — `oob-mux` assembles (path b).** Downlink emits
   a TS carrying PAT and the elementary PIDs (video and audio PES
   packetised inside TS; PCR in TS adaptation fields); `oob-mux` builds
   PAT/PMT/CAT/SI into the TS Oob emits (so the PAT Oob ships to the
   modulator is the one `oob-mux` composes, not Downlink's input PAT).
   ADR-007 removes CA descriptors from committed scope, so DCII-flavored
   PSI/SI reduces to clear-tier tables; the former G3 kill risk collapses.
   If a future custom-CA profile lands (ADR-007 reserved families), PMT
   assembly
   stays in `oob-mux`.

7. **Interactive guide data flow.** The Prevue-style video guide channel
   renderer is Oob-side with a pluggable backend (ADR-013). Data
   (listings, art, promos, callsign-slot string if set) comes from
   Downlink's listings/library wires. The on-air strip (callsign + time)
   travels across backends.

8. **Shared role roster, independent gate stacks.** Same role roster
   (AGENTS.md §13). Downlink gate stack numbers from G0 locally. Marshal
   or any authorized collaborator co-dispositions either stack.

9. **Prevue callsign slot is empty-and-optional.** A per-deployment
   string in `oob-dac`'s operator-identity bundle (ADR-011). The Prevue
   renderer runs **without a callsign** — it shows a blank strip or a
   placeholder string until the labber sets one. The project ships no
   callsign and sample scenario packs ship with the slot blank or a
   placeholder.

## Options considered

### Option A — Downlink seam at the modulator adapter (SELECTED)

| Dimension | Assessment |
| --- | --- |
| Period fidelity | High: station emits essence, headend builds PSI/SI |
| Complexity | Low–medium: one program-feed wire + three sideband wires |
| F6-4 conformance | Clean; no cross-repo write |
| Console scope | 5 primary + 3 overlays + 1 poppable wall under ADR-011 |

**Pros:** cleanly separates concerns, matches real-plant doctrine,
leaves PSI/SI with the CA-and-PID-plan authority (`oob-mux`), keeps
`oob-dac` the one control plane for the plant.

**Cons:** two repositories to govern; three library/listings transports
to maintain (mitigated by one consumer abstraction).

### Option B — Downlink emits full program TS with PSI/SI

Downlink would send a complete MPEG-2 TS; Oob would pass it through.
Rejected: puts PSI/SI assembly in the station (ahistorical), leaks Oob's
CA and PID-plan internals into Downlink (F6-4 violation in spirit), and
forecloses ADR-007's simplification.

### Option C — Single repo with a station subsystem

Rejected: breaks closed-plant discipline (§7), bloats `oob-dac`'s admin
API, collapses the Console journey budget.

## Consequences

- W4 narrows: `oob-playout` is a *consumer* of the schedule DB, not an
  author. The old "scheduler applet" slot in Oob Console is withdrawn and
  reappears in Downlink as Programming Director; see the ADR-002 and
  ADR-005 addenda.
- The new workstream fabric (W9, W10, W11, W-ops; Marshal's ruling 1,
  2026-12-09) is **not** folded into W2/W3/W6/W7. ADR-006 scopes the
  Downlink seam; the new workstreams land under their own ADRs (ADR-008
  through ADR-013).
- The Console budget is **5 primary + 3 overlays + 1 poppable wall** (Marshal, ruling 3, expanded 2026-12-09, reshaped 2026-12-12 — see the ADR-005 2026-12-12 addendum for the authoritative primary set). The 2026-12-12 primary set is **Fleet Operations, VueGuide+ Studio, Master Control, Customer Manager, Firmware Prefs**; Programming Director is retired from the primary set and its surfaces fold into Master Control (lineup/VCM) and VueGuide+ Studio (guide mapping). Overlays: Trafficking (C6), Art Director (theme-pack generator, ADR-013), and the virtual-box Emulator applet (ADR-009 D5). Poppable wall: Operator Wall at `/wall` (ADR-011).
- Three transports grow `oob-guide` a transport-agnostic record-fetching
  abstraction behind one trait; three transport implementations each have
  their own integration tests. FTP integration gets a dedicated capture
  at `lab/captures/downlink-ftp/` once Downlink is standing (§2,
  box-as-oracle, extended to wire-as-oracle for Downlink).
- `oob-dac` grows read-only endpoints for lineup/VCM/brand-skin metadata,
  versioned, OpenAPI-pinned. New tables: `remote_library_binding` and
  `remote_schedule_binding` capturing the transport choice (JSON/rsync/FTP),
  credentials-by-reference (FTP anonymous or named account), and TTL
  settings for the R12 cache.
- A G0.5 exit item lands with this ADR: `docs/architecture/downlink-seam.md`
  — the seam design note. Same-commit with this ADR per AGENTS.md §3.
- F6-4 is reaffirmed; the Trafficking overlay (C6) never crosses the
  seam.

## To revisit

- The FTP file layout (Marshal's confirmation on Tribune TMS shape is
  recorded in ruling 17). Alternative schemas may be added later as new
  binding profiles.
- Whether a push mode (e.g., webhook-style notifications) ever joins the
  three pull transports. Not in scope here; would require a new ADR.
- Rust record shape exposed by `oob-guide-consumer` once the first
  Downlink smoke test is captured.

## Action items

1. [x] Marshal accepted this ADR on 2026-12-11; the downstream ADRs in this batch
   (ADR-007 through ADR-013) and the addenda to ADR-002, ADR-003 and
   ADR-005 land in the same commit.
2. [ ] oob-architect: `docs/architecture/downlink-seam.md` design note
   (same commit with this ADR; names the three transports' on-the-wire
   shapes and the TS/PES/PCR program-feed contract).
3. [ ] oob-po: shape the Oob-side seam-consumer issues (program-feed TS
   ingest with §8 codec-pin enforcement; three-transport library/listings
   consumer; Prevue renderer host; Trafficking overlay C6 applet;
   `remote_library_binding` / `remote_schedule_binding` table).
4. [ ] oob-po: when Marshal creates the Downlink repo, hand over the
   bootstrap prompt prepared on 2026-12-09.
5. [ ] Downlink (after creation): **inherits the Master Control
   mockups**. The current RF fixture in those mockups conflates OOB
   signaling and in-band program QAM (F-DES-11, Oob r1); Downlink's
   design redoes it against a valid in-band J.83 Annex B channel
   (Marshal, 2026-12-10, PR #168 design-conflict walk-through).

## Amendment — 2026-12-12 (Marshal, orchestrator session 2026-12-12)

This amendment extends Decision 1 by adding a **fifth seam wire** —
the only extension this batch makes to ADR-006. The seam is now at
the modulator adapter with three sideband wires (library/metadata,
listings-feed, lineup/VCM mirror), a fixed program-feed wire, **and**
one outbound-only monthly report wire from Oob to Downlink. F6-4
holds: `upstream-report` is the only Oob → Downlink *write*
direction in the seam; it carries no operational state, and Downlink
cannot mutate Oob state through it.

### Fifth seam wire: `upstream-report`

- **Name:** `upstream-report`.
- **Direction:** Oob → Downlink, **outbound-only**.
- **Shape:** one-way **monthly rollup** delivered as a **file drop**
  with two companion artefacts — **CSV** (one row per report line,
  for spreadsheet handling) and **XML** (NCTA-style per-event detail
  attachment). Exact field set lands with the first capture under
  `lab/captures/downlink-upstream-report/` on the first Downlink
  stand-up (same oracle rule the other four wires follow per
  AGENTS.md §2).
- **Cadence:** **monthly rollup default**. Out-of-cycle emission
  requires **owner-role + a short-lived confirmation token** (F6-10)
  — a destructive-class operation because it names the plant's rate
  and churn posture outward.
- **Coverage:** PPV license fees, per-package carriage counts,
  subscriber churn totals (all computed off the ADR-011 2026-12-12
  amendment's entity set — `invoice_line kind=ppv`, `subscription`,
  `subscriber` churn transitions).
- **F6-4 (one write path per repo).** Oob writes outbound; Downlink
  stores **receipt metadata append-only**. There is **no write-back
  path from Downlink**: Downlink cannot update, reject or acknowledge
  an Oob-written report in a way that mutates Oob state. This is the
  **only** Oob → Downlink *write* direction in the seam, and it
  carries **no operational state** — lineup, library, listings,
  theme-pack editorial and station authority remain
  Downlink → Oob read-only or Downlink-internal. One-way carriage
  counts out to Downlink are a reporting artefact, not a shared
  schedule.
- **Transport.** **File drop or rsync** baseline, mirroring the
  default/offline-friendly transport ADR-006 D1.2 and D1.3 use for
  the library/metadata and listings-feed wires. JSON/HTTPS is not
  required for this wire; adding another transport later is a
  separate ADR.

The seam contract in
[`docs/architecture/downlink-seam.md`](architecture/downlink-seam.md)
is extended in the same commit with a new section documenting this
wire's on-the-wire shape. `docs/facts.yaml`'s `sister_project.seam_wires`
list grows one entry (`upstream_report_outbound`) in the same commit.

### Table update (Decision 2, "Clean split with the interactive-guide
carve-out")

A new row is read into Decision 2's owner table by this amendment
(the table itself is not rewritten here; the fifth wire's owners are
listed below for traceability):

| Concern | Owner |
| --- | --- |
| Upstream-report monthly rollup (PPV fees, carriage counts, churn) | Oob (`oob-dac` writes outbound; Downlink receives append-only) |
