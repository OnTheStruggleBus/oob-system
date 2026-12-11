# ADR-015 — Non-DCT Clear-QAM Receiver as Secondary Oracle

> **Split of work:** ADR-014 covers HD ingest/codec scope; ADR-015
> covers secondary-oracle policy. Issue #174 has one acceptance
> criterion per ADR.

- **Status:** Proposed — oob-architect, 2026-12-11 (for Marshal's
  acceptance; ADRs are owner-accepted, AGENTS.md §14 step 10). Draft
  only. This ADR does not promote any receiver model to current
  evidence instrument; it proposes the policy under which Marshal
  names one.
- **Date:** 2026-12-11
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** the "standalone in-the-clear QAM receivers" piece of
  Marshal's 2026-12-11 scope (quoted in ADR-014). Those receivers are
  not DCT-family; admitting them as evidence instruments is a
  documented delta against AGENTS.md §2 (the DCT fleet is the
  conformance instrument). This ADR proposes **how** such a receiver
  participates, not **which** receiver.
- **Builds on:** AGENTS.md §2 (box-as-oracle; the DCT fleet is primary),
  §5 (firmware and key-material custody), §1 rule 8 / §6 nightly canary (nightly canary),
  §7 (closed-plant doctrine); ADR-001 §4 (discovery order); ADR-006 §1
  (program-feed wire); ADR-014 (SD/HD codec-pin amendment; pairs with
  this ADR for the HD portion of the 2001–2005 chain). F6-6 and F6-7
  pin the `verified` promotion rule.
- **Does not decide:** which model is admitted (Marshal names it); any
  encrypted-tier behaviour (ADR-007 removed DCII crypto; secondary
  oracles never speak to encrypted tiers); the Downlink-side oracle
  story (Downlink is station-side and owns its own evidence
  discipline).

## Owner direction on record

Marshal, 2026-12-11 (verbatim, relayed by oob-pm):

> "Support a 2001–2005 closed-lab SD/HD chain, including early HD DCT
> boxes, standalone in-the-clear QAM receivers, and optional retired
> hardware."

Marshal has authorized the **class** (standalone clear-QAM receiver).
He has not named a model, a custody path, or a canary role. This ADR
proposes the policy; Marshal pins the model.

## Context

§2 names the DCT fleet as the conformance instrument. Every behaviour
claim ("the box accepts this message") is a capture of a DCT front
panel, d-screen scrape, RS-232 trace, or upstream sniffer. That
discipline is what keeps the project honest: the DCT is the box the
headend was built to serve, so its verdict is dispositive.

A standalone clear-QAM receiver is a *different* verdict. It speaks
MPEG-2 TS and DVB-C-style PSI (or ATSC in-band for the home HDTV
receivers in this window). It does not consume OOB messages, does not
hunt a carrier, does not run CDL, and cannot speak to any encrypted
tier (ADR-007 removed that scope anyway). What it **can** do is give
Oob a second, independent oracle for the *clear-tier program TS* —
useful because:

- A DCT fault ("box shows black") is hard to attribute between
  `oob-mux` PSI/SI assembly, the modulator adapter, and the DCT's own
  buggy decoder path. A second, independent decoder isolates the fault.
- Early-HD DCTs are rarer than a generic clear-QAM receiver; using a
  secondary oracle as a *fail-fast* on PSI/SI and codec-pin compliance
  before burning a scarce early-HD DCT on the bench is cheap insurance.
- Some corners of the §8 amendment proposed in ADR-014 (HD cadence,
  bitrate ceiling) decode cleanly on a modern clear-QAM receiver even
  when a 2003 DCT6208 would refuse; the discrepancy itself is useful
  evidence.

None of this makes the clear-QAM receiver the primary oracle. §2's
discipline is unchanged: a DCT verdict is the one that promotes a
message or profile to `verified`.

Forces:

- **Primary oracle is unchanged.** DCT fleet gates `verified`; this
  ADR adds a second, lower-authority lens.
- **Evidence discipline unchanged.** Captures are mandatory; `verified`
  promotion only through upstream PR + required reviews
  (F6-6, F6-7). A claim from a secondary oracle alone stays
  `hypothesized`.
- **Closed-plant discipline unchanged (§7).** The receiver sits inside
  the terminated plant; no antenna input; dummy load first; cord-check
  (CPSC 02-227); leakage sweep before plant connection.
