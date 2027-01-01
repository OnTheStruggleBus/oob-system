# AGENTS.md — Working Rules for AI Agents on Oob

You are an AI agent working in the **Oob** repository: a faithful software
reproduction of a GI/Motorola cable headend (DAC 6000, OM 1000/2000,
KLS/DLS code download, STARVUE II/STARFONE return paths) that brings real
DCT2000-class cable boxes back to life on a closed lab plant. The operator
is **Marshal**. The guide stack is **VueGuide+**; the operator UI is
**Oob Console**; the operator brand skin is a **per-deployment config
slot** (no preset operator identity ships).

This file is your operating contract. It encodes project process as
machine-followable rules. When this file and a `docs/` document disagree on
process, this file wins for *how you work*; the docs win for *what the
system is*.

## 0. Read first

Before your first task in a session, read (in `docs/`):

1. `mini-headend Project Overview — Faithful Lab Reproduction.md` — orientation.
2. `Project Milestones & Stage Gates — mini-headend.md` — the operating
   contract: gates G0–G6, rules 1–9, enabling tracks E1–E4, tool stack §6.
3. The doc(s) for your workstream: `Oob Reproduction Plan — mini-headend.md`
   (W1–W8), `Management Console Specification — Oob Console.md` (C0–C5),
   `Remote Service Delivery Specification — Interconnect (Stretch Goal).md`
   (R0–R5, post-M6 only).

Then find your role file in `.github/agents/` (roster in that directory's
README) and follow it — it defines your scope and handoffs within this
contract.

