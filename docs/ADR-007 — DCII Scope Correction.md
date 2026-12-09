# ADR-007 — DCII Scope Correction (removal of CA crypto from committed scope)

- **Status:** Proposed — oob-architect, 2026-12-09 (for Marshal's
  acceptance). Scope-correction note **NEW-A2** is batched with this
  ADR's merge per Marshal's ruling 5 (2026-12-09).
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** the project's committed scope, specifically the FPK/DCII
  CA crypto work that AGENTS.md §1 rule 5 kept conditional on "ACP at the
  bench *and* O3 extraction." No CA material is available; cleanroom CA
  on factory DCT2000 firmware is impossible without it. This ADR retires
  the conditional branch and promotes the fallback definition of done to
  the committed one.
- **Builds on:** ADR-001 §4 (discovery order); AGENTS.md §1 rule 5
  (kill criteria), §5 (secrets tier), §8 (PSI/SI constraints);
  r4 F4-6 (box-validated PSI/SI).
- **Does not decide:** whether a future cleanroom CA profile lands; what
  that profile would look like. Research space stays open.

## Owner direction on record

Marshal, orchestrator session 2026-12-09: no CA material is available;
cleanroom CA on factory DCT2000 firmware is impossible without it.
Remove DCII crypto from committed scope. Keep message shells for a
future custom-CA profile. The fallback definition of done
(M2 + M4 + M5 in AGENTS.md §1 rule 5) becomes the committed definition
of done. Reframe the gate stack.

## Context

AGENTS.md §1 rule 5 preserves two outcomes from the FPK kill criterion:
either DCII crypto works (full M3/G3 passage) or the project falls back
to a clear-tier reproduction (M2 + M4 + M5). We have never had the CA
material the first branch needs. Continuing to carry M3 and G3 as live
scope burns planning weight on every doc update, every drift review and
every board sync; worse, it keeps the secrets tier loaded with concerns
we will not resolve. The honest move is to collapse to the fallback,
leave an explicit reservation in the message layer so a future cleanroom
CA profile can land without wire-format churn, and reframe the gate
stack around what is actually buildable.

The project remains a faithful reproduction. Period-authentic behaviour
of the clear-tier plant — hunt-and-tune, VCM, enrolment, CDL, STARVUE
return, VueGuide+ — is unchanged. What leaves the committed scope is the
conditional encrypted tier whose material we do not have.

Forces:

- **Honesty about scope.** M3/G3 is dead weight on every planning doc
  and every drift review.
- **Future optionality.** `reserved` message shells cost nothing and
  preserve a clean landing for a future profile.
- **Discovery discipline (ADR-001 §4).** Removing CA crypto from scope
  does not mean destroying research notes about where it might live;
  research is a scope-free activity.
- **Hobbyist posture (ADR-011).** Without CA the project is unambiguously
  a homebrew reproduction that touches no one's protected content.
- **r4 F4-6.** Box-validated PSI/SI stays in force. Without CA descriptors
  the acceptance test is simpler (box tunes; audio decodes; VueGuide+
  shows listings) and does not require crypto material.

## Decision

1. **Remove from committed scope.**
   - Milestone **M3** (DCII CA integration) and gate **G3**.
   - The **FPK kill criterion** in AGENTS.md §1 rule 5 and its surrounding
     evidence paths.
   - The **DCII-flavoured CA descriptor insertion** in `oob-mux` PMT
     assembly. PMT becomes clear-tier (ADR-006 D6).
   - **Implementations** of DCII crypto message families in `oob-msg`.
     Status label `verified`/`hypothesized` is withdrawn for these
     families; they move to `reserved` (see decision 2).
   - The **secrets tier** in AGENTS.md §5 shrinks to **captures-only**
     (box-identifying captures remain encrypted under the approved
     git-crypt tier or in private storage). FPK and CA-system IDs are
     no longer live concerns.

2. **Keep message shells only.** The formerly in-scope crypto families
   (ECM, EMM-with-crypto, factory-init crypto blocks) survive as
   **shells** in `oob-msg`: on-the-wire framing, field names,
   byte-ranges, and a "reserved — future custom-CA profile" annotation.
   No parse, no construct, no verify. The status scale (ADR-001 §4)
   gains a fourth label **`reserved`**, distinct from `documented` /
   `hypothesized` / `verified`. A `reserved` family has no implementation
   and no CI test beyond a structural shell check that asserts it does
   not grow accidentally. The O4 protocol pages generated from `oob-msg`
   mark these families clearly.

3. **Reframe the gate stack.** G3 is retired. The committed path is:

   - **G0** (PASS, retroactive)
   - **G0.5** (open; the r6 dispositions closed; the remaining work is
     PHY bench + O7 + F6-2 24 h loopback + F5-10 docs scaffolding + this
     ADR batch)
   - **G1** — clear-tier playout + OOB signalling + the required admin
     API surface for Console C0 (unchanged; see Milestones §3.1)
   - **G2** — VCM, entitlements (clear tier), enrolment with the
     factory-init → unit-creation → connect order (r4 F4-4)
   - **G4** — CDL (clear; no signature check in homebrew firmware per
     ADR-010 D6) + STARVUE return
   - **G5** — VueGuide+ + R12 fallback + Prevue pluggable renderer
   - **G6** — operator UX complete; hobbyist-ready per ADR-011

   Numbering is non-contiguous by design: the G3 slot stays empty so
   existing doc cross-references ("G3" means the retired encrypted-tier
   gate) keep their meaning. The Milestones document's §3.3 and §3.4
   sections (the G3 and FPK kill-criterion paragraphs) are deleted in
   the same commit as this ADR; the gate register records the retirement
   with the date and this ADR's number.

