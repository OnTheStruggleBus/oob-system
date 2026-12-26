# ADR-003 — Configuration, Extensibility and Distribution Model

- **Status:** Accepted — Marshal, 2026-11-22; amended the same day by
  Marshal's rulings on PR #11 review findings QA-6 (box types) and QA-7
  (sacrificial-only CDL lock) — see "Marshal's rulings" below
- **Date:** 2026-11-22
- **Deciders:** Marshal (decision); oob-architect (author role, recording
  Marshal's amendment)
- **Addresses:** r6 F6-4 (accepted **with amendment**: this ADR *is* the
  amended delta and replaces the one proposed in r6). Amends the context of
  r6 F6-5, and with it r5 F5-12.
- **Builds on:** ADR-001 rev 8 (what to build); ADR-002 (how the running
  system is shaped). This ADR decides *who configures the running system,
  where that configuration lives, and what the project distributes*.

## Context

r6 F6-4 found two write paths into one "single source of truth".
AGENTS.md §5/§6 said `ops/units.yaml` and `ops/lineup.yaml` change only
through git, by a pull request Marshal merges after role reviews. The
Console spec said every UI edit is a commit, and its enrollment wizard
committed to `units.yaml`. Branch protection makes the second path
impossible, and a local clone would silently fork the source of truth.

The delta r6 proposed kept git in charge of design-time configuration
(the Console would *open PRs*) and exported operational state to a
machine-written `ops-state` branch. Marshal accepted the finding but
amended its delta. In his words (2026-11-22):

> "This needs to be self contained fully user configurable"

> "Shouldn't open PRs to add boxes beyond new box _types_"

> "Think of this like BOSS it should be fully user configurable and meet
> the ability or end users to do most things or fork the project and do
> other things. It is a faithful not infiging recreation of this service
> for hobbiests and archival preservation"

On distribution he chose **ship sample content**, a **community pack
format**, and **firmware import tooling**. He did **not** choose "allow
user content", so the no-broadcaster-content rule stands: playout loops
and guide listings remain self-authored.

Forces at play:

- **Who the user is.** Oob is run by hobbyists and archivists on their own
  benches, not only by the project's maintainer. They will never hold
  write access to this repository and should not need it.
- **Box-as-oracle still governs protocol truth.** The `verified` status
  must keep meaning "box-accepted, capture-referenced, reviewed".
- **Safety and legality.** The closed-plant doctrine, the secrets tier and
  the typed-confirmation rule must hold for every user, not only for
  Marshal's bench.
- **The DB is now the installation.** Once configuration is runtime state,
  losing the database means losing the install (F6-5).

## Decision

### 1. Product framing

Oob is an **operator system** that end users (hobbyists, archivists) run
themselves, like an operations/support system ("like BOSS"). Everything
needed to operate a headend is configurable **in the running system**.
Anything beyond that, users fork.

PRs, gates and role reviews govern **developing Oob**, never **operating
it**. The running system needs no git and no GitHub, and it opens no PRs.

### 2. Three layers of change

| Layer | What it covers | Where it lives | How it changes |
| --- | --- | --- | --- |
| **1. Operating the headend** | boxes (enroll, retire), the unit operational record, lineup, PID plan, traffic-class budgets (F6-3), entitlements, campaigns, guide listings, the brand skin slot | oob-dac's store (one sqlite file, F6-5) | Console or API, at runtime |
| **2. Message templates** | user-defined message templates | oob-dac's store; created or imported in the Console, exportable | Console or API, at runtime; import/export as community packs |
| **3. Oob code and box types** | new protocol behavior, encoders, subsystems, and **box-type profiles** (capability profile, hunt list, firmware/CDL handling settings) | this repository (box-type profiles in the upstream catalog, `ops/units.yaml`) | upstream PR through the gate process, or a fork |

Layer 1 rules:

- **Server-validated on every save.** The schema checks and the
  lineup ↔ VCM ↔ playout ↔ SEM consistency check move from CI into
  oob-dac's save path. CI keeps running the same validators over the seed
  data (§6).
- **Revision history and rollback** for every configuration object, in
  the store.
- **Append-only journal** of every change (who, when, what, before/after),
  the same audit path F6-10 writes commands to.

Box-type rule (Marshal, QA-6): **boxes of known types are runtime; a new
box type is added only through an upstream PR or a fork.** Adding,
enrolling or retiring a box of a type in the catalog never needs a PR
(Layer 1). Operators cannot create new box types at runtime; the
running system reads box-type profiles from the upstream catalog it
shipped with (or a fork's).

Layer 2 rule: user-defined message templates load at runtime, labelled
`user-defined`; promotion to `verified` is by upstream PR (§3).

### 3. Trust labels

- Upstream box-type profiles and templates keep the evidence statuses
  `documented` / `hypothesized` / `verified`. `verified` still requires a
  capture referenced in a **reviewed upstream PR** (F6-6, F6-7).
- Any template a user creates or imports — and any other pack content
  (lineups, guide themes, brand skins) — is labelled **`user-defined`**.
  The Console shows the label everywhere the item is used. Box-type
  profiles are never `user-defined`: they come only from the upstream
  catalog (or a fork's).
- Users can contribute upstream by PR with their evidence; promotion to
  `verified` follows the normal evidence rule.

### 4. Distribution

**Oob ships:**

- the code and the docs;
- **self-authored sample content** so a fresh install works out of the
  box: demo MPEG-2 MP@ML 480i loops, sample listings, a demo lineup, and
  the upstream box-type profiles;
- a **community pack** import/export format for message templates,
  lineups, guide themes and brand skins. A pack may reference or carry
  box-type profiles **only as upstream-sourced data** (an existing
  catalog entry, identified by its upstream ID); it cannot introduce a
  new box type, and an import that would is refused. A pack **never**
  contains firmware, keys or box-identifying data: the exporter strips
  them, and refuses to export when it cannot;
- **firmware import tooling** to dump, verify and import firmware from the
  user's *own* boxes into a local encrypted store, under the existing
  safety rules: sacrificial box first, and a two-route verified restore
  (D0, r3 F3-3 / r4 F4-3) before any write-back. This write-back
  precondition is unchanged by the QA-7 ruling, which covers only the
  CDL campaign lock.

**Oob never ships:** firmware images, flash dumps, key material
(including the FPK constant), serials or Unit Addresses, or broadcaster
content. Box-identifying data stays local to an installation unless the
user explicitly exports it.

"Community pack" is a **format**, not a component; it adds no name to the
AGENTS.md §4 set.

### 5. Guardrails stay server-side

Full configurability is safe only because oob-dac refuses unsafe
configuration for every client: Console, scripts, forks' front-ends,
agents. On save it rejects at least:

- a lineup above 860 MHz (the box tuner ceiling);
- an STD/HRC mismatch across SEM plan, lineup and VCM (r4 F4-8);
- an EMM provider ID other than 0x0000/0x0001 on the OOB stream;
- traffic-class floors and caps that starve C0 system (F6-3).

> **Note (2026-12-26), Marshal's ruling.** One more refusal joins this list: a
> lineup with a **channel that overlaps the OOB carrier**. Asked in the
> orchestrator session whether the headend should refuse to save such a
> lineup, he said "yes, refuse to save it". Like the
> other lineup checks here, it is not built yet; the details are being
> designed on #26.

Destructive operations need the F6-10 policy layer: owner role, a
short-lived confirmation token bound to (operation, target serial),
dry-run as the default for bulk operations, the sacrificial-only CDL
lock below, and every command in the audit log.

**Sacrificial-only CDL lock** (Marshal, QA-7): a **per-install,
owner-role setting, ON by default**. While on, CDL campaigns may target
only units flagged sacrificial. Turning it off requires only the F6-10
destructive-operation confirmation token; the product imposes no D0
evidence requirement. This replaces F6-10's "config flag Marshal flips
until G4 passes" for installs.

This setting governs **installations**, not this project's process:
AGENTS.md §7's flash-recovery-before-download rule (sacrificial unit
first; dump plus verified restore by two routes before any download
enable — r3 F3-3 / r4 F4-3) still binds the upstream project's own lab
and its agents.

### 6. Repository consequences

- `ops/lineup.yaml` and `ops/units.yaml` become **seed / example install
  data** plus the **upstream box-type catalog**. **No box instance is
  committed to git.** The install loads the seed into the store on first
  run; after that the store is authoritative.
- **Optional YAML export** of runtime state, for backup and diffing, is a
  local feature. It is never a gate and never pushes anywhere.
- The **`ops-state` branch** idea from r6 F6-4's original delta is
  **replaced** by this local export.
- Because the database is now the installation, F6-5 adds **one-click full
  backup / restore** and **whole-install export** (amending F5-12: the
  unit DB is no longer "derived, excluded from backup").
- **AGENTS.md §6 rule 2 "Scope" note** about Console-opened config PRs is
  resolved: the running system opens no PRs, so no rule is needed.

### Marshal's rulings on QA-6 and QA-7 (2026-11-22)

PR #11's oob-qa review raised two questions this ADR could not settle
from Marshal's original words. He answered both in the orchestrator
session, choosing these options:

- **QA-6 — "New types need a PR":** "Boxes of known types are runtime; a
  new box type is added only through an upstream PR or a fork."
  Recorded in §2 (box-type rule), §3 and §4.
- **QA-7 — "Owner toggle only":** "Per-install owner setting, default on,
  unlock needs only the confirmation token." Recorded in §5.

## Options Considered

### Option A — Runtime-configurable operator system; git for code only (SELECTED)

**Pros:** matches who the users are; enrollment and lineup edits are
everyday actions with no repository access; one source of truth per
installation (the store) with history, journal and rollback; the gate
process stays focused on the code it was built for.

**Cons:** validation and guardrails must be built into oob-dac rather than
borrowed from CI; backup becomes a product feature, not an afterthought;
`user-defined` content needs clear labelling so it is never mistaken for
`verified`.

### Option B — r6's proposed delta: design-time config PR-gated, operational state exported to an `ops-state` branch

**Pros:** every design-time change gets a review; diffs live in git.

**Cons:** every user needs a GitHub fork and an approval loop to change a
lineup; the running system depends on git hosting; "PRs to add boxes"
contradicts Marshal's direction. Superseded by Marshal's amendment.

### Option C — Everything in git (the original AGENTS.md §5)

**Cons:** impossible under branch protection for a daemon, and it forks
the source of truth when run against a local clone (the F6-4 attack).

## Consequences

**Easier:**

- A hobbyist can stand up, enroll and run a plant from the Console alone.
- Forks are a supported path, not a workaround.
- The upstream repository stays free of any one installation's fleet.

**Harder:**

- oob-dac needs a configuration store with revisions, a journal, and the
  validators that used to live only in CI.
- Backup/restore and whole-install export must work and be drilled.
- The pack exporter must reliably strip or refuse identifying data.

**To revisit:**

- the community pack format's schema and versioning (spec to follow);
- how upstream profile updates merge with a user's modified copy.

## Action Items

1. [x] Marshal: decision recorded (2026-11-22).
2. [x] oob-architect: rewrite the Console spec configuration sections to
   this model (landed with this ADR: principle 2, §2 architecture,
   enrollment wizard, Discovery Lab and template editor, §4.5
   validation, §4.10 class budgets, §4.14, the M6 journeys).
3. [x] oob-architect: follow-up sweep (r6 disposition PR, QA-3): VOD
   spec §4 data model, Reproduction Plan §3.2 terminal schema and §5 repo
   tree, ADR-001 decision summary (lineup source of truth), §2 estate
   force and §9 configuration bullet.
4. [ ] oob-dev-core (Slice D): oob-dac configuration store with revision
   history, rollback, append-only journal, and save-path validators
   (schema, lineup ↔ VCM ↔ playout ↔ SEM, §5 guardrails); one-click
   backup/restore and whole-install export (F6-5).
5. [ ] oob-po: issues for the community pack format spec, the firmware
   import tooling spec, and the seed/sample-content set.
6. [ ] oob-dev-core: convert `ops/lineup.yaml` / `ops/units.yaml` to seed
   data plus the upstream box-type catalog when they are first created;
   no box instance in git.

## Addendum — 2026-12-09 (Marshal, orchestrator session 2026-12-09)

Batched with ADR-006 through ADR-013 and the amendments to ADR-002 and
ADR-005. The decisions above still stand; this addendum records the
deltas the batch introduces.

- **§2 (one control plane).** ADR-006 affirms F6-4 across the Downlink
  seam: Oob and Downlink each hold their own write path; neither
  writes the other. Lineup/VCM is Oob's; schedule/library/listings are
  Downlink's; both expose read-only mirrors over the seam wires. The
  Trafficking overlay (C6) reads schedule and writes only Oob-local
  reconciliation state. MCP destructive tools (ADR-012) are subject to
  the same F6-10 policy layer as the Console; the MCP server is
  localhost-only by default.
- **§4 (distribution).** Oob ships the homebrew DCT2000 reference
  firmware under **GPL-2.0-only** (ADR-010), a deliberate license
  split from Oob main's GPL-3.0-only to match the kernel/m68k embedded
  era (ADR-004 tier reasoning). Factory DCT2000 firmware stays in
  private storage per §5. Oob also ships **scenario packs** (ADR-011)
  and **theme packs** (ADR-013) as community-pack siblings: one
  envelope, `pack_kind` discriminates (`theme`, `scenario`,
  `brand_skin`, `box_type_profile`, `message_template`). The Chromium
  Prevue backend ships as a bundled Podman image (ADR-013 D6). Oob
  ships no CA material and no broadcaster content.
- **§5 (secrets tier).** ADR-007 removes DCII crypto from committed
  scope. The secrets tier shrinks to **captures-only** — box-identifying
  captures remain encrypted under the approved git-crypt tier or in
  private storage. FPK and CA-system IDs are no longer live concerns.
- **Layer-1 object list grows.** Add rows for:
  - `operator_identity`, `scenario_pack`, `scenario_event`,
    `history_event`, `operator_wall_config` (ADR-011 D1; accepted
    2026-12-11).
  - **Deferred, not yet in the Layer-1 list:** the subscriber chain
    `subscriber`, `subscriber_box_binding`, `ticket`,
    `fictional_subscriber` (ADR-011 D2 is open pending the Billing spec,
    Marshal 2026-12-10). They join the list only when that persistence
    owner is decided.
  - `firmware_prefs`, `firmware_revision` (ADR-010); revisions carry a
    `semver` string (Marshal's ruling 18).
  - `remote_library_binding`, `remote_schedule_binding` (ADR-006):
    transport is JSON/HTTPS, file-drop/rsync, or FTP (passive default,
    active opt-in per binding; anonymous allowed per binding; Marshal's
    rulings 16, 17).
  - `modulator_backend_config` (ADR-008), keyed by backend.
  - `theme_pack` rows and MCP server config rows (ADR-012, ADR-013).
- **Brand-skin slot paragraph.** Per ADR-006, the Downlink deployment
  supplies the brand-skin asset; the Oob slot still holds the slot and
  server-side validation. The Prevue callsign slot is an
  **empty-and-optional** per-deployment string in the operator identity
  bundle (ADR-011 D1(a)) and ships blank or as an obvious placeholder
  in sample packs (ADR-006 D9, Marshal's ruling 14). The Prevue
  renderer runs without a callsign (blank strip or placeholder).
- **F6-10 policy layer scope.** MCP destructive tools are subject to
  F6-10 (ADR-012 D4). The `sacrificial-only CDL lock` (QA-7) stays as
  an owner-role setting; a new **`sacrificial-unit-verified`** label
  attaches at G4 on any firmware-subtree or physical-DCT2000 card
  (Marshal's ruling 8; the board-rule record itself is in the board
  README, not in this ADR).
- **Max 10 boxes is schema-CI only** (Marshal's ruling 13). The 10 is
  the hobbyist profile statement, enforced on `ops/units.yaml` seed-
  data schema CI. **No save-path validator** refuses an 11th save at
  runtime. Homelab-friendly stance.
