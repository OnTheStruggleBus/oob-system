# ADR-007 — DCII Scope Correction (removal of CA crypto from committed scope)

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
  Decision 3's gate list corrected 2026-12-25; see the Amendment at the end.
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
   - **G1** — first connect: OOB signalling, VCM, enrolment with the
     factory-init → unit-creation → connect order (r4 F4-4) + the required
     admin API surface for Console C0
   - **G2** — clear tier: clear-tier playout, entitlements (clear tier)
   - **G4** — CDL (clear; no signature check in homebrew firmware per
     ADR-010 D6)
   - **G5** — STARVUE return
   - **G6** — VueGuide+ + R12 fallback + Prevue pluggable renderer;
     operator UX complete; hobbyist-ready per ADR-011

   *(G1–G6 contents corrected 2026-12-25; see the Amendment. Stage Gates §3
   holds the entry and exit criteria and governs.)*

   Numbering is non-contiguous by design: the G3 slot stays empty so
   existing doc cross-references ("G3" means the retired encrypted-tier
   gate) keep their meaning. The Milestones document's G3 subsection and FPK kill-criterion paragraph
   are replaced with the retirement notice in this batch; the gate register
   records G3's retirement date and this ADR's number.

4. **Proposed AGENTS.md mirror update.** AGENTS.md is held for a separate owner-directed mirror-pass PR; until that PR lands, its §1 rule 5 still contains the former FPK criterion. On Marshal's acceptance of this ADR and the separate mirror-pass, §1 rule 5 will read:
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

- These scope-correction documents are updated together in this PR:
  - `docs/Project Milestones & Stage Gates — mini-headend.md` retires
    M3/G3, updates downstream entry criteria and records the gate retirement.
  - `docs/Oob Reproduction Plan — mini-headend.md` retires W5 and the
    FPK backlog, removes CA descriptors from W2, and preserves clear-tier
    PSI/SI structural validation.
  - `docs/Management Console Specification — Oob Console.md` removes the
    encryption panel and identifies firmware preferences per ADR-010.
  - `docs/ADR-001 — Emulated GI Cable Headend for DCT2000 Revival.md`
    adds the dated scope correction and retires M3, R10, O3/O11 and the
    FPK kill criterion.
- `AGENTS.md` is held for the separate mirror-pass PR, as Marshal directed.
  Until that edit lands, §1 rule 5, §5 and §8 in AGENTS.md retain their
  earlier wording; this ADR does not claim those edits are already present.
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

1. [x] Marshal accepted this ADR on 2026-12-11. The Milestones, Reproduction Plan,
   Console spec, and ADR-001 scope-correction edits are included in this
   PR; the AGENTS.md mirror pass is held for its separately directed PR.
2. [x] oob-architect: update the Milestones, Reproduction Plan, Console
   spec and ADR-001 in this batch. AGENTS.md §1/§5/§8 mirror edits remain
   follow-up work; no present-tense claim is made for those edits.
3. [ ] oob-po: shape an `oob-msg` issue adding the `reserved` status
   label with a CI shape test asserting that `reserved` families carry
   no implementation and no tests beyond the shell check; include a
   migration pass that reclassifies today's `hypothesized` / `verified`
   crypto families to `reserved`.
4. [ ] oob-dev-core (follow-up, not in this PR): the `reserved` label
   migration against the current `oob-msg` tree.

## Amendment — 2026-12-25 (gate contents in decision 3)

Decision 3 listed work under the wrong gates. The list above is corrected in
place, and the old placement is recorded here.

| Work | Decision 3 as accepted | Corrected | Stage Gates §3 |
| --- | --- | --- | --- |
| Clear-tier playout | G1 | G2 | G2 exit: SEM services from playout, tuned and decoded by a box |
| VCM, enrolment order | G2 | G1 | G1 exit: enrolment sequence (core tier), VCM accepted (full tier) |
| STARVUE return | G4 | G5 | G5, Return path (M5) |
| VueGuide+, R12 fallback, Prevue renderer | G5 | G6 | G6 exit: guide grid renders and populates; Stage Gates does not name the Prevue renderer, which moves with the guide work |

This changes no gate, scope or exit criterion. AGENTS.md §1 already names the
gates this way, Stage Gates §3 already places the work this way, and Option C above rejected renumbering so
that "G4" and "G5" would keep their meaning. AGENTS.md had the same error,
fixed in `510884f`. Entitlements stay at G2, where decision 3 put them; Stage
Gates names no exit criterion for them. The reference to "Milestones §3.1" is
dropped because that section does not exist.

Marshal had not ruled on this correction separately when it was written. His
merge of the PR that carries it is the acceptance.
