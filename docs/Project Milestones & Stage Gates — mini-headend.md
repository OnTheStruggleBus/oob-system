# Project Milestones & Stage Gates — mini-headend

*2026-11-22, rev 2. Companion to the Reproduction Plan (workstreams, risk)
and the Project Overview (orientation). This document is the project's
operating contract: what the milestones are, what it takes to pass each one,
and what tools we use to get there. Marshal asked for three things on
2026-11-22 — dev tool stack in the doc scope, project milestones, stage
gates — and this file is all three. Rev 2 folds in the 2026-11-22
dispositions: adversarial reviews r3 (×11), r4 (×8), r5 (×14) all accepted
by Marshal; amendments noted per finding below.*

## 1. How stage gates work here (the operating agreement)

1. **Every milestone ends at a gate.** A gate is not a date; it is an
   evidence pack plus a review. Work does not "finish," it *passes*.
2. **Gates are owner-dispositioned.** Marshal reviews the evidence pack and
   declares one of three outcomes:
   - **PASS** — exit criteria met, milestone closed.
   - **PASS-WITH-DELTAS** — exit criteria met, but the review produced
     findings; they are logged (F-numbered, like the adversarial reviews)
     and tracked to disposition. The milestone stays closed.
   - **HOLD** — exit criteria not met. The gate review states exactly what
     is missing; work continues against that list. A HOLD on a gate whose
     kill criteria are implicated triggers the kill-criteria check (rule 5).
3. **Entry criteria are enforced.** A workstream does not start a milestone
   whose entry criteria are unmet. Example, already on the books: W6 (code
   download) may not start before D0 flash restore is verified (r3 F3-3).
4. **Review depth scales with the gate.** Major gates (G1, G6) get a full
   written adversarial review in the r1–r4 format. Minor gates get a
   checklist review against this document. Any gate can be escalated to a
   full review if the checklist surfaces something structural. (G3 is
   retired per the 2026-12-09 scope correction — ADR-007.)
5. **Kill criteria are re-checked at every gate**, not just where they
   first apply. **The former FPK kill criterion is retired per ADR-007
   (2026-12-09 scope correction);** the project's committed definition of
   done is clear-tier (M2 + M4 + M5). No active kill criterion is on the
   books at this revision.
6. **The evidence pack is commits.** Every gate tags the repo
   (`gate/g1`, `gate/g2`, …). Box-visible evidence (d-screen scrapes,
   camera OCR, counter logs) is attached as files in `lab/captures/`,
   referenced from the tag message. A claim without a capture is not
   evidence — the box is still the referee.
7. **Tiered exits where defined.** M1 has a core tier and a full tier
   (r3 F3-8); passing core unlocks W4 staging, full closes G1.
8. **Passed gates stay passed.** The nightly canary (once it exists)
   guards regressions; canary red for >3 consecutive nights reopens the
   highest milestone the failure touches, and the fix goes through that
   gate again. A night stopped by a bench problem, or by a box that lost its
   memory, is not red, and not green either. It pauses the red count and does
   not reset it (§2.2).
9. **No gate passes with stale docs.** Documentation is a build artifact
   (Marshal's directive, 2026-11-22 — see §8): every gate's evidence pack
   includes the updated human-readable documentation — mdBook build green,
   protocol doc current, runbook entry written. If the docs don't say how
   it works, the milestone isn't done.

## 2. The milestone & gate map

| Gate | Milestone | One-line definition | Review | Status |
| --- | --- | --- | --- | --- |
| **G0** | M0 — Foundations | Documentation base built; manuals mined; plan + ADR current | checklist (retroactive) | **PASS** (historical) |
| **G0.5** | M0.5 — PHY ready | OOB transport understood and reproducible on the bench | checklist | open |
| **G1** | M1 — First connect | A box enrolls and reaches `E 00` from our stream alone | **major (adversarial)** | open |
| **G2** | M2 — Clear tier | Boxes tune and decode live services from the SEM | checklist | open |
| **G3** | — | — | — | **retired** (2026-12-09 scope correction — ADR-007; not issued) |
| **G4** | M4 — Code download | A download campaign lands and rolls back safely | checklist + drills | open |
| **G5** | M5 — Return path (STARVUE) | A box answers a poll end-to-end | checklist | open |
| **G6** | M6 — Period experience | The 2001 living-room: guide populated, ops polished | **major (adversarial)** | open |

Enabling tracks (§4) have their own mini-gates and feed the entry criteria
above. Console phases C0–C5 and Interconnect phases R0–R5 inherit these
gate rules (§5).

### 2.1 Return path ruling (Marshal, 2026-12-25)

Marshal ruled in the orchestrator session of 2026-12-25:

- Asked whether the return path (M5) is committed or a stretch goal,
  alongside a question about the upstream channel issue: "yes, write up the
  upstream channel assignment issue should be committed as its needed for the
  boxes to talk back to the headend".
- The orchestrator then recommended that G6 not wait for the return path, with
  M5 still having to pass before the project counts as done, and that STARFONE
  stay stretch, with the modem call dropped from G5. He replied: "go with both
  recommendations".
- On the fleet: "I don't have any boxes that use the physical modem for
  starfone only OOB return path".

What follows from it:

1. **M5 / G5, the STARVUE RF return, is committed.** It is part of the
   definition of done (M2 + M4 + M5).
2. **G6 does not depend on G5.** G6 may pass first. The project is not done
   until M5 has passed too.
3. **STARFONE, the phone return (`oob-starfone`), stays stretch, as S1.** G5
   no longer requires a modem call, because nothing in the fleet can exercise
   one. STARFONE is not retired. It has no hardware to test it on.

The fleet statement is the owner's word, not census evidence. The census (E3,
§4) is still open and has not confirmed it.