- **No key material in plaintext.** If the receiver has firmware or
  descramble keys as part of its design, those stay in §5 private
  storage; the receiver participates only in the clear tier.

## Decision (proposed)

1. **Admit a named standalone clear-QAM receiver as a *secondary*
   oracle for clear-tier services only.** Primary oracle stays the
   DCT fleet. Secondary oracles never gate encrypted-tier claims
   (ADR-007 made that scope empty anyway).

2. **Evidence rule.** A DCT-fleet capture is both **necessary and
   sufficient** for promoting a message-family or box-behavior status
   to `verified`. A co-present secondary-oracle capture is **optional
   corroboration** recorded in the PR body and the `hypothesized` →
   `verified` promotion PR; it is never a substitute for the DCT
   capture and never short-circuits the reviewed upstream PR +
   F6-6/F6-7 process. Status map:
   - DCT capture, with or without secondary-oracle corroboration:
     `verified` on the normal path (upstream PR + reviewed captures,
     F6-6, F6-7). Corroboration, when present, is linked in the PR
     body; absence of corroboration is not a reviewer finding.
   - Secondary-oracle capture only: **`hypothesized`**, never
     `verified`. The claim is logged with the receiver's model,
     firmware revision, capture path, and the reason the DCT has not
     yet confirmed. Promotion requires a DCT capture.
   - Neither, constructed from a document: `documented` (existing
     rule, §2).

3. **Receiver classes (categories; Marshal names the model).** Any
   one of:
   - **Set-top clear-QAM streamers** (consumer-era boxes that output
     a program TS over USB or IP for a host to decode).
   - **PC tuner cards or network tuners** (clear-QAM PCIe cards and
     network tuners that expose a captured TS to a host).
   - **Professional in-receiver decoders / IRDs** (the kind a cable
     operator or small station used in 2001–2005 to confidence-decode
     a plant carrier at a test point).

   None of the above is identified by product name in this ADR;
   Marshal picks the model and records it against ADR-014's HD scope.

4. **Closed-plant rules (§7) apply unchanged.**
   - RF in terminated coax only; dummy load first on every new RF
     path the receiver sits on.
   - Cord check (CPSC 02-227) before power.
   - Leakage sweep before plant connect.
   - No antenna input; no connection to live cable plant anywhere.
   - If the receiver draws from the same splitter as a DCT, the split
     loss is captured in the bench runbook entry.

5. **Firmware and key-material custody (§5).** Any firmware blob
   taken off the receiver is private-storage-only; no plaintext copy
   enters the public repository. If the receiver has a CableCARD or
   POD module, this ADR refuses it — secondary oracles are **clear
   tier only**. (A CableCARD-path claim is out of scope and would
   need its own ADR.)