Review rounds r3 (F3-1…F3-11), r4 (F4-1…F4-8), r5 (F5-1…F5-14) and
r6 (F6-1…F6-16) were all accepted on 2026-11-22 — F6-4 with an
amendment recorded as ADR-003. An issue-based review of the DCII spec
& protocol chapter (F7-1…F7-9, posted on issue #82) was dispositioned
2026-11-27; F7-3 and F7-5 carry as a tracked post-merge docs follow-up
on issue #79. The OobOS Design Review r1 (F-DES-1…F-DES-12) was
dispositioned 2026-12-10 and is captured in
`docs/OobOS Design — Adversarial Review r1.md`. No findings are open.
ADRs 002 and 003 (runtime architecture; configuration, extensibility
and distribution) and ADRs 004–013 (dependency-licensing tiers;
Console shell and applet contract; Downlink seam and station-headend
split; DCII scope correction; QAM modulator adapter abstraction;
virtual box subsystem; DCT2000 reference firmware and build pipeline;
operator layer; MCP host integration; theming and pluggable Prevue
backends) are all accepted. ADRs 014 and 015 (SD/HD chain scope and
§8 codec-pin amendment; non-DCT clear-QAM receiver as secondary
oracle) are **Proposed** — treat as leaning direction, not binding.
When a future round is open, treat its undispositioned findings as
**constraints you must not silently violate**, not as approved work: you
may implement a finding's delta, but say so explicitly in the commit and
PR text.

**2026-12-09 scope correction (Marshal, ADR-007).** Milestone M3
(DCII FPK encrypted tier) and gate G3 are **retired**, not deferred.
The committed definition of done is M2 + M4 + M5 (clear-tier, per ADR-007 §Decision 4 mirror wording; M1 is absorbed as an M2 dependency). No
CA material is available for a cleanroom reproduction, and §1 rule 5's
former kill criterion is folded into this committed DoD. The former
DCII crypto message families survive as `reserved` shells in `oob-msg`
so a future custom-CA profile could land without wire-format churn,
but no such profile is planned.

**2026-12-12 MVP scope ruling (Marshal).** Oob Console houses
cable-operator / cable-headend concerns only. The applet budget is
**5 primaries + 3 overlays + 1 poppable**: Fleet Operations,
VueGuide+ Studio, Master Control, Customer Manager, Firmware Prefs;
overlays Trafficking (C6), Art Director, Emulator; poppable Operator
Wall. Station programming and downlink concerns live in a separate
**Downlink** project (ADR-006); Oob exposes a read-only Downlink
embed as an in-context widget inside Customer Manager and VueGuide+
Studio. See the Overview document for the full scope statement and
ADRs 005, 006, 011 for the wiring.

**OOB TX radios (Marshal, orchestrator sessions 2026-11-23 and
2026-12-26).** The set is **ADALM-Pluto** (range-hacked), **HackRF One
clone**, **LibreSDR** and, since 2026-12-26, the **B220** (USB, through
UHD). The primary is chosen at the G0.5 bench by the F4-1 level log.
This supersedes finding r4 F4-1's HackRF-primary radio-role assignment
(2026-11-23); r4 remains accepted and F4-1 is not reopened.

- **The ruling.** Asked "May I add the B220 to the project's allowed
  transmitter radios?", Marshal answered on 2026-12-26: "Yes add
  it and instead of allowed let's change that to "supported" and "testes"
  so we distinguish what we can support vs what we have tested, but allow
  future radio adds as the market expands". He corrected the typo in his
  next message: "tested not testes".
- **Supported** means that Oob's software can drive the radio.
  **Tested** means that that exact board met the accepted limits on a
  real bench, with the log committed. Neither label makes a radio the
  primary, passes a gate, or allows anyone to transmit. The full
  meanings and the label of each radio are in one place, the
  [Hardware Acquisition List](docs/Hardware%20Acquisition%20List%20—%20mini-headend.md#oob-tx-radios-authorized-supported-tested).
  These meanings are the project's proposal for his words; his merge
  accepts them.
- **Today no radio is tested.** The B220 is authorized but **not yet
  supported**: the transmitter service cannot drive it until #230.
- **A new radio.** Anyone may propose adding one to the set by pull
  request, and **Marshal's merge authorizes that radio and nothing else**.
  The PR updates only the label table, §0 and §10 here, the Overview,
  Stage Gates, the r4 F4-1 note and ADR-002 §Amendment, in the same
  commit (§3). Software for the radio still needs his authorization first
  (§1). This route is the project's proposal for his words "allow future
  radio adds as the market expands"; his merge accepts it.

## 1. Stage gates are the process (non-negotiable)

**Milestone and feature authority.** Only Marshal, the repo and project
owner, authorizes milestones and features. He sets and changes milestone
scope and gate criteria, dispositions gates, and authorizes feature
scope and material changes to it. Anyone may suggest work on an upstream
issue. The PO shapes a feature only after Marshal explicitly authorizes
its scope. Cite an owner-authored issue or comment, or record his explicit
instruction with attribution. One standing exception, proposed by the
project like the route in §0: a pull request that **only** adds an OOB TX
radio to the set, in the documents §0 names, cites the new-radio rule in §0
instead. His merge authorizes that radio and nothing else. Software for it,
and any other change, needs his authorization first, as usual. An agent post
made through Marshal's
GitHub account does not by itself establish authorization. Contributors
may build any confirmed `Ready` feature. Routine fixes within authorized
scope and separate bug or chore work follow the existing workflow. Apply
the authorization rule to the proposed scope regardless of its board label.

From `Project Milestones & Stage Gates` §1 — all nine rules bind agent work:

1. **Every milestone ends at a gate** — an evidence pack plus a review.
   Work does not "finish," it *passes*. Never declare a milestone complete;
   prepare the evidence pack and stop.
2. **Gates are owner-dispositioned.** Only Marshal declares PASS /
   PASS-WITH-DELTAS / HOLD. Agents never self-pass a gate.
3. **Entry criteria are enforced.** Do not start work whose gate entry
   criteria are unmet (e.g., no code-download work before D0 flash restore
   is verified — r3 F3-3). If blocked, say so and work an unblocked track.
4. **Review depth scales with the gate.** G1 and G6 are major gates with a
   full adversarial review in the r-series format (§6 below). G3 is
   retired (ADR-007); historical cross-references to a "G3 review" refer
   to the retired encrypted-tier gate.
5. **Kill criteria are re-checked at every gate.** The former FPK /
   encrypted-tier kill criterion is retired with G3 (ADR-007): clear-tier
   (M2 + M4 + M5) is the committed definition of done, not a
   fallback. Future kill criteria for new scopes are added here when
   Marshal adopts them.
6. **The evidence pack is commits.** Gates tag the repo `gate/gN`.
   Box-visible claims need capture files in `lab/captures/` referenced
   from the tag message. **A claim without a capture is not evidence —
   the box is the referee.**
7. **Tiered exits where defined** (M1 core vs full tier).
8. **Passed gates stay passed** — guarded by the nightly canary; >3
   consecutive red nights reopens the highest affected milestone. A night
   stopped by a bench problem, or by a box that lost its memory, is
   neither red nor green: it pauses the red count and does not reset it
   (Stage Gates §2.2).
9. **No gate passes with stale docs** (see §3).

Current gate state: G0 PASS (retroactive); G0.5 open — the r6 and r7
dispositions and ADR acceptances through ADR-013 have landed; the
remaining G0.5 work is its exit criteria (PHY bench, F6-2 24 h
loopback, F5-10 docs scaffolding). G3 is retired (ADR-007); the gate
stack post-retirement is G0 → G0.5 → G1 (First connect) → G2 (Clear
tier) → G4 (Code download) → G5 (Return path) → G6 (Period experience
complete), with G3 intentionally empty
for cross-reference stability. Do not schedule work past G1 entry
criteria until G0.5 closes. The former "Slices C and D exception"
(2026-11-23) retires along with the Slice C/D core: those crates
(`oob-mux`, `oob-msg`, `oob-dac` through #25) have landed on `main`,
so the remaining work in their issue ranges proceeds under the normal
G1-entry rule. Marshal may add new exceptions for the ADR-006..013
build-out (Downlink seam consumers, modulator adapters, virtual boxes,
cleanroom firmware, operator layer, MCP, theming) when he decides to
schedule them.

## 2. Evidence and the box-as-oracle discipline

- The DCT fleet is the conformance instrument. Behavior claims ("the box
  accepts this message") are made only with captures: front-panel OCR,
  d-screen grabs, RS-232 scrapes, or upstream sniffer recordings, committed
  under `lab/captures/`.
- **Every experiment is a commit**: message template hash → box response
  (OSD state + scraped diagnostics) → verdict. The protocol document grows
  from reproducible evidence, never from notes or memory.
- In `oob-msg`, every message family carries a status —
  `documented` (manual-sourced), `hypothesized` (constructed, unverified),
  `verified` (box-accepted, capture-referenced), `reserved` (wire-format
  shell for a scope that is retired or not yet committed — e.g., the
  DCII CA families kept in `oob-msg` per ADR-007; no emission on the
  wire). Do not promote a status
  without the capture. The crate *is* the O4 protocol document; its
  annotations feed the mdBook protocol chapters.
- Discovery order for wire formats (ADR-001 §4, 2026-12-11 non-gating
  pivot): structure-guided construction from the DAC §11 semantic
  payloads → patents → firmware-assisted parsing → ANSI/SCTE 55-1 (2009)
  as a later cross-check when acquired → community captures
  (opportunistic). SCTE 55-1 acquisition is a nice-to-have, not a gate
  dependency (ADR-001). Don't skip steps without logging why.

## 3. Documentation is a build artifact (same-commit rule)

Marshal's directive (2026-11-22): heavy human-readable docs are built
*with* the software, not after it.

- **Same-commit rule:** a change and its documentation land in the same
  commit. "Docs later" is debt this project does not carry.
- `docs/` builds into an mdBook site in CI on every commit; broken internal
  links fail the build. Keep links valid. The book is `book.toml` at the
  root (src = `docs/`); `docs/SUMMARY.md` is **generated** from the
  Overview's document map (§8) by `ops/docs-summary.py` — add a document
  by adding a map row (runbook/protocol files under a mapped
  `README.md` are picked up automatically), then regenerate. CI job
  `mdbook (link check)` fails on a stale SUMMARY, a missing link target
  (mdbook-linkcheck), or a missing `#anchor` (`ops/docs-anchors.py`,
  which also checks relative links and anchors in the root `README.md`
  and `AGENTS.md` and the role files under `.github/agents/` and
  `.claude/agents/`), and keeps the built site as the run's
  `doc-site-<sha>` artifact; external links are not checked. Run locally:
  `python3 ops/docs-summary.py --check && mdbook build &&
  python3 ops/docs-anchors.py`.
- Prose must agree with `docs/facts.yaml` (r6 F6-13): CI job `docs facts`
  (`ops/docs-facts.py`, configured by `ops/docs-facts.toml`) flags
  1.544 Mb/s outside a 55-2 context, bare release tags, out-of-order
  `rel/` tags, the superseded brand named as current, and "pending
  disposition" wording about an accepted review round — in the docs, the
  root and role Markdown, and crate doc comments. Fix the prose (or the
  fact, same commit); allowlist a true false positive as an `[[allow]]`
  entry in `ops/docs-facts.toml` with a `why`.
- Every crate builds `cargo doc` with **warnings denied**.
- The admin API is **utoipa → `openapi.json`**; spec drift fails CI. The
  Console SPA consumes generated types — API-first is enforced by the
  build, not by habit.
- One runbook entry minimum per gate in `docs/runbook/` — Marshal-style:
  what was attempted, what broke, lessons learned.
- The doc-site artifact is attached to every gate tag; each
  `gate/gN` tag's run forever includes the docs as they stood when that
  gate passed. (`gate/g3` is retired per ADR-007 and will not be issued.)

## 4. Repository layout and naming

Entries marked *(planned)* are not in the tree yet.

```
crates/
  oob-dac/       # unit DB (sqlite, DAC Define Terminal schema), entitlements,
                 # scheduler, WireLink-verb admin API (tokio+axum)
  oob-mux/       # TS writer, PSI/SI assemblers, PID plan, insertion-bandwidth shaper
  oob-msg/       # GI message layer — the O4 protocol doc as code (empty until #19)
  oob-cdl/       # (planned) DLS: .obj/.dat loader, carousel builder, EMM download-control
  oob-playout/   # (planned) clear-tier playout → SEM GigE
  oob-starfone/  # (planned) modem-bank bridge to mgetty NAS (stretch, post-G4)
  oob-guide/     # (planned) VueGuide+: listings synthesizer, guide feed, R12 fallback grid
flowgraphs/      # GNU Radio: qpsk_oob_tx.grc; starvue_rx.grc (planned) — versioned here
  host/radios.toml # (planned, #230) the OOB TX radio list, with the labels of §0
lab/
  harness/       # message-lab runner: inject → capture box state → log
  captures/      # box evidence (git-crypt tier where identifying)
ops/
  lineup.yaml    # (planned, #30) seed/demo lineup: RF lineup ↔ VCM ↔ playout (ADR-003)
  units.yaml     # (planned, #30) upstream box-type catalog + seed schema; no box instances
  ci/            # TSDuck stream check, dev sync script; (planned, #215) nightly
                 # canary: reboot box, assert AUTH, scrape d 02/d 15
  agent-guard.py # command guard for agent shells (§14 Credentials)
  agent-guard.kimi.toml # Kimi Code hook entry for ~/.kimi-code/config.toml
  install-agent-guards.py # installs the Kimi entry (user-level only)
  check-agent-hooks.py # CI: every tool's hook is wired, enabled, and blocks
  check-launcher-hardening.py # CI: role launchers match and carry the hardening text
  docs-summary.py # generates docs/SUMMARY.md from the doc map (F5-10)
  docs-anchors.py # CI: internal links + anchors resolve in the built book
  docs-facts.py  # CI: prose vs docs/facts.yaml (r6 F6-13)
  docs-facts.toml # its scan set, context markers and allowlist
book.toml        # mdBook config: builds docs/ (F5-10)
docs/            # mdBook source; protocol/ and runbook/ live here
.github/agents/  # role files: one contract slice per role (source of truth)
.claude/agents/  # Claude Code subagent launchers, one per role (§14)
.codex/agents/   # the same launchers for Codex
.claude/settings.json, .cursor/, .gemini/, .codex/, .github/hooks/
                 # per-tool hooks running ops/agent-guard.py (§14)
```

Naming is adopted and fixed: software **Oob**, crates `oob-*`, guide stack
**VueGuide+**, operator UI **Oob Console**. The operator brand skin is a
**per-deployment config slot** — no preset operator identity ships, and
each deployment fills it with its own ("powered by Oob"); this supersedes
the ArchaiTel Digital Cable placeholder. Release tags are `rel/<carrier>`
(r5 F5-13), named for hunt-table carriers in box scroll order:
`rel/75.25`, `rel/104.20`, `rel/72.75`, `rel/92.25`, `rel/98.25`,
`rel/107.75`, `rel/107.40`, `rel/110.25`, `rel/116.25`, `rel/103.75` — in
that sequence. Do not invent new component names; extend this set only
via Marshal.

## 5. Configuration, distribution and secrets (ADR-003)

- **Oob is an operator system its users configure at runtime.** Operating
  a headend — boxes, enrollment, lineup, PID plan, class budgets,
  entitlements, campaigns, listings, the brand skin slot — happens in
  oob-dac's store through the Console or API. oob-dac validates every
  save (schema + lineup ↔ VCM ↔ playout ↔ SEM consistency), keeps
  revisions with rollback, and journals every change. The running system
  needs no git and opens no PRs. PRs, gates and role reviews govern
  *developing* Oob, never *operating* it; anything beyond in-system
  configuration is a fork.
- **Three layers of change:** (1) operating the headend — runtime, as
  above; adding or enrolling a box of a known type never needs a PR;
  (2) message templates — user-defined, created or imported in the
  Console at runtime and exportable; (3) Oob code **and box types** —
  new box-type profiles (capability, hunt list, firmware/CDL handling)
  are added only by upstream PR through the gate process, or a fork
  (Marshal, QA-6: "Boxes of known types are runtime; a new box type is
  added only through an upstream PR or a fork."). Operators cannot
  create box types at runtime.
- **Trust labels:** upstream box-type profiles and templates keep
  `documented` / `hypothesized` / `verified`, and `verified` still needs
  a capture in a reviewed upstream PR (F6-6, F6-7). User-made or imported
  templates and pack content are `user-defined`.
- **In the repository**, `ops/lineup.yaml` and `ops/units.yaml` are seed
  and example install data plus the upstream box-type catalog. They are
  pydantic-schema-validated in CI with the same validators oob-dac runs on
  save, and lineup-consistency CI must stay green. **No box instance is
  committed to git.** Runtime state can be exported to YAML locally for
  backup and diffing; that export never gates anything.
- **Distribution:** Oob ships code, docs, self-authored sample content
  (demo MPEG-2 480i loops, sample listings, a demo lineup, upstream box
  profiles), the community pack import/export format (templates,
  lineups, guide themes, brand skins; box-type profiles only as
  upstream-sourced data, never new types), and firmware
  import tooling for the user's own boxes (under ADR-003 §4's write-back preconditions). It
  never ships firmware, flash dumps, key material (including the FPK),
  serials or Unit Addresses, or broadcaster content; community packs
  never contain them.
- **Guardrails are server-side** for every client: oob-dac refuses a
  lineup above 860 MHz, an STD/HRC mismatch, a wrong EMM provider ID,
  class budgets that starve C0, or a channel that overlaps the OOB
  carrier (Marshal, 2026-12-26; like the other lineup checks, it is not
  built yet, #26); destructive operations need the F6-10
  policy layer (owner role, confirmation token, dry-run default, audit).
  The **sacrificial-only CDL lock** is a per-install owner-role setting,
  ON by default; turning it off needs only the confirmation token
  (Marshal, QA-7). That setting governs installs only: §7's
  flash-recovery-before-download rule still binds this project's own lab
  and agents.
- **The database is the installation** (F6-5, amending F5-12): one
  sqlite file, durability classified per table, continuous whole-file
  backup, one-click backup/restore and whole-install export.
- **Firmware and source custody:** Keep firmware, flash dumps and copied
  proprietary source material in private storage outside the public
  repository, including encrypted copies. A future separate intake is
  for submissions to designated researchers. Public cleanroom research
  may contain independently written, non-sensitive facts under the
  Reproduction Plan §3.3.
- **Secrets tier:** FPK, other key material and box-identifying captures
  stay encrypted under the approved git-crypt tier or in private storage;
  reference them by path only. Never place sensitive material in
  plaintext, chat or memory. gitleaks runs in CI.
- No real broadcaster content anywhere in the pipeline: playout is
  self-authored loops and authored listings only.

## 6. Reviews, findings, pull requests, and commit conventions

- **Adversarial reviews** use the r-series format (see
  `docs/Reproduction Plan — Adversarial Review r4.md`): findings are
  F-series-numbered (F5-1, F5-2, … for the next round) with severity,
  attack, why-it-matters, delta; then "what survived" and a disposition
  table. Major gates G1 and G6 require one before PASS (G3 is retired
  per ADR-007).
- **Commit messages:** conventional-prefix, project-flavored —
  `feat(oob-mux): …`, `fix(oob-msg): …`, `docs: …`, `lab(exp): …`,
  `ops(lineup): …`. Reference findings and open items by ID
  (`implements F4-6`, `refs O13`).
- **Plain words first.** Pull request descriptions, review comments and
  issue comments open with a short *In plain words* part, written for
  someone at the bench: what changes for the reader, what they need to
  do, whether it is safe, and whether it is ready. In a role review it
  comes right after the heading line. Use short sentences and everyday
  words, and explain a term or an ID the first time. The detail follows
  below it. (Marshal, 2026-12-26: "make sure the PR and all comments are
  more bench and human friendly and easier to understand".) This changes
  no review requirement.
- **Gate tags** `gate/gN` are created only by Marshal at gate review.
  Agents prepare; they do not tag gates.
- **Nightly canary** (post-M1): reboot box → assert `AUTH`/`E 00` → scrape
  d 02/d 15. Canary red >3 nights reopens a milestone; treat canary
  failures as highest-priority work. Marshal's rulings of 2026-12-25 and
  2026-12-26 on overnight transmission, the dummy-load test, how
  bench-problem nights are counted and a box that loses its memory are
  in Stage Gates §2.2.

### Pull requests (mandatory for declared features)

Every **declared feature** — any board item of Type `feature` or
`experiment`, and any change touching `crates/`, `flowgraphs/`, `ops/`,
`lab/`, `.github/`, or `.claude/` — merges **only** through a pull request that
satisfies all of the following. **Every change to `dev` and `main` goes
through a pull request** (rule 6). Docs-only typo fixes are the light
path: a PR with green checks and Marshal's merge, no review comments
required. A rollup gets the required reviews.

#### Branches and rollups

The switch to `dev` is complete (Marshal, 2026-12-26: "The switch from dev is
done and needs to be addressed as finished in all docs"). `dev` is the
default branch, and feature work starts from it and targets it.

- **`dev` integrates feature work.** Start each claimed issue on its
  own branch from current upstream `dev` and open a feature PR to
  `dev`. Link the canonical upstream issue with `Refs #N`. The PR
  needs green required checks, the required reviews, and PO acceptance
  on the issue before Marshal merges. The card stays in `In review`
  with the merged feature PR linked until its rollup lands on `main`.
- **`main` is the gate and release baseline.** Open one rollup PR at a
  time from a branch named `rollup/<slug>` cut at an explicit `dev`
  commit. Account for every entry in the `dev` first-parent range
  from the last promoted snapshot through the selected snapshot.
  Verify the baseline is on that first-parent
  chain and identify non-feature entries. For each
  feature, record its issue, feature PR, accepted head, merge SHA,
  PO acceptance link, and integration evidence. Verify the accepted
  head is an ancestor of its feature merge and that the merge is an
  ancestor of the snapshot.

  Record the target `main` SHA. The rollup branch contains the frozen
  snapshot and any base-only `main` merges. Verify the proposed merge
  tree exactly matches the clean automatic merge of that snapshot
  and current `main`. If they conflict, resolve the sync through
  `dev`, cut a new snapshot, and review it.

  Reconcile each feature's accepted scope against the proposed final
  `main` tree, including later reverts and conflict resolutions.
  Record whether the scope is retained, replaced, or withdrawn and
  cite the evidence for that outcome. Obtain Marshal's authorization
  and a fresh PO decision for changed scope before merge. Run the
  required checks and independent reviews on the cumulative diff and
  reconciliation. Keep work added after the cut for a later rollup.
  After Marshal merges, scrum verifies the result on `main` and moves
  only cards whose accepted scope is present to `Gate review`.
- **Preserve ancestry.** Marshal uses merge commits for feature PRs
  into `dev`, rollups, and `main` → `dev` sync PRs. This keeps the
  accepted feature heads and their role trailers in the rollup history.
  After a direct-to-`main` change or a rollup, open a sync PR if
  `dev` is missing commits from `main` and bring `dev` up to date
  before the next rollup. Follow the current-review rule for both PR
  bases. Use `Refs #N` on rollups too. Issue closure and card movement
  are separate from merges.
- **Automatic sync drafts.** Repository Actions may prepare a clean
  `main` → `dev` draft PR after `main` advances, using a dedicated topic
  branch and recorded source, base and result. Conflicts stay with a
  maintainer. Reviewers verify both live tips and the resulting tree,
  and Marshal merges through the usual controls.
- **Review the sync.** A `main` → `dev` sync PR records the source
  `main` SHA and target `dev` base SHA. Verify both are current
  upstream branch tips before merge and are ancestors of the sync head.
  Reproduce the merge from those inputs. A clean merge must match its
  expected tree. For a conflicted merge, record every resolution and
  resulting deviation from the automatic merge. Independently review
  those deviations and verify the resulting tree retains accepted
  `dev` scope. Changes to that scope require Marshal's authorization
  and a fresh PO decision before merge. For this sync only, commits
  already reachable from the named source `main` SHA are outside the
  per-commit attribution and reviewer-independence checks. Run the
  required checks on the resulting tree.
- **Authorization and direct maintenance.** Every unmerged feature PR
  must cite Marshal's authorization for its scope before merge,
  regardless of target or when it opened. The one exception is a PR that
  only adds an OOB TX radio to the set (§0, §1). Marshal may route
  maintenance directly to `main` by PR under the same review and
  acceptance rules.

1. **Marshal's merge is the human approval.** Contributors open PRs
   under their own GitHub identities, from repository branches or
   forks. Marshal personally merges into `dev` and `main` (GitHub UI
   or his own CLI). This is the approval, including for PRs from
   Marshal's account. An agent never runs the merge, approves, or
   reviews its own work. `CODEOWNERS` routes every path to Marshal for
   notification.
2. **Two reviewers, two lenses — and only they comment on PRs.** Every
   PR outside the light path gets **the required reviews**: normally one
   from each role below; one combined review when a reviewer authored
   the PR (see below). Everywhere this contract says "both reviews", it
   means the required reviews:
   - **oob-qa — bugs and fixes.** Correctness, tests, evidence rule,
     safety declarations, regressions. Each finding states the defect,
     how it fails, and a concrete fix.
   - **oob-architect — drift.** Divergence from the docs, AGENTS.md,
     ADRs, crate boundaries, wire-format status, dispositioned findings,
     and naming. Each finding states what drifted from what, and whether
     the code or the doc should move.
   **No other role comments on a PR.** PO, PM, scrum, expert, and the dev
   roles contribute *upstream* — issues, acceptance criteria, board
   state, ADRs, research notes — and the authoring role answers review
   findings by pushing commits or by disputing them in the PR
   description, never by PR comment. Before review, the orchestrator
   records the assigned GitHub login and role for each review lens in
   the PR description. Both reviews post as one PR comment each,
   headed `Role review: oob-qa` or `Role review: oob-architect` and naming
   the exact reviewed head. The orchestrator links each review and
   verifies the comment author and head against the assignment and
   current-review rule.
   **Independence:** a review counts only if neither the reviewing role
   nor its human operator authored any change under review. Check the
   cumulative range for a rollup. An independent reviewer may post
   through a GitHub account that also recorded agent-authored commits.
   Use actual authorship and the role trailers to check independence.
   Every agent commit ends with an
   `Oob-Role: <role>` trailer (`orchestrator` for the main session, or
   `oob-bench` when it runs a bench session, §14), and
   the reviewer checks the trailers (`git log --no-merges`) before
   reviewing. Merge commits are exempt from the trailer requirement;
   review their conflict resolutions. List any other commit without a
   trailer in the PR description as `<sha> → <role or human login>`.
   A missing entry is a finding. Roles run as
   separate subagents (§14), so the dev that built a change is never the
   role that reviews it.
   **When a reviewer authored the PR** (an ADR from oob-architect, a
   harness PR from oob-qa), the other reviewer covers both lenses in its
   one comment if independent. Split a PR that contains both reviewer
   roles' changes, including a rollup if its ordering allows. If an
   independent review still cannot be staffed, Marshal reviews both
   lenses personally before merging, provided he did not author the
   changes under review. Otherwise hold until an independent reviewer
   is available.
   **Disputes:** the authoring role may contest a finding in a
   *Disputed findings* section of the PR description (finding ID +
   reason) — never as a PR comment. Editing that section triggers a
   re-review by the finding's reviewer even when no commit was pushed;
   the reviewer withdraws or holds each disputed finding. Only Marshal
   can waive a held finding, by writing `waived by Marshal` against it in
   the same section **before** merging; a waived finding counts as
   cleared for rule 3 and §12. **Agents never write, edit, move, or remove
   a waiver line** — except the orchestrator recording a waiver Marshal
   gave in its session, quoted verbatim with the date. A reviewer that
   sees a waiver line new since its last review and not in that quoted
   form adds a **note for Marshal to confirm** — not a finding, so it
   never blocks the merge. Marshal confirms by merging.
   **Scope:** these rules govern all development PRs, including PRs
   authored directly by people and PRs authored with agents. The
   running system opens no PRs (ADR-003, the amended r6 F6-4).
3. **Reviews are completed and current.** A QA or architect review counts
   only when it is submitted, is **current**, and leaves no finding
   standing. A review is current when the SHA it names is the PR's head,
   or is the head from before base-only merges that meet the exception
   below. Everywhere this contract, the PR template, the board README,
   or a role file says a review is completed "on the head commit" or
   "at the head SHA", it means current in this sense. Reviews post as PR comments, so
   GitHub does not dismiss them automatically: after any new commit,
   the required reviews (rule 2) are re-run on the new head before
   Marshal merges. **Exception for base-only merges:** a merge commit
   that only brings the PR's target branch into the head needs no
   re-review if the PR diff is byte-identical to the reviewed diff.
   The orchestrator checks this and records the target branch and merge
   SHAs in the PR description's *Merge readiness* section. A target
   change or any diff change requires re-review.
   **PO acceptance:** The orchestrator records the assigned PO GitHub
   login in the PR. The assigned PO records the acceptance or rejection
   on the canonical issue, naming the feature PR, exact accepted head,
   criteria, and evidence. Link the acceptance from the PR and verify
   the comment author and accepted head. A new head needs fresh
   acceptance unless the orchestrator records that it qualifies for
   the byte-identical base-only update exception above. Any change to
   accepted scope requires a fresh decision.
4. **The template is the price of entry.** PRs use
   `.github/pull_request_template.md` in full: gate/workstream served,
   findings and open items touched, evidence links, docs checklist, test
   evidence, safety declarations, review routing. An incomplete template
   is not reviewable.
5. **Agents prepare, Marshal merges.** Agents prepare branches, PRs,
   evidence, and the QA/architect reviews; the merge (and with it the
   approval) is Marshal's alone. Gate tags remain manual and
   Marshal-only.
6. **Branch protection (owner action).** Protect both `dev` and `main`.
   In each branch ruleset enforcing PRs and CI, leave the bypass list
   empty. Set **0 required GitHub approvals** and
   **CODEOWNERS review not required** so the role reviews and Marshal's
   merge are recorded as described above. Require status checks by CI
   job display name. The required baseline is `rustfmt`,
   `clippy (-D warnings)`, `nextest`, `cargo doc (warnings denied)`,
   `cargo-deny`, `gitleaks`, `agent-guard`, `mdbook (link check)`,
   `docs facts`, `openapi drift`, `flowgraphs (python)`,
   `flowgraphs (gnuradio)`, and `tsduck analyze`. Set the expected
   source for each context to GitHub Actions. Confirm each context
   runs on PRs to the target before requiring it. Then verify both
   branches actually enforce the full baseline. Require up-to-date
   PRs, block direct pushes, force pushes and deletion, allow merge
   commits only into `dev`, and retain merge commits on `main` for rollups.

   Enforce Marshal-only merges in a separate branch ruleset with
   **Restrict updates** and PR-only bypass limited to Marshal. If
   using a role as the bypass actor, verify Marshal is its sole
   holder. Keep the PR and CI rules active even for that actor.
   Both branches must allow Marshal to merge a compliant PR, and block
   a PR with a failing required check and an attempted merge by another
   contributor.
   **Required checks grow with CI:** a required check that never reports
   blocks every merge, so each new CI job (schema + lineup CI next) is
   added to the required list in the same PR that introduces it — never
   before.

## 7. Hardware safety and the closed-plant doctrine

These are hard rules with legal weight:

- **Closed plant, always.** RF lives in terminated coax. Dummy load first
  on every new TX path; leakage sweep before connecting the plant. OOB
  carriers sit in the FM broadcast band (104.2/107.75/107.40 MHz) —
  shielding and termination are policy, not preference. A hub or bench
  that radiates gets shut down.
- **Destructive box operations default to the sacrificial unit.** Code
  download campaigns, Cold Initialize, flash write-back: sacrificial
  DCT2000 first, verified recovery path (D0) before any fleet box.
  Destructive ops require typed confirmation from Marshal — state exactly
  what will happen and wait for an explicit yes.
- **Flash recovery before download** (r3 F3-3 / r4 F4-3): no download
  enable until dump + verified restore works via *two* routes
  (TL866 + 68k BDM).
- NVRAM-battery-dead boxes (E 09) are normal fleet reality; the
  factory-init message path is the fix, not soldering (r4 F4-4).
- CPSC 02-227 cord check is part of census; never power an unchecked box.

## 8. Technical constraints to honor in code

- **MPEG-2 MP@ML 480i only** for video (AC-3 192–384 kbps or MP2 audio);
  the fleet decodes nothing newer. ffmpeg lint runs in CI.
- **J.83 Annex B** (DCII mode), 64/256-QAM; lineup ≤860 MHz (box tuner
  ceiling; the SEM goes to 861). Each install runs one channel plan at a
  time, STD or HRC, and can change it later (Marshal, 2026-12-25; ADR-008
  decision 7). The plan must agree across SEM config, `lineup.yaml`, and
  the VCM (r4 F4-8).
- **DCII-flavored PSI/SI**, not vanilla MPEG: GI/Motorola PAT/PMT/CAT
  shape, validated box-side via d 15/d 16 (r4 F4-6). CA descriptors
  were stripped from PMT/CAT on 2026-12-09 (#118) with ADR-007's
  retirement of M3; the former DCII CA message families survive as
  `reserved` shells in `oob-msg` for a future custom-CA profile but
  are not emitted on the wire.
- **EMM provider ID 0x0000/0x0001** on the OOB stream from day one — wrong
  values force boxes to re-hunt (install manual).
- **Downlink is a separate project** (ADR-006). Oob emits a clear-tier
  cable headend; Downlink produces the station feeds Oob ingests. The
  seam is **one program-feed wire + four sideband wires**: the
  program-feed TS to the modulator adapter, plus library/metadata,
  listings-feed, lineup/VCM mirror, and the Oob → Downlink outbound-only
  monthly upstream-report rollup (CSV + XML, NCTA-style, PPV fees /
  carriage counts / churn — ADR-006 2026-12-12 amendment extending
  Decision 1, feeding the Customer Manager chain per ADR-011 D3).
  Graphics packages ride existing library/listings wires, not a wire of
  their own. Oob Console exposes a **read-only** Downlink embed as an
  in-context widget inside Customer Manager and VueGuide+ Studio; write
  affordances (PPV purchase-on-behalf, graphics-package grab) land in
  oob-dac only.
- OOB stream: QPSK 1.024 Msym/s (2.048 Mb/s; 1.544 Mb/s is the SCTE 55-2
  Mode B rate, not ours), asynchronous, null-stuffed; the flowgraph owns
  timing as the clock master and pulls from oob-mux's pacer (ADR-002,
  F6-2). Insertion bandwidth budget ~1000 Kbps for DAC traffic, shared by
  traffic classes C0–C5 (F6-3).
- **Period-authentic behavior is a feature:** 68k-era guide redraw lag is
  not a bug; degradation modes (carousel freeze on outage, `E 01` on OOB
  loss) are to be reproduced faithfully, not papered over.
- Guide fidelity target is **residency-first**: whatever app the fleet
  census finds (expected i-Guide). The R12 substitute grid, if ever
  reached, is themed **Navigator/Passport**, with the headend-rendered
  Prevue-style video guide channel as the cheaper fallback (r3 F3-4).
- Enrollment order is manual-confirmed: **factory-init → unit-creation →
  connect** → VCM/region/inband-processor/general → polls/disconnect
  (r4 F4-4). There is no OTA auto-enrollment; the unit DB *is* enrollment.

## 9. Console and interconnect phasing

- **Oob Console** phases C0–C5 (Console spec §5), with a C6
  Trafficking overlay added by ADR-006 (2026-12-09, accepted
  2026-12-11; the 2026-12-12 MVP ruling retained it as one of the
  three overlay slots). C0 — the
  experiment workbench — is a **G1 exit requirement**, not a side
  project. Console is API-first: it ships no logic the WireLink-verb
  admin API doesn't expose, and its six operator journeys must pass
  without SSH by G6. The MVP applet budget (5 primaries + 3 overlays +
  1 poppable) is named in §0 and detailed in ADR-005 / the Console IDS.
- **Interconnect R0–R5** is stretch S2: no schedule weight until G6.
  Do not build hub code pre-G6 except `site.yaml` schema (R0).
- S3 (analog tier) is registered but unscoped; do not start it.

## 10. Toolchain (pinned)

- Rust via `rust-toolchain.toml`; `cargo clippy`, `fmt`, `deny`,
  `nextest`, `criterion` (bit-rate benches for the insertion shaper).
- Console: Node LTS + pnpm + Vite + TypeScript; vitest; types generated
  from `openapi.json`.
- Lab glue: Python 3.12 + uv; pydantic schemas mirror CI validation.
- Docs: mdBook 0.4.52 + mdbook-linkcheck 0.7.7 (pinned in CI; locally
  `cargo install --locked mdbook --version 0.4.52` and likewise
  `mdbook-linkcheck --version 0.7.7`); docs scripts are stdlib-only Python.
- Deploy: Podman + podman-compose, rootless, images pinned by digest;
  host-net/macvlan for playout multicast (r4 F4-7).
- PHY: GNU Radio 3.10 flowgraphs in-repo. The supported OOB TX radios are
  ADALM-Pluto (range hack at every hunt carrier), HackRF One clone, and
  LibreSDR; the B220 (UHD) is authorized and becomes supported with #230.
  None is tested yet. The primary is chosen at the G0.5 bench by the F4-1
  level log (supersedes F4-1's HackRF-primary assignment per Marshal,
  2026-11-23; see §0).
- RE workbench: Ghidra (m68k), binwalk, capstone, imhex (pattern templates
  double as wire-format drafts), minipro, 68k BDM, sigrok.

## 11. What agents must not do

- Do not declare gates passed, create gate tags, or disposition findings.
- Do not commit secrets, dumps, or key material in plaintext — or paste
  them into chat, issues, or PRs.
- Do not bypass paywalls or fetch restricted documents; if a source
  (e.g., SCTE 55-1) needs acquiring, flag it to Marshal. (SCTE 55-1
  is a nice-to-have per ADR-001 §4, not a gate blocker.)
- Do not "improve" period-authentic behavior (redraw lag, degradation
  modes) — fidelity targets come from the census and the docs.
- Do not start work whose gate entry criteria are unmet, and do not give
  surplus-hardware finds any planning weight (opportunism only).
- Do not approve, merge, or self-review pull requests, and do not
  comment on PRs unless you are oob-qa (bugs) or oob-architect (drift).
  Declared features merge only when Marshal merges them, after the
  required reviews are current (§6). Use PRs for every change to `dev`
  and `main`, including typo fixes through the light path.
- Do not write, edit, move, or remove a `waived by Marshal` line in a PR
  description, except as the orchestrator quoting Marshal verbatim
  (§6 rule 2).
- Do not touch live cable plant, licensed services, or anyone else's
  content — ever.

## 12. Definition of done for an agent task

A task is done when: code builds with warnings denied; tests pass under
nextest; schemas and lineup CI are green; OpenAPI drift check is clean;
docs updated in the same commit (same-commit rule); experiment claims
have captures; the PR text states which gate/workstream it serves and
which findings/open items it touches; and — for any declared feature —
the required reviews (§6 rule 2) are completed on the head commit with
no findings standing (or waived by Marshal), oob-po has recorded
acceptance on the issue (§14 step 8) — or, for a PR with no issue
because it is Marshal's direct request, his merge is the acceptance —
and the PR is ready for Marshal to merge (his merge is the approval,
§6). Work that can't meet this stays a draft and says why. A feature
integrated on `dev` still awaits the reviewed rollup to `main` before
the issue is ready for gate review.

## 13. Role agents

This repo carries a ten-agent roster under `.github/agents/` — architect,
PM, PO, core dev, RF dev, console dev, QA, scrum master, research
expert, and live bench assistant — plus a README defining the Oob project
board (fields, columns, labels, standing rules). Every agent in this repo works as exactly one of
those roles at a time, with one exception: the **orchestrator** (the
main Claude Code session, §14), which routes work between roles and does
no role's work itself except to bootstrap the roles. The role files
refine this contract, never replace it. `.claude/agents/` holds a Claude Code subagent for each role — a thin
launcher that loads this contract and the role file, so there is one
source of truth per role. Board conventions (gate/workstream fields,
`Blocked (entry criteria)` state, Done = gate-passed only, feature PRs
merged by Marshal after the required reviews (§6 rule 2) and oob-po
acceptance (§14 step 8)) are binding on all roles.

## 14. Agent-driven workflow (roles build, not just review)

Work is done by the roles themselves, each running as its own subagent
task. The main session is the **orchestrator**: it reads the board, hands
each step to the role that owns it, and relays results to Marshal. It does
not do a role's work itself when a role exists for it.

| Step | Role (subagent) | Builds |
| --- | --- | --- |
| 1. Shape | **oob-po** | Shapes feature issues after Marshal authorizes their scope (§1). Issues name one outcome, acceptance criteria, gate, workstream, findings and open items |
| 2. Plan | **oob-pm** | Verifies feature authorization and scope before `Ready`. Sets board fields, sequences work against gate entry criteria, links dependencies, and names blockers |
| 3. Design | **oob-architect** | Before an issue enters `Ready`: an ADR (new decision) or a design note on the issue (interfaces, crate placement, data ownership). Issues that touch boundaries, wire formats, the PID plan, or the API surface need this sign-off. The architect consults the dev role that will build it; dev roles are consulted on ADRs, not reviewers |
| 4. Research | **oob-expert** | Cited research notes on request from any step; never code |
| 5. Build | **oob-dev-core** / **oob-dev-rf** / **oob-dev-console** | Builds one `Ready` issue after scrum confirms the claim, using a separate branch and worktree for parallel work. Lands code + tests + docs in the same commits and opens the feature PR with the full template (§6) |
| 6. Review | **oob-qa** then **oob-architect** | The required reviews at the head SHA (§6 rule 2): QA for bugs and fixes, architect for drift; one combined review when a reviewer authored the PR |
| 7. Fix | the authoring role | Pushes commits that resolve each finding, citing it in the commit message, or disputes it in the PR description (§6 rule 2); the required reviews re-run on the new head |
| 8. Accept | **oob-po** | Once the required reviews are clean, the assigned PO records accept or reject against the acceptance criteria **on the issue**, with the PR and exact head (§6 rule 3). Acceptance is a merge criterion (§12). On reject, oob-scrum returns the card to `In progress` and the authoring role fixes the gaps the PO names |
| 9. Flow | **oob-scrum** | Confirms claims, enforces WIP and gate entry, and moves cards `Ready` → `In progress` → `In review`. Moves a feature to `Gate review` after its changes land on `main` |
| 10. Merge | **Marshal** | Merges (the approval); gate tags, dispositions, and `Done` stay his |

Rules for running roles as subagents:

- **One role per subagent run.** A subagent never switches roles mid-task;
  a handoff is a new subagent call for the next role.
- **Dev work with agents is one issue per subagent run.** Human
  contributors may also work directly. Each contributor uses the same
  Ready, claim, evidence, and review rules. Scrum verifies feature
  authorization and scope before confirming a named human owner.
  For existing feature cards without authorization recorded, confirm
  it before a new claim and leave historical work records intact.
  Independent `Ready` issues may run in parallel, each with its own
  branch and checkout. Scrum enforces workstream limits and sequences
  overlapping changes (see the [board rules](.github/agents/README.md)).
- **Bench sessions run live.** When Marshal asks for a bench session, the
  main session works as **oob-bench** and not as the orchestrator until he
  ends it, because live lab work cannot wait on a relay. One role at a time
  still holds: anything outside the session is a handoff. A bench session
  waives no gate entry criterion, limit or safety rule (§1, §7), only
  Marshal starts a transmitter, and its log reaches `dev` by PR with
  oob-qa judging the evidence. Its commits carry `Oob-Role: oob-bench`.
- **Every subagent returns** what it changed (issues, branches, PRs,
  commits by SHA), what it could not do, and the next role's handoff.
- **Board access.** PM and scrum update the upstream Projects board
  using authorized accounts. Marshal grants intended contributors
  read access to the private project. Contributors without Projects
  access can use the public upstream issue to request a Ready check,
  claim the work after scrum confirms it, and post status. Any GitHub
  CLI scope changes are made by the account holder.
- **Credentials.** A contributor's agent uses that contributor's
  account and only the access needed for the assigned role. Never share
  Marshal's credentials or grant contributors a merge-capable token.
  Subagents must never call merge, approve, or admin endpoints.
  Marshal's own agent sessions use the command guard below because
  their login may have owner permissions. The same guard applies to
  contributor sessions. **Marshal chose option (b), a command guard
  (2026-11-22):**
  - `ops/agent-guard.py` blocks shell commands that merge or approve PRs,
    change repository admin settings (protection, rulesets, secrets,
    repo settings), read, print, or change the `gh` login, call the
    GitHub API through curl/wget, force-push, push to `main`, or edit the
    guard and hook files. Rules match within one command (pipes, chains
    and new lines split commands); a few deliberately look further and
    only ever block more. Heredoc text (commit messages, PR bodies, the
    usual `"$(cat <<'EOF' …)"` form) is ignored unless it is fed to
    `gh api` or an interpreter such as `bash` or `eval`. The CI job
    `agent-guard` runs `python3 ops/agent-guard.py --self-test` and
    `python3 ops/check-agent-hooks.py`. The checker requires each hook's
    exact keys (an unknown key could disable it), event, matcher, and a
    minimum timeout in the tool's own unit; rejects `disableAllHooks`;
    requires one identical launcher; and runs every launcher with its
    tool's payload both in the checkout and in a throwaway repo whose
    checkout lacks the guard, expecting a merge blocked and `git status`
    allowed. It cannot tell whether a tool honours a key it ignores at
    runtime; QA reviews CI-workflow changes (the checker's own step lives
    in `.github/workflows/ci.yml`, which the guard does not lock).
  - **Changing branch doesn't disable it or brick a session** — on any
    branch that carries the hook files (everything cut after this guard
    landed). Every hook file runs the same launcher: the checked-out
    `ops/agent-guard.py` if present, otherwise the copy on `origin/main`,
    otherwise the newest commit on a remote-tracking branch that has it
    (never an agent's local-only branch); outside a git repo it does
    nothing. A branch cut before the guard has no hook files of its own;
    Claude Code keeps the hooks it loaded at session start, but other
    tools reading that checkout run unguarded.
  - **It fails closed on what it can see:** its own errors, and a
    shell-tool payload with no readable command (an unknown payload
    shape), both block with a message. A non-shell tool that reaches the
    hook (a tool ignoring the matcher) is let through.
  - **It is wired for everyone who clones the repo.** This is a public
    repository, so each tool's per-repo hook file is committed and points
    at the same guard; CI (`agent-guard` job) runs the self-test and checks
    every file still calls it:

    | Tool | Hook file (committed unless noted) | If the guard can't start or times out |
    | --- | --- | --- |
    | Claude Code | `.claude/settings.json` (PreToolUse/Bash, plus edit-deny rules) | command runs |
    | Cursor | `.cursor/hooks.json` (beforeShellExecution, `failClosed`) | command blocked |
    | Gemini CLI | `.gemini/settings.json` (BeforeTool/run_shell_command) | command runs |
    | Codex | `.codex/hooks.json` (PreToolUse/Bash, `--format codex`) | command runs |
    | GitHub Copilot CLI / cloud agent | `.github/hooks/agent-guard.json` (preToolUse/bash) | blocked if it can't start; runs on timeout |
    | Kimi Code | user-level only: run `uv run --python 3.12 python3 ops/install-agent-guards.py` (installs or updates the `ops/agent-guard.kimi.toml` entry in `~/.kimi-code/config.toml`) | command runs |

    The column above covers what the guard can't control: a missing
    `python3` or a hook timeout. **Python versions:** the guard itself
    runs on any `python3` (3.9+); the installer and
    `ops/check-agent-hooks.py` need 3.11+ (the §10 pin is 3.12, recorded
    in `.python-version`). `python3` is part of the pinned
    toolchain (§10), so a working setup has it.

    Most tools ask you to trust a folder or review its hooks (`/hooks`)
    before project hooks run; a contributor who declines has only this
    rule. Only Claude Code also blocks *file-tool* edits of the guard and
    hook files; elsewhere only shell edits are blocked.
  - **Other AI tools** call it from their own pre-command hook as
    `python3 ops/agent-guard.py --check "<command>"` (exit 2 = block).
    A tool with no pre-command hook is covered by this rule only.
  - It is best effort: pattern matching can be evaded by deliberate
    obfuscation. **Known, accepted gaps** (recorded at Marshal's merge of
    PR #10, not pursued further): `cp -t <dir> <file>`; acting on a
    guarded file by a generic bare name from inside its directory
    (`cd .claude && rm settings.json`); `git apply` of a patch that edits
    a guarded file; and the CI workflow `.github/workflows/ci.yml`
    itself, which QA reviews rather than the guard locking. A guarded
    file inside any other checkout is protected too, by design. The alternatives Marshal did not choose — (a) a bot
    account or per-role token without merge/admin rights, (c) an
    allowlisted GitHub wrapper — remain the way to make it airtight.
  - Changing the guard or any hook file above is Marshal's job; agents
    are blocked from both, and a PR that weakens them is a drift finding. Running-system credentials
  are a product concern, not an agent one: per ADR-003 and r6 F6-10,
  oob-dac's policy layer requires the owner role and a short-lived
  confirmation token for destructive operations, and the running system
  holds no GitHub credentials (it opens no PRs).
- §11 still binds every subagent: no merging, approving, gate tags,
  dispositions, or moving cards to `Done`.