**Committed does not mean scheduled.** The G5 entry criteria, the
entry-criteria rule (§1 rule 3) and the hold on work past the G1 entry
criteria until G0.5 closes (AGENTS.md §1) all still apply.

### 2.2 Nightly canary rulings (Marshal, 2026-12-25)

The design note on #215 put four recommendations to Marshal. In the
orchestrator session of 2026-12-25 he replied "accept all 4 recs". What he
accepted:

1. **Transmitter overnight.** It may stay on overnight once someone has
   checked the plant and started it, with a weekly leakage sweep. It must not
   restart itself after a crash while nobody is there.
2. **Dummy load.** The dummy-load test happens at setup and after every
   change, not every night. This is how r6 F6-8's "dummy-load path verified
   before keying" is read for the canary.
3. **Bench problems.** A night stopped by a bench problem does not count
   toward reopening a milestone. It is not a good night either, and more than
   three in a row are raised with him the same day. This is how gate rule 8 is
   read.
4. **Lost memory.** If a box loses its memory, the check stops and calls him
   instead of repairing it.

On 2026-12-26, also in the orchestrator session, he settled the two counting
questions that were still open:

5. **A bench problem between red nights: "pause".** The option as put to him:
   "Pause: the count carries on where it left off". The night adds nothing to
   the red count and does not reset it. Two red nights, a bench problem, then
   two more red nights make four, so the milestone reopens.
6. **A night when the box loses its memory: "bench problem".** The option as
   put to him: "Treat it like a bench problem: it isn't a good night, but it
   doesn't count toward reopening a milestone." It pauses the red count in the
   same way. The check still stops and calls him (ruling 4).

**These settle the design, not the build.** The canary is still post-M1: the
build waits for G1 to pass and for Marshal's separate authorization (#215).
The closed-plant rules (AGENTS.md §7) are unchanged.

**From the #215 design, not a ruling:** the canary has no means of starting
the transmitter; a person does that.

**Open, for Marshal:** whether a bench-problem or lost-memory night restarts
the G6 run of seven green nights or only pauses it. Ruling 5 is about the red
count only.

## 3. Gate-by-gate detail

### G0 — Foundations (M0) — PASSED

- **Exit (met):** `docs/protocol/` seeded from the manuals; Reproduction
  Plan current; ADR-001 lineage maintained; estate survey done (SEM in
  hand, fleet identified).
- **Evidence:** the document set in the Overview's document map.
- **Note:** passed retroactively when this gate system was adopted;
  recorded here so the register is complete.

### G0.5 — PHY ready (M0.5)