6. **Canary participation — off by default; informational only if
   opted in.** The §1 rule 8 / §6 nightly canary nightly canary reboots a DCT, asserts
   `AUTH`/`E 00`, scrapes d 02 / d 15. A secondary oracle has no
   equivalent state (no `AUTH`, no d-screens). A secondary oracle
   **does not participate in the canary** unless Marshal explicitly
   opts one in as a second channel ("program TS present, PSI/SI
   parse clean, PCR stable for N seconds"). If opted in, any
   secondary-oracle canary output is tagged **`informational`**:
   - It is **not** written to the §6 rule-8 canary dashboard
     alongside DCT output.
   - It is **not** counted in the >3-consecutive-red-nights
     milestone-reopening rule.
   - A `hypothesized` finding is never "canary red" at the §1 rule 8 / §6 nightly canary
     level. A secondary-oracle-only miss is at most an informational
     note for the next bench session.

   This ADR does not amend AGENTS.md §1 rule 8 / §6 nightly canary. If Marshal later
   wants a secondary-oracle rule-8 tier, that is a separate ADR.

7. **Promotion wording for the policy layer.** The sentence that
   lives in `oob-msg` and the architecture chapter, proposed for
   Marshal's pin:

   > "A clear-tier claim is `verified` only on a DCT-fleet capture. A
   > secondary-oracle-only capture is `hypothesized` with the model,
   > firmware revision, and reason-the-DCT-has-not-yet-confirmed
   > recorded. Secondary oracles never speak to encrypted tiers."

8. **Host-PC network isolation.** The secondary-oracle host sits on an
   air-gapped bench subnet with **no outbound Internet**. No vendor
   telemetry, no driver phone-home, no cloud update traffic. Any
   driver or firmware update for the receiver, its tuner card, or the
   host OS used solely to run the receiver lands through the same
   private-storage channel firmware blobs use (AGENTS.md §5).
   Air-gap posture (hard air-gap vs. firewalled outbound-deny) is
   owed to Marshal — see "Decision owed to Marshal" below.

## Options considered

### Option A — Secondary oracle, clear tier only, hypothesized-until-DCT (SELECTED PROPOSAL)

**Pros:** Preserves §2's DCT-primary discipline; adds a cheap PSI/SI
and codec-pin second lens; accelerates HD bench work by isolating
DCT-specific faults from plant faults; costs no ADR-007 scope.

**Cons:** two decoder paths to run bench captures from; a risk that
agents conflate the two if the promotion rule is not rigidly applied
(mitigated by the explicit label and the `hypothesized` floor).

### Option B — Secondary oracle treated as co-equal to DCT

Rejected: contradicts §2. The DCT fleet is the conformance instrument
by project doctrine; a 2026-era streamer that decodes anything
MPEG-2-compatible is not the box the headend was built to serve.

### Option C — No secondary oracle; DCT-only forever

Rejected: contradicts Marshal's 2026-12-11 scope ("standalone
in-the-clear QAM receivers"). Also forecloses the HD isolation
benefit.

## Consequences (if accepted)

- `oob-msg` status scale grows a convention: a `hypothesized` entry
  may name its oracle type and firmware revision in the status field.
  (This is not a new status label; ADR-007's reserved set is
  unchanged.)
- The architecture chapter grows a short "oracles" section citing
  this ADR.
- The receiver intake checklist (same-commit with the first secondary
  oracle landing) lives in the lab runbook: cord check, leakage
  sweep, firmware fingerprint to private storage, model/firmware/rev
  recorded in a seed `ops/units.yaml` *receiver* section (new
  section; schema-CI'd like the existing box-type catalog, but not a
  box type — a separate `oracles` subsection, so AGENTS.md §4's
  "upstream box-type catalog" invariant is not broken).
- Nightly canary unchanged unless Marshal opts in Option (6).

## Non-goals

- No product-name recommendation. Marshal names it.
- No encrypted-tier behaviour. Secondary oracles are clear-tier.
- No CableCARD/POD path.
- No change to the DCT fleet's primacy under §2.
- No new `verified` channel: a secondary-oracle-only capture never
  promotes past `hypothesized`.

## Decision owed to Marshal

1. **Model selection.** Which standalone clear-QAM receiver is the
   first secondary oracle? (Marshal names the model and firmware
   revision.)
2. **Custody path.** Which private-storage bucket holds the receiver
   firmware blob (if any) and the receiver-identifying captures? Same
   tier as box dumps, or a different one?
3. **Canary role.** Does the receiver participate in the nightly
   canary as a second channel, or stay off-canary?
4. **Promotion wording.** Accept, amend, or reject the proposed
   sentence in decision (7).
5. **Where the policy lives.** Does the promotion sentence land in
   `oob-msg`'s doc comments, the architecture chapter, AGENTS.md §2,
   or all three? (The default is `oob-msg` + architecture chapter;
   §2 edit is Marshal's.)
6. **Intake-runbook owner.** Does oob-qa or oob-dev-rf write the
   receiver intake checklist against the model Marshal names?
7. **Air-gap posture.** Is the secondary-oracle host subnet a hard
   air-gap (no routed uplink at all) or a firewalled outbound-deny
   subnet (routed but with egress blocked at the bench firewall)?
   (default: hard air-gap; firewalled outbound-deny acceptable if
   driver/firmware intake via private storage is operationally
   impractical.)

## Addressed issues

- #174 — HD ingest + clear-QAM design (Backlog; this ADR is the
  clear-QAM half of its design side). No bench and no impl is
  scheduled by this ADR.

## Action items

1. [ ] Marshal: accept, amend, or reject; name the model; name the
   custody path; decide canary role.
2. [ ] oob-pm: once Marshal accepts, add acceptance criteria to #174
   that reference this ADR's promotion rule.
3. [ ] oob-qa or oob-dev-rf (whichever Marshal names): draft the
   receiver intake checklist in the lab runbook — same commit as
   the first receiver landing.
4. [ ] oob-dev-core: *not yet* — no `oob-msg` label change until
   Marshal accepts.