4. **AGENTS.md §1 rule 5 collapses.** It now reads, in its entirety:
   *"Kill criteria are re-checked at every gate. The former FPK kill
   criterion is retired per ADR-007; the project's committed definition
   of done is clear-tier (M2 + M4 + M5)."* Everything else in §1 is
   unchanged.

5. **PMT becomes clear-tier.** ADR-006 D6 path-b assembly reduces to
   PAT/PMT/CAT/SI without CA descriptors. Box-side validation (d 15 / d
   16) still runs — it now asserts the fleet accepts clear-tier DCII-
   flavoured tables. r4 F4-6 is retired from committed scope as a
   CA-descriptor finding; its structural PSI/SI requirement is subsumed
   into decision 5 here.

6. **Homebrew firmware is clear-tier (coordination with ADR-010).** The
   homebrew DCT2000 reference firmware does not implement CA. CDL images
   for it carry no signature check. See ADR-010 D6.

7. **Keep research space open.** `docs/research/` entries on DCII
   mechanics, SCTE 55 references and air-reverse-engineering notes are
   not removed. Research is scope-free. A future ADR may reopen a
   cleanroom CA profile; it will land into the `reserved` shells from
   decision 2 without wire-format churn.

## Consequences

- Several documents see large deletions in the same commit as this ADR:
  - `docs/Project Milestones & Stage Gates — mini-headend.md` loses the
    M3/G3 section; §1 rule 5 collapses per decision 4; the gate register
    records the retirement.
  - `docs/Oob Reproduction Plan — mini-headend.md` §4 (Workstreams)
    withdraws W5 (FPK tier via SEM) and strikes W2's CA-descriptor row;
    W4's codec pin line stays.
  - `docs/Management Console Specification — Oob Console.md` drops the
    CA-related operator journey; the five-primary / two-overlay / one-wall
    budget from ADR-006 is reaffirmed.
  - `docs/ADR-001 — Emulated GI Cable Headend for DCT2000 Revival.md`
    gets a dated addendum noting the scope correction; ADR-001 remains
    accepted.
  - `AGENTS.md`: §1 rule 5 collapse (decision 4); §5 secrets tier shrinks
    to captures-only; §8 drops "CA descriptors with GI/Motorola
    CA-system IDs; validated box-side via d 15/d 16 (r4 F4-6)" and keeps
    "EMM provider ID 0x0000/0x0001 on the OOB stream from day one" as a
    structural fact (wrong values still force re-hunt even in clear-tier
    operation, per install manual).
- `docs/facts.yaml` loses entries for FPK and CA-system IDs *as
  rejection criteria*. The EMM provider ID stays as a structural fact
  (it still matters in the clear tier).
- The secrets tier shrinks. gitleaks CI still runs; captures remain
  git-crypt-tiered.
- The `reserved` label in `oob-msg` is small: field layout and names
  only, no working code. CI enforces that `reserved` families have no
  implementation and that their presence does not block any test.
- The hobbyist framing lands cleanly: without CA the project is
  unambiguously a homebrew reproduction that does not touch anyone's
  protected content. §11 and §7 remain in force but the story is
  straightforward.
- **Scope-correction note NEW-A2** (Marshal's ruling 5, 2026-12-09)
  ships with this ADR's merge: a one-paragraph annotation in the
  Milestones document's §0 (or equivalent lead paragraph) that cites
  this ADR as the authoritative record.

## Options considered

### Option A — Retire M3 and G3 in full; keep reserved shells (SELECTED)

**Pros:** honest, minimal, future-friendly. The reserved shells cost
nothing and preserve a clean re-entry path.

**Cons:** doc churn in this one commit; permanent non-contiguous gate
numbering.

### Option B — Keep M3 and G3 as "deferred indefinitely"

**Pros:** avoids doc churn.

**Cons:** plans, boards and reviews all still carry M3/G3 weight; drift
reviews keep flagging anything that touches CA scope; the project's
stated posture stays ambiguous. Rejected.

### Option C — Retire and renumber G4→G3, G5→G4, G6→G5

**Pros:** contiguous numbering.

**Cons:** every doc cross-reference to "G4" and "G5" — including
accepted ADRs and review rounds r3–r6 — becomes a drift finding on the
next pass. The non-contiguous option is cheaper and clearer: G3 has a
concrete meaning ("the retired encrypted-tier gate") that renumbering
would obscure. Rejected.

## To revisit

- Whether the `reserved` label stays after a future custom-CA profile
  lands (if ever).
- Whether any ECM/EMM research artefact accumulates enough to warrant a
  reopening ADR.
- The exact format of the reserved shells (field-byte-ranges with names
  only; no code path is the current proposal; see action 3).

## Action items

1. [ ] Marshal: accept this ADR; the Milestones/Plan/Console/ADR-001/
   AGENTS.md edits listed under "Consequences" land in the same commit
   as this ADR's merge.
2. [ ] oob-architect: strike the §1 rule 5 branch and shrink §5 secrets
   tier wording in AGENTS.md (same commit); strike the M3/G3 section in
   the Milestones doc; withdraw W5 and the CA-descriptor row in the
   Reproduction Plan.
3. [ ] oob-po: shape an `oob-msg` issue adding the `reserved` status
   label with a CI shape test asserting that `reserved` families carry
   no implementation and no tests beyond the shell check; include a
   migration pass that reclassifies today's `hypothesized` / `verified`
   crypto families to `reserved`.
4. [ ] oob-dev-core (follow-up, not in this PR): the `reserved` label
   migration against the current `oob-msg` tree.