- **Entry:** buy list items 1–2 in hand (OOB SDR, F3-7 RF chain), **except
  the bandpass filter, for stage 1 of
  [#224](https://github.com/OnTheStruggleBus/oob-system/issues/224)**.
  - *What it allows:* stage 1 measures the radio alone, into a closed dummy
    load only, under the conditions in #224. Its results say which filter to
    buy.
  - *What it does not:* the filter **stays required for stage 2, for every
    other transmission, and before any box or plant is connected**. The rest of
    this entry rule is unchanged, and this is not a go-ahead to transmit.
  - *Marshal's words, 2026-12-26:* asked whether this exception may be added
    here, he answered "Fix the test to figure in the filter after and I have a
    V3c RTL SDR". Reading that as a yes is the orchestrator's reading. He
    confirms it by merging the pull request that adds this text (#229).
- **Exit:**
  - O7 is **non-gating** (ADR-001 §4, Marshal's 2026-12-11 pivot to
    structure-guided construction): SCTE 55-1 acquisition is a later
    cross-check, no longer an M0.5 exit criterion. The PHY-oracle
    decision still gets documented with its consequences (r3 F3-1
    timebox).
  - GNU Radio flowgraph passes a loopback BER test at 1.024 Msym/s.
  - Chosen hunt-table carrier (104.2/110.25 class) measured through the
    F3-7 chain into a dummy load; level log committed (r4 F4-1 metering).
  - OOB TX committed as a **set of radios** — ADALM-Pluto (range-hacked at
    the hunt carriers), HackRF One clone, LibreSDR and, since 2026-12-26, the
    B220 — with the **primary chosen at this bench by the F4-1 level log**
    (r4 F4-1 metering). This implements Marshal's 2026-11-23 hardware-option
    delta, which replaces the earlier HackRF-primary pin, and his 2026-12-26
    ruling on the B220 and the labels *supported* and *tested* (AGENTS.md §0).
    **No radio is tested today, and the B220 is not yet supported** (#230);
    [the label table](Hardware%20Acquisition%20List%20—%20mini-headend.md#oob-tx-radios-authorized-supported-tested) has each
    radio. The r4 F4-1 record is unchanged and not dispositioned here. ADR-002
    records the same deltas.
  - **Mux ↔ PHY pull seam proven (r6 F6-2, ADR-002):** a 24 h loopback
    run with the flowgraph pulling from the pacer (stub allowed), **zero
    pull underruns**, and the **null ratio logged**.
  - **Docs scaffolding exists (r5 F5-10):** mdBook scaffold (`book.toml` +
    `SUMMARY.md` generated from the doc map) builds `docs/` in CI, the
    broken-link check fails the build, and the utoipa drift-check job stub
    is wired. Gate rule 9 is unenforceable until this exists, so it is a
    pre-G0.5-exit task.
- **Evidence:** flowgraph commit + BER log; level log; O7 record (non-gating) in
  `docs/protocol/phy.md`; 24 h loopback log (underrun count, null ratio);
  green doc-site CI run (jobs `mdbook (link check)`, `docs facts`,
  `openapi drift` (a stub until Slice D); scaffold: `book.toml`,
  generated `docs/SUMMARY.md`, `ops/docs-*`), whose `doc-site-<sha>`
  artifact is the site Marshal attaches to `gate/g0.5`.

### G1 — First connect (M1) — MAJOR GATE

- **Entry:** E1 capture rig operational (§4); G0.5 passed; W2 skeleton
  emits a valid null-stuffed stream; **git-crypt initialized (r5 F5-11)** —
  `.gitattributes` covers `lab/captures/**` and `ops/secrets/**`, a canary
  secret file renders as ciphertext on GitHub, and Marshal has escrowed the
  key offline. The first box captures land at G1 and must be born
  encrypted.
- **Exit (tiered, r3 F3-8):**
  - *Core tier:* sacrificial box reaches `E 00`; d 02 shows data activity
    and carrier lock; `PID 1 received`; enrollment sequence executed in
    the documented order — factory-init → unit-creation → connect
    (r4 F4-4, manual-confirmed) — with harness commits for each step.
  - *Full tier (closes G1):* VCM, Region, Inband Processor, and General
    messages accepted; d 14 logs our connect type (fleet-wide per the
    install manual — not DCT2500-gated; the census designates the
    instrumented box or records its absence, and the RS-232 console tier
    applies only if an instrumentable unit exists); Insert System Time
    emitted on schedule; Console C0 live in its **stub-to-live** scope: a
    minimal live workbench against the oob-dac REST adapter (issue #27).
    The full experiment workbench (Console spec §4.3) is deferred until the
    E1 capture rig exists and is not a G1 exit criterion (Marshal's
    direction, 2026-11-23).
- **Evidence:** capture-rig scrapes (front-panel OCR + d-screens) per
  experiment; the harness commit log; C0 screenshots of the live workbench
  against #27.
- **Review:** full adversarial review (r-series format) before PASS.

### G2 — Clear tier (M2)

- **Entry:** G1 full tier; E4 SEM bench complete (§4); lineup.yaml +
  playout skeleton.
- **Exit:**
  - SEM emits ≥2 QAM services (Annex B DCII mode; STD/HRC consistent
    across SEM / lineup.yaml / VCM — r4 F4-8) from tsp/ffmpeg playout
    over GigE.
  - ≥1 box tunes and decodes both services; d 15/d 16 show our PAT/PMT;
    Clear-tier PSI/SI structural conformance per ADR-007 D5 must receive box-side validation via d 15/d 16; no CA descriptors are required.
  - Lineup consistency CI green; Insert System Time + Region verified
    box-side (clock set, region fields in diagnostics).
- **Evidence:** meter photos, d-screen scrapes, CI log, SEM-EM config
  export in the first-contact archive.

### G3 — retired (2026-12-09 scope correction, ADR-007)

G3 and its milestone M3 (DCII FPK encrypted tier) are **retired**, not
issued. No CA material is available for a cleanroom reproduction of DCII
on factory DCT2000 firmware; ADR-007 removes CA crypto from the
committed scope and promotes the former fallback (M2 + M4 + M5) to the
committed definition of done. The G3 slot is intentionally left empty so
historical cross-references that say "G3" retain their meaning (the
retired encrypted-tier gate). Numbering past G3 is non-contiguous by
design.

`oob-msg` carries **shells only** (`reserved` status label) for the
former crypto families (ECM, EMM-with-crypto, factory-init crypto
blocks) so a future custom-CA profile can land without wire-format
churn. This is a documentation decision, not a product plan — a future
ADR would be needed to reopen the tier.

Downstream effects elsewhere in this document:

- Rule 4 drops G3 from the list of major adversarial gates.
- Rule 5's FPK kill criterion is retired; no active kill criterion is on
  the books at this revision.
- The §4 enabling tracks note on E4 (SEM bench) keeps its G2 entry role;
  its G3-entry responsibility falls away with the gate.
- §5 Console & Interconnect inheritance: Interconnect R3's "G3's V1
  bench check first" is retired (R-gates remain closed until G6).
- §5 S4 VOD/PPV proposals that cited G3 fall back to G5/G6 slots per the
  VOD spec's §7 proposals; disposition remains Marshal's.
- §7 Gate register: the G3 row records the retirement date and this
  ADR's number.

### G4 — Code download (M4)

- **Entry:** E2 D0 track complete (§4) — dump + verified restore +
  message-ID enum extracted; platform→object compatibility table from the
  census; G1 passed.
- **Exit:**
  - Download campaign to the sacrificial box succeeds: d 10 shows the new
    module set; box boots and runs post-download.
  - **Modified-object round trip (r5 F5-5):** patch one behavior-visible
    element of a donor object (a string resource), run it through oob-cdl,
    download to the sacrificial box, capture the changed behavior on the
    rig. Replay = plumbing; mutation = understanding — a replay-only pass
    leaves O13 parser RE technically open while the gate reads green.
  - Rollback drill: return the box to its pre-campaign object set.
  - Recovery drill: the D0 flash-recovery runbook is exercised once on
    purpose (bricked-on-purpose box recovered).
- **Evidence:** campaign ledger, d 10 scrapes before/after, drill logs.
- **Review:** checklist, but escalates to a full adversarial review if the
  first campaign fails or any box needs the recovery path.

### G5 — Return path (M5)

- **Entry:** G2 passed; upstream-RX SDR in hand; W7 work scheduled.
- **Exit:** STARVUE demod decodes a real box burst; a poll (Purchase or
  Diagnostic) is answered end-to-end and lands in the ledger; d 12 sign-on
  states and power leveling observed box-side.
- **Evidence:** burst captures, ledger excerpt, d 12/d 13 scrapes.
- **Note:** committed, and part of the definition of done. G6 does not depend
  on it. The STARFONE modem call is no longer an exit criterion (§2.1).

### G6 — Period experience complete (M6) — MAJOR GATE

- **Entry:** G2 passed; G4 passed; W8 guide work done or fallback
  dispositioned per R12. (G3 is retired — ADR-007; G2 is the last
  clear-tier gate before G4, so the former G3-entry prerequisite falls
  back to G2.)
- **Exit:**
  - Guide grid renders on **≥1 box per platform family the census found**
    (r4 F4-5) and populates from our synthesized listings feed
    (color-coded cells, day-skip working) — the **VueGuide+** pipeline
    (`oob-guide`), per the O12 residency census outcome and the O13
    transport/opacity results.
  - **Cold-box repopulation (r3 F3-10):** a post-init box repopulates the
    grid within N minutes of connect, unassisted — N measured during W8;
    the nightly canary asserts grid population, not just AUTH.
  - EAS: registered zero-weight backlog (r5 F5-9: message class + crawl on
    the guide channel, post-connect family work per r3 F3-11) — **not a
    G6 exit criterion**; demonstrated if discovered in time, carried
    otherwise.
  - All six Console operator journeys pass without SSH (Console spec §7).
  - Canary green 7 consecutive nights. A night stopped by a bench problem,
    or by a box that lost its memory, is not a green night (§2.2).
  - Document set current: plan, protocol doc, runbook, this register.
- **Evidence:** captures of the grid, journey walkthrough recordings, CI
  history, the gate tag.
- **Review:** full adversarial review + project retrospective; stretch
  register (S1/S2/S3/S4/S5) re-scored for what comes next.

## 4. Enabling tracks (mini-gates that feed the gates)

| Track | Feeds | Done when |
| --- | --- | --- |
| **E1 — Capture rig** (r3 F3-2) | G1 entry | Camera OCR of the front panel, capture-card d-screen grabs, and DCT2500 RS-232 scrape all producing files into `lab/captures/`; OCR accuracy spot-checked against manual d-screen readings. Specified in the [Capture Rig Specification](Capture%20Rig%20Specification%20—%20mini-headend.md) (zero human interaction per experiment) |
| **E2 — D0 flash RE** (r3 F3-3, r4 F4-3) | G4 entry; W8/O13 support | Clean dump via *both* validated routes (TL866 + 68k BDM), verified restore, message-ID enum registry extracted; dumps held in private storage outside the public repository |
| **E3 — F0 census** (O2/O12) | G2 exit; G6 fidelity call | Every fleet box's d-screen set recorded; platform table built; guide residency known per platform; CPSC 02-227 cord check logged |
| **E4 — SEM bench** (r4 F4-2) | G2 entry | SEM reachable on the bench; tsp loop via GigE → RF out confirmed on the meter; W4 fallback re-documented. (The former G3-entry responsibilities — ACP license state, SEM-EM jar + MIBs archival — are retired with G3 per ADR-007.) |

### 4.1 Slice C/D tracking (status, 2026-11-27; updated 2026-12-25)

Marshal's 2026-11-23 ruling let ADR-002's Slices C (oob-mux and oob-msg) and D
(oob-dac) start before G1 entry. **That exception has retired** with the core
of both slices on `main` (AGENTS.md §1). The open issues below follow the
normal G1-entry rule: none can be scheduled until the G1 entry criteria are
met, and G0.5 passing is one of them. This subsection records progress only.
It sets no gate state and changes no entry, exit or kill criterion.

| Issue | Slice | Status at 2026-12-25 |
| --- | --- | --- |
| #14 scheduler → packetizer → pacer skeleton (oob-mux) | C | merged (PR #42) |
| #15 mux ↔ PHY pull-seam contract and Rust endpoint | C | merged (PR #47) |
| #16 class-based insertion scheduler C0–C5 | C | merged (PR #52) |
| #17 DCII-flavored PSI assemblers | C | merged (PR #55) |
| #18 box-free stream verification (tsduck analyze in CI) | C | merged (PR #60) |
| #19 message catalog as data (oob-msg) | C | open; design note signed off, no hard dependency |
| #20 mdBook protocol chapters from the catalog | C | open; builds on #19 |
| #49 pacer control channel and carousel stats (oob-mux) | C | open; blocks #29; see the note on scope below |
| #21 sqlite store (oob-dac) | D | merged (PR #43) |
| #22 command layer (oob-dac) | D | merged (PR #51) |
| #23 policy layer (oob-dac) | D | merged (PR #57) |
| #59 policy-layer fixes following #23 | D | merged (PR #64) |
| #25 configuration store with revision history | D | merged (PR #87) |
| #26 save-path validators and guardrails | D | open; unblocked by #25; first in the order below |
| #24 whole-file backup, restore and export | D | open; unblocked by #25 |
| #27 REST adapter and the `openapi drift` job | D | open; config resources wait on #26 |
| #29 daemon binary | D | open; its mux-only first part waits on #49, the full wiring also on #27's config resources |

Merged work has not passed a gate. Every merged issue above has oob-po
acceptance recorded on the issue, and its board card sits in **Gate
review**; **Done** stays gate-passed only (§1;
`.github/agents/README.md`). All the issues in the table are open, the merged
ones included.

**Sequencing (a recommendation, for after G1 entry opens).** The order follows
the dependencies in the oob-architect design notes on the issues.

**Work limit.** Marshal's other ruling of 2026-11-23 still stands: "One Slice C
(oob-mux/oob-msg) issue and one Slice D (oob-dac) issue may run in parallel;
issues touching the same crate still run one at a time." It applies once G1
entry opens and does not relax gate entry. The order:

1. **#26** — the #25 note says #25 and #26 land back to back, with no
   adapter merging before #26. #26 also blocks #30's CI wiring.
2. **#27**, up to its config, unit and validation resources (the second
   pull request in its design note).
3. **#49**, then **#29** — the daemon needs #49's pacer control channel
   and the #27 router; together with #27 it gives the Console C0
   stub-to-live something to run against.
4. **#24** — not on the G1 critical path; its design note recommends
   landing it after #29, and before G1 evidence is taken on a box the
   owner cares about. #27's backup resources wait on it.

**#19** has no hard dependency and can take any slot in this order; G1's
exit needs box-accepted messages from oob-msg, whose catalog #19 starts.

**Note on scope:** #49 was split out of the #29 design note. Marshal extended
the exception to it on 2026-12-04; it has since retired with the rest, so #49
waits for G1 entry too. Its issue also asks for oob-architect sign-off before
`Ready`; none is recorded yet.

Other follow-ups opened alongside the slices: #53 (scheduler candidate
scan, deferred until a bench trigger fires), #54 (WireLink vocabulary
cross-check page), #56 (sourcing the GI/Motorola DCII `CA_system_id`) and
#66 (make a pull-seam test deterministic). The WireLink v3.0 corpus
document has been ingested on branch `docs/wirelink-v3-corpus` (not yet
merged); open item O15 is partly acquired, with its §4 and §5 still
missing.

## 5. Console & Interconnect gates inherit these rules

- **Console C0–C5** (Console spec §5): each phase closes with its section
  live and its operator journeys demonstrable; C0 is a **G1 exit
  requirement** in its stub-to-live scope (live against the oob-dac REST
  adapter, #27), not a side project. The full experiment workbench follows
  the E1 capture rig and is outside the G1 exit (Marshal, 2026-11-23). The
  Console is still born with a live workbench because G1's evidence pack
  demands one.
- **Interconnect R0–R5** (Interconnect spec §8): R1 (loopback hub with
  netem) is its own mini-gate with the same evidence rules; R3's former
  "G3 V1 bench check" prerequisite is retired with G3 (ADR-007);
  R-gates remain closed until G6.
- **S1 STARFONE phone return:** registered stretch; no gate requires it
  (§2.1). S1 used to cover the whole return path; the STARVUE half is now
  committed as M5/G5.
- **S3 analog tier:** registered stretch, no gate defined until scoped.
- **S4 VOD/PPV:** P1–P3 (CAPPV, IPPV, NVOD) proposed as G5/G6 checklist
  items in `VOD & PPV Simulation Specification — mini-headend.md` §7 —
  **proposals awaiting Marshal's disposition**; the former G3 anchor
  for CAPPV falls back to G5 with G3's retirement (ADR-007). True session
  VOD = registered stretch, no gate defined until scoped.
- **S5 Billing & subscriber management:** accounts, rate cards, immutable
  ledger, fictitious statements/payments, dunning-driven disconnect/reconnect,
  and the documented Billing API proposed as G6 checklist items in
  `Billing & Subscriber Management Specification — mini-headend.md` §7 —
  **proposals awaiting Marshal's disposition**; software-only theater layer,
  no box dependency, registered stretch.

## 6. Development tool stack (in doc scope as of this rev)

The §8 runtime stack (Rust workspace, GNU Radio, ffmpeg/tsduck, Podman,
SEM) is what we *ship*; this section is what we *build and discover with*.
Pinned where it matters, FOSS where possible, everything scriptable.

### 6.1 Build toolchain

| Tool | Role | Notes |
| --- | --- | --- |
| rustup + stable Rust | All daemons | Pinned via `rust-toolchain.toml`; cargo, clippy, rustfmt, cargo-deny (advisories/licenses), cargo-nextest, criterion (bit-rate benches for the insertion shaper) |
| Node LTS + pnpm | Console SPA | Vite + TypeScript; ESLint/Prettier; vitest |
| utoipa → `openapi.json` | API contract | Spec drift = CI failure; `openapi-typescript` generates the SPA client types — the API-first rule is enforced by the build, not by habit |
| Python 3.12 + uv | Lab glue | `lab/` scripts; pydantic models for `units.yaml`/`lineup.yaml` — the same schemas CI validates |
| Podman + podman-compose | Deploy/dev parity | Rootless, images pinned by digest; host-net/macvlan for multicast (r4 F4-7) |

### 6.2 Discovery & RF bench

| Tool | Role | Notes |
| --- | --- | --- |
| GNU Radio 3.10 + gr-soapy (SoapySDR), with gr-osmosdr + gr-iio as alternatives | OOB PHY | Flowgraphs versioned in-repo. SoapySDR is the default RF path, "plug and play … a 'bring what you have' kind of project" (Marshal, 2026-11-28); it stays inside the flowgraph process (ADR-004 §1) |
| hackrf, SoapySDR and libiio host tools; UHD for the B220 | OOB TX radios / upstream RX | Supported: ADALM-Pluto (SoapyPlutoSDR or gr-iio, range hack), HackRF One clone (SoapyHackRF or gr-osmosdr), LibreSDR (SoapyPlutoSDR or gr-iio, over Ethernet). Authorized, not yet supported (#230): B220 (UHD). None is tested yet. Primary chosen at the G0.5 bench by the F4-1 level log (Marshal, 2026-11-23). Another radio the bench already has (any SoapySDR device) may run the flowgraph, metered the same way; it is not a primary candidate unless it is added to the set (AGENTS.md §0) |
| inspectrum | Capture analysis | Symbol/constellation inspection of recorded baseband |
| tsduck (`tsp`, `tsdump`, tables plugins) | Mux scaffolding + PSI/SI inspection | Also early playout; dvbsnoop as cross-check |
| ffmpeg/ffprobe | Playout + encode lint | MPEG-2 MP@ML only (F3-6) — lint runs in CI and in the Console |
| Wireshark/tshark | GigE + WireLink analysis | SEM control traffic, hub tunnels |

### 6.3 Capture rig (E1)

| Tool | Role | Notes |
| --- | --- | --- |
| OpenCV + Tesseract | Front-panel 7-seg OCR | Whitelist-trained for E-codes/d-screen digits; spot-checked at E1 exit |
| v4l2 + capture card | d-screen OSD grabs | Composite/HDMI card per F3-7 BOM |
| OBS | Session recording | Journey walkthroughs (G6 evidence) |
| picocom + expect scripts | DCT2500 RS-232 console scrape | Fleet's instrumented tier (F3-8) |
| Infrared remote sender | Opens the d-screens with nobody at the box | Approved by Marshal 2026-12-25 (#45); model not chosen (Capture Rig Specification §3.4) |

### 6.4 Reverse engineering (E2, O13 support)

| Tool | Role | Notes |
| --- | --- | --- |
| Ghidra (m68k) | Firmware RE | DCT2000 = 68k; DCT2500 stays out of scope for object reuse (F4-5) |
| binwalk + capstone + imhex | Triage, disassembly, hex patterns | imhex pattern templates double as the wire-format drafts for O4 |
| minipro CLI (TL866 II+) | Flash dump/restore route 1 | TSOP-48 adapter set |
| 68k BDM (gdb stub) | Flash/CPU route 2 | Two validated routes required at E2 exit (F4-3) |
| sigrok/PulseView + FX2 logic analyzer | Bus probing | When the paper trail runs out |

### 6.5 Process & CI

| Tool | Role | Notes |
| --- | --- | --- |
| git + git-crypt | Versioning + secrets tier | Encrypted keys and box-identifying captures (AGENTS.md §5). Firmware and dumps stay outside the public repository. |
| pre-commit | Local gates | fmt, lint, YAML schema validation |
| GitHub Actions on GitHub-hosted runners | Every PR check (r6 F6-8) | cargo test/clippy/fmt, pnpm build, schema validation, lineup-consistency CI, OpenAPI drift check; each job joins CI as the code it checks lands |
| Self-hosted lab runner | Jobs that need the box, the SDR, the capture rig or the git-crypt key (r6 F6-8) | **Nightly hardware canary** post-M1 (reboot box → `E 00` → scrape d 02/d 15) — the regression tripwire behind gate rule 8. Takes only `schedule` and `workflow_dispatch` jobs from `main`, never `pull_request`; isolated lab VLAN; TX safety interlock (level cap in config; dummy-load path verified before keying, meaning at setup and after every change). Overnight transmission, bench-problem nights and lost box memory: §2.2 |
| ADR + adversarial-review docs | Decision/risk record | The r-series format is the major-gate review format (rule 4) |
| Claude Code subagents (`.claude/agents/`) | Role agents at work | One launcher per role; the orchestrating session hands each AGENTS.md §14 step to its role; PR review is oob-qa (bugs) + oob-architect (drift) |
| Agent command guard (`ops/agent-guard.py`) | Blocks agent merge/approve/admin/token commands | Wired per tool by committed hook files (`.claude/settings.json`, `.cursor/`, `.gemini/`, `.codex/`, `.github/hooks/`) and, for Kimi Code, `ops/install-agent-guards.py`; CI job `agent-guard` runs its self-test and `ops/check-agent-hooks.py`, which runs every tool's hook (in the checkout and on the git-fallback path) and fails if one is disabled, mis-wired, or stops blocking (AGENTS.md §14) |
| Pandoc + **mdBook (required)** | Doc exports + the doc site | mdBook builds `docs/` into the human-readable doc site on every CI run — broken links fail the build (see §8); `docs/protocol/` stays Markdown-first |

CI is hybrid because the repository is public: a self-hosted runner that
took `pull_request` jobs would run arbitrary code on a host wired to an RF
transmitter (r6 F6-8). The matching repository setting, "require approval
for workflows from outside collaborators", is an owner action (§7).

### 6.6 Later-phase additions

WireGuard + `tc`/netem (Interconnect R1 loopback), srt-live-transmit
(R2 video), chrony (host time discipline), GPSDO (only if d 02 ever shows
carrier drift — F4 escalation path, not a default buy).

## 7. Gate register (living log)

| Gate | Date | Outcome | Tag | Findings logged |
| --- | --- | --- | --- | --- |
| G0 | 2026-11-22 (retroactive) | PASS | — | — |
| G0.5 | — | — | — | — |
| G1 | — | — | — | — |
| G2 | — | — | — | — |
| G3 | 2026-12-09 | RETIRED | — | not issued; see 2026-12-09 scope correction (ADR-007) |
| G4 | — | — | — | — |
| G5 | — | — | — | — |
| G6 | — | — | — | — |

*Rows are filled at each gate review. Dispositions closed 2026-11-22:
adversarial reviews r3 (×11), r4 (×8), r5 (×14) — all accepted, deltas
folded; r6 (×16) — all accepted, F6-4 amended via ADR-003; ADR-002 and
ADR-003 accepted. Still open (Marshal's manual actions): ADR-001
approval (rev 8), repository setting "require approval for workflows
from outside collaborators" (r6 F6-8), and adding `agent-guard` and the
F5-10 CI jobs `mdbook (link check)`, `docs facts` and `openapi drift` to
the `main` ruleset's required checks (the ruleset itself is in place;
AGENTS.md §6.6).*

**Release tags (r5 F5-13):** tags use the collision-safe format
`rel/<carrier>` — hunt-table carriers in the box's d 02 scroll order:
`rel/75.25`, `rel/104.20`, `rel/72.75`, `rel/92.25`, `rel/98.25`,
`rel/107.75`, `rel/107.40`, `rel/110.25`, `rel/116.25`, `rel/103.75`.

## 8. Documentation policy (in scope from build, Marshal's directive 2026-11-22)

Heavy human-readable documentation is built **with** the software from day
one — it is not a writing phase after the coding phase. Concretely:

- **The doc site:** everything under `docs/` builds into an mdBook site on
  every CI run. Broken internal links fail the build. The published
  artifact is attached to every gate tag, so each `gate/gN` forever
  includes the docs exactly as they stood when that gate passed. (G3 is
  retired per ADR-007; no `gate/g3` tag will be issued.)
- **What's in it:** the O4 protocol document (every message family with
  its documented/hypothesized/verified status and evidence backrefs),
  the PHY/stream parameters, the runbook (Marshal-style build log with
  lessons learned — one entry minimum per gate), the SEM-EM operations
  notes from the first-contact archive, the enrollment and addressing
  references (plan §3.1/§3.2 promoted to proper chapters when the repo
  exists), and operator how-tos mirroring the six Console journeys.
- **Generated layers:** `cargo doc` for every crate (warnings denied);
  the utoipa OpenAPI spec published alongside the mdBook (drift check
  already fails CI); `oob-msg`'s message catalog annotations feed the
  protocol chapters so the wire formats documented are the wire formats
  compiled.
- **Console integration:** Oob Console help links into the mdBook,
  versioned with the release — the "museum mode" guest can read the
  whole story of how the headend works without touching anything.
- **Same-commit rule:** a change and its documentation land in the same
  commit. "Docs later" is debt the project does not carry; gate rule 9
  is the enforcement.
