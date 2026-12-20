# ADR-011 — Operator Layer (identity, scenarios, gameplay loops, operator wall, subscribers)

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role);
  oob-dev-console and oob-dev-core (consulted; AGENTS.md §14 step 3)
- **Addresses:** Marshal's operator-layer ruling of 2026-12-09:
  hobbyist posture, max 10 physical boxes profile (schema-CI only, not a
  save-path lock), identity bundle, scenario packs, gameplay loops reusing
  period-authentic degradation, operator wall + history ledger,
  subscribers as a first-class entity, poppable wall at `/wall`. New
  workstreams **W10 operator-layer** and **W-ops operations/scenario**
  (Marshal's ruling 1); WIP cap one W10 in flight at a time
  (Marshal's ruling 7).
- **Builds on:** ADR-003 (F6-10 policy, revisions, journal, community
  packs), ADR-005 (applet contract, overlay vs journey vs pop-out),
  ADR-006 (brand-skin slot, callsign slot empty-and-optional),
  ADR-009 (virtual boxes scale past physical count),
  ADR-013 (theming system; scenario packs ride the community-pack
  envelope as siblings per Marshal's ruling 6).
- **Does not decide:** scenario-pack fiction details; subscriber UI
  minutiae; which specific generator UI widget drives era/region/palette
  (that is ADR-013 D3).

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- **D2 reopen amendment (Marshal, 2026-12-10, PR #168 design-conflict walk-through):** walk back "Subscribers as a first-class entity in `oob-dac`". Persistence owner is **Open — pending Billing spec**; see D2 below. The Customer Manager mockup scope under IDS §5 and §14 is unchanged (runtime ownership and backend decision remain open).

- **Console budget amendment (Marshal, 2026-12-09, PR #168 review):** expand the budget to **5 primary journeys + 3 overlays + 1 poppable wall**; count the emulator applet as the third overlay (ADR-005/ADR-009).

- **Scope:** hobbyist, closed-plant only. Max 10 physical boxes +
  virtual boxes. **Schema-CI check on seed data; no save-path lock**
  (ruling 13, looser than the architect-proposed hard validator).
  Homelab-friendly stance: an 11th DCT2000 save is not refused at
  runtime.
- **Commercial deployment is unsupported** (a scope/support statement,
  not a license restriction — see decision 4).
- Four operator-layer surfaces: identity bundle, scenario packs,
  gameplay loops, operator wall + history ledger.
- Subscribers as a first-class entity in `oob-dac`, scale past the
  physical+virtual box count on paper, temporal box↔subscriber
  mapping, F6-10 policy on reassign.
- **Operator wall placement: both framings** — a Console journey AND
  a poppable standalone page. **URL: `/wall`** (Marshal's ruling 11).
  One UI code path, two framings.
- Prevue callsign slot is **empty-and-optional** (ruling 14); the
  renderer runs without one.
- **Scenario packs + theme packs ride the community-pack envelope as
  siblings** (ruling 6).

## Context

Oob is not an enterprise product. It is a hobbyist platform for
operating a lab-scale cable plant with faithful period-authentic
behaviour. The operator layer makes that explicit: it turns a working
plant into a playable, scriptable operator experience with persistent
history, fictional subscribers, failure injection reusing the
period-authentic degradation modes (§8), and a NOC-style wall view.

Forces:

- **Hobbyist posture.** Scope is a personal lab. The project is a
  reproduction, not a tool for someone's business.
- **Period-authenticity reuse.** §8 and §11 say we do not improve away
  redraw lag or degradation. ADR-011 harnesses this: NVRAM-death,
  VCM-update-failure, hunt-carrier-degradation become the gameplay
  loop.
- **Closed-plant (§7).** Fictional subscribers are a configuration
  object, not a service subscription. No real billing, no real
  customer data.
- **First-class subscribers.** The ruling adds subscribers as a
  top-level entity in `oob-dac`. They scale past the physical+virtual
  box count on paper.
- **Homelab-friendly cap (ruling 13).** 10 is the hobbyist profile
  statement, enforced as a seed-data CI check on `ops/units.yaml`
  schema; the runtime save path does not refuse an 11th box. The
  project *states* 10 and the sample content stays within it; the
  software does not police it.

## Decision

1. **Four operator-layer surfaces.**

   1. **Identity bundle.** One config in `oob-dac` seeding brand slot +
      unit DB defaults + Downlink station identity.
      - Fields: `operator_name`, `operator_display_name`,
        `callsign_slot` (empty-and-optional per ADR-006 D9 and ruling
        14; the Prevue renderer runs without it), `brand_slot_binding`
        (FK to brand-skin slot), `lineup_template_ref` (FK to a lineup
        template), `founding_date`, `era_tag` (e.g. `1997_upstart`,
        `1985_converted_1998`), `headquarters_label`.
      - Portable: export as `identity.toml`, import into another
        install.
      - F6-10 policy on destructive edits (e.g., swap the brand-slot
        binding on a live install).
   2. **Scenario packs.** Starting world + drama beats. First packs:
      - *1997 upstart with 32 channels* — green-field plant; limited
        channel count; aggressive growth beats.
      - *College-town micro-op* — small subscriber base; concentrated
        geography; weird lineup (weather channel + 2 college-run
        stations).
      - *Converting a 1985 analog plant in 1998* — fleet of older
        DCT2000s; legacy channel map; phase-in VCM updates.
      - Each pack declares: initial identity bundle, initial lineup,
        initial fictional-subscriber set (household size, tier,
        geographic cluster), initial unit DB entries (real + virtual
        boxes), initial scenario events in a scripted timeline (drama
        beats fire on wall-clock or elapsed-plant-time triggers).
      - **Scenario packs and theme packs ride the community-pack
        envelope as siblings** (Marshal's ruling 6). One
        `community-pack.json` manifest; `pack_kind` discriminates
        (`scenario`, `theme`, `brand_skin`, `box_type_profile`,
        `message_template`). ADR-003 §4 community pack machinery is
        reused; no new import/export path.
   3. **Gameplay loops reusing period-authentic degradation.**
      - **NVRAM dies.** A virtual box's `nvram_health` ticks down; at
        zero the box exhibits `E 09` and needs factory-init + re-enrol
        (AGENTS.md §8, r4 F4-4). The scenario pack schedules these.
      - **VCM update fails.** Scheduled VCM push to a sub-fleet hits a
        partial-failure state; operator must diagnose and roll back
        (ADR-003 revisions/rollback supports this directly).
      - **Hunt-table carrier degrades.** A carrier's SNR drops; boxes
        re-hunt; operator picks a healthy carrier from the hunt list.
      - **Fictional-subscriber trouble-ticket simulator.** A fictional
        subscriber "calls in" (a ticket appears in the operator wall);
        operator diagnoses via `d 02` / `d 15` scrapes, VueGuide+
        behaviour, unit DB state. Resolution options include "roll a
        truck" (no-op, a day passes), "remote reboot" (CDL command),
        "replace box" (reassignment).
   4. **Operator Wall + history ledger.**
      - **Operator Wall:** NOC-style status screen. Multi-row
        dashboard: plant health (OOB carrier SNR, SEM/adapter status,
        Downlink feed status), fleet summary (N boxes on-plant, M in
        error, hunt-table state), scenario timeline (next drama beat,
        ticket queue), subscriber summary.
      - **History ledger:** append-only scrapbook of lineup changes,
        outages, PPV events, box reassignments, scenario beats,
        firmware campaigns. Stored in `oob-dac` as `history_event`
        rows; append-only; exportable.

2. **Subscriber-entity ownership — Open, pending Billing spec** *(reopened by Marshal, 2026-12-10, PR #168 design-conflict walk-through).*

   The earlier draft of D2 ("Subscribers as a first-class entity in `oob-dac`") is **walked back**. Persistence owner for Customer Manager's state (subscriber records, box↔subscriber bindings, tickets, fictional ledger) is **unresolved**: whether the entity lives in `oob-dac`, in a separate billing crate/service, or elsewhere is a separate architecture decision tied to the Billing specification. The IDS §5 Customer Manager language ("runtime ownership and backend decision remain open") is the current contract.

   The tables sketched below are retained as a **non-binding reference design**, not an accepted schema. They illustrate the shape Marshal asked for in 2026-12-09 (first-class subscribers, temporal mapping, F6-10 on reassign, scale past the box count). Nothing in this ADR authorizes implementing them in `oob-dac` before Billing-spec resolution; the Customer Manager mockups remain design-only (S5) under Marshal's prior authorization.

   Reference sketch (non-binding until the Billing spec resolves persistence owner):

   - New tables alongside units, lineup, entitlements:
     - **`subscriber`** — fictional household. Fields: `subscriber_id`,
       `display_name`, `household_size`, `tier_ref` (FK to entitlement
       tier), `address_label`, `geographic_cluster`, `enrolled_at`,
       `terminated_at` (nullable), `notes`.
     - **`subscriber_box_binding`** — temporal mapping of subscriber ↔
       box. Fields: `binding_id`, `subscriber_id`, `unit_id`,
       `bound_at`, `unbound_at` (nullable). History is preserved;
       never DELETE.
     - **`ticket`** — trouble ticket from the simulator. Fields:
       `ticket_id`, `subscriber_id` (nullable for plant-wide),
       `opened_at`, `closed_at`, `symptom`, `root_cause_actual`,
       `resolution`.
     - **`fictional_subscriber`** — the generator's seed pool; a
       scenario pack may draw from it. Fields: `name`,
       `household_pattern`, `tier_distribution_hint`, `notes`.
   - **Easy reassign** flow: operator picks a box, picks a target
     subscriber, confirms. **F6-10 policy-gated** (owner-role +
     confirmation token because it rewrites entitlement binding).
     Entitlements re-derive from target subscriber's tier automatically.
     The current `subscriber_box_binding` is closed
     (`unbound_at = now()`), a new one is opened.
   - **Scale.** Subscribers may far outnumber boxes. 500 paper
     households served by 10 boxes is a legitimate scenario; a
     subscriber can be "pending install" (no `subscriber_box_binding`)
     indefinitely.

3. **Operator Wall placement: both framings.**

   - A **Console journey** in the Oob Console applet directory
     (ADR-005 contract), launchable from the shell nav.
   - A **standalone always-on pinned page** for the second-monitor
     labber at **URL `/wall`** (Marshal's ruling 11). Same code path;
     the applet can "pop out" into its own full-window surface
     (ADR-005 pop-out pattern, shared with the emulator applet in
     ADR-009 D5). One UI code path; two framings.
   - This puts the G6 Console budget at **5 primary journeys + 3
     overlays + 1 poppable wall** (Marshal's ruling 3). The primary
     list above (factory-init & enrol, lineup & VCM, VueGuide+ Studio,
     Code download campaign, Firmware prefs) was the 2026-12-09
     framing; the ADR-005 2026-12-12 addendum supersedes it with the
     app-named primary set **Fleet Operations, VueGuide+ Studio,
     Master Control, Customer Manager, Firmware Prefs** (Programming
     Director retired from the primary set; its surfaces fold into
     Master Control and VueGuide+ Studio). Overlays: Trafficking (C6,
     ADR-006), Art Director (theme-pack generator, ADR-013), and
     Emulator applet (ADR-009 D5). Poppable wall: Operator Wall at
     `/wall`.

4. **Scope limits.**

   - **Max 10 physical boxes + virtual boxes is the hobbyist profile
     statement.** Enforced in **`ops/units.yaml` schema CI** on seed
     data (Marshal's ruling 13). Not a runtime save-path validator:
     an 11th box save is not refused by `oob-dac`. The project *states*
     10 in docs and sample content; the software does not police it.
     Homelab-friendly.
   - **Commercial deployment is unsupported.** This is a **scope and
     support statement, not a license restriction.** Oob is GPL-3.0-only
     (the firmware subtree is GPL-2.0-only per ADR-010); the GPL permits
     unlimited commercial use of the program and bars further
     restrictions on the recipient (§§2, 10). ADR-011 states that a
     commercial headend deployment is out of scope for upstream — the
     project is a hobbyist reproduction, not a product — so no support,
     SLA, roadmap weight or conformance claim attaches to such use.
     Declared in the project README and the default scenario-pack text.
     Not enforced by code or by license.
   - **Closed plant only.** §7 remains the hard rule; nothing in
     ADR-011 relaxes it.

5. **Interaction with Downlink.**

   - Scenario packs may bundle: an identity bundle, a lineup template,
     a fictional-subscriber set, unit DB entries, scenario events,
     **and optionally** a Downlink-shaped content pack (sample bumpers,
     promos, listings) consumed over the ADR-006 seam wires.
   - The Oob-side of a scenario pack never writes to Downlink. The
     Downlink-side bundle is a separate file the labber imports in
     Downlink's console.
   - Callsign slot stays empty-and-optional across both sides.

## Consequences

- `oob-dac` grows the operator-identity, scenario-pack, scenario-event
  and history-event tables (validators cover each). The **subscriber**,
  **subscriber_box_binding**, **ticket** and **fictional_subscriber**
  tables are deferred pending Billing-spec resolution of D2's persistence
  owner (Marshal, 2026-12-10, PR #168); if they land in `oob-dac`, they
  follow the reference sketch above.
- Console grows three surfaces: Trafficking overlay (C6, from ADR-006),
  Emulator overlay (third slot, ADR-009 D5), and Operator Wall (journey +
  `/wall` pop-out). ADR-005 applet directory updated in this batch.
- F6-10 destructive policy covers: box reassignment, scenario event
  "fire at will", ticket force-close, scenario-pack delete.
- The community-pack envelope grows siblings: scenario packs and theme
  packs ride the same manifest (`pack_kind` discriminator, Marshal's
  ruling 6). ADR-013 reaffirms this on the theme side.
- The hobbyist framing is now explicit in docs: the project README's
  lead paragraph names it a homebrew hobbyist reproduction (§5 scope
  statement update in this batch).
- Period-authentic degradation modes (§8, §11) become a feature rather
  than a quirk.
- Workstream W10 (operator-layer) and W-ops (operations/scenario)
  appear in the Reproduction Plan §4 table in this batch; WIP cap one
  W10 in flight at a time (ruling 7).

## Options considered

### Option A — Four surfaces + first-class subscribers + both-framings wall (SELECTED)

**Pros:** matches Marshal's ruling; period-authentic reuse is the
gameplay loop; subscribers scale past physical boxes without
contorting the unit DB.

**Cons:** `oob-dac` schema grows; Console surface grows.

### Option B — Operator wall only; defer subscribers to later

Rejected: subscribers are first-class in the ruling; deferral would
force a schema migration later, which F6-5 whole-install export makes
costly.

### Option C — Hard cap at 10 boxes via save-path validator

Rejected by Marshal (ruling 13); homelab-friendly stance overrides the
cleaner validator option.

## To revisit

- Scenario-pack fiction custody (in-repo under `packs/scenarios/` as
  GPL-3-only content is the proposed default; confirm as PO shapes the
  first packs).
- PPV-event simulator shape (deferred; `history_event` carries the
  PPV ledger row from day one).

## Action items

1. [x] Marshal accepted this ADR on 2026-12-11.
2. [ ] oob-architect: ADR-003 addendum names the new Layer-1 rows
   (same batch).
3. [ ] oob-po: shape the W10 issue series under the WIP cap: identity
   bundle → subscriber tables → fictional-subscriber generator →
   trouble-ticket simulator → scenario-pack format (shared with theme
   pack per ruling 6) → first scenario packs.
4. [ ] oob-po (separate workstream W-ops): shape the scenario-event
   authoring and the gameplay-loop drivers (NVRAM-death,
   VCM-update-failure, hunt-carrier-degradation injectors).
5. [ ] oob-scrum: update the board README to name the W9/W10/W11/W-ops
   workstreams and the three WIP caps (ruling 7).

## Amendment — 2026-12-12 (Marshal, orchestrator session 2026-12-12)

This amendment closes the **D2 "Open — pending Billing spec"** state
recorded 2026-12-10 and places the full billing/CRM entity set inside
`oob-dac`, consistent with F6-5 ("the database is the installation";
ADR-003 §2). The ADR-005 2026-12-12 addendum (same batch) promotes
Customer Manager to a primary journey; this amendment names its
entities, write paths and billing cycle.

### D2 persistence owner — resolved

- **Persistence owner:** `oob-dac` sqlite — the **same database file**
  every other `oob-dac` table lives in (F6-5; ADR-003 §2). A sibling
  crate is not chosen; a separate billing service is not chosen.
  Customer Manager reads and writes through the `oob-dac` admin API.
- **Durability class:** `critical` for every entity below (ADR-003 §2
  durability classes).
- **Journal:** every write is journalled per ADR-003 §2 (full
  before/after + actor + timestamp); the journal is the audit trail.

The reference sketch in D2 (`subscriber`, `subscriber_box_binding`,
`ticket`, `fictional_subscriber`) is **retired as a non-binding
reference** and replaced by the entity set below. The underlying needs
D2 captured — temporal box ↔ subscriber mapping, F6-10 on reassign,
scale past the box count — are preserved by the entity set and its
sole-writer rules.

### Entity set and sole writers (F6-4 table)

| Entity | Sole writer | Notes |
| --- | --- | --- |
| `subscriber` | `oob-dac` | The entity ADR-011 D2 originally proposed; Marshal's prior subscriber-table shaping on issue #150 maps here directly. Carries a `simulated` boolean for the fictional-subscriber generator (below). |
| `subscriber_box_binding` | `oob-dac` | Temporal subscriber ↔ box assignment, retaining start/end history across reassignments. Reassignment follows F6-10. |
| `package` | `oob-dac` | Pricing + per-user channel breakdown (Customer Manager fold, ADR-005 2026-12-12 addendum). |
| `subscription` | `oob-dac` | Temporal subscriber ↔ package binding. |
| `ticket` | `oob-dac` | Trouble-ticket queue, including fictional-subscriber tickets from scenario packs; `dispatch` records the associated field work. |
| `invoice` | `oob-dac` | Monthly, printed-style artefact (see billing cycle below). |
| `invoice_line` | `oob-dac` | Kinds: `service`, `ppv`, `adjustment`, `upstream-fee`. The `ppv` kind carries a Downlink PPV event ID via the ADR-005 D2 2026-12-12 embed; the `upstream-fee` kind feeds the ADR-006 fifth seam wire (same batch). |
| `payment` | `oob-dac` | **Append-only.** Corrections are new `adjustment` `invoice_line` rows, never edits. |
| `dispatch` | `oob-dac` | Trouble-ticket dispatch records (Fleet Operations fold, ADR-005 2026-12-12 addendum). |
| `upstream-report` | `oob-dac` | Monthly rollup; written **outbound-only** through the ADR-006 fifth seam wire (see the ADR-006 2026-12-12 amendment). Receipt metadata from Downlink is append-only; there is no write-back path. |

`oob-dac` is the **sole writer** for every entity above. Every Console
edit routes through the F6-10 policy layer (issue #23): owner role,
short-lived confirmation token for destructive operations, dry-run
default, audit log. Direct writes from any other crate or process are
a drift finding.

### Billing cycle

- **Monthly**, period-authentic. Invoices render one per account per
  cycle.
- **Invoice artefact:** rendered **printed-style** for viewing. The
  template honours the brand-skin slot (ADR-003) and the
  fictitious-statement labelling rule from the Billing specification
  §3.5 (the visible "FICTITIOUS STATEMENT" band is default-on and can
  be styled but not silently removed).

### Fictional-subscriber generator (issue #151)

- Writes **directly to `subscriber`**, tagged `simulated = true`
  (new boolean column on `subscriber`).
- **Cannot overwrite a real subscriber row.** `oob-dac` refuses an
  `UPDATE` that would flip a `simulated = false` row to `true` or that
  would target a `simulated = false` row through the generator's write
  path. Enforcement is server-side, consistent with ADR-003's
  server-side guardrail rule.

### Workstream

- **Workstream:** C0 (Marshal's 2026-12-12 ruling, "Workstream C0,
  no W-billing"). The `W-billing` entry in `docs/facts.yaml`
  (`workstreams_new`) is retired in the same commit.

### Status of the Billing specification

The existing `docs/Billing & Subscriber Management Specification`
remains the reference design for API shape and ledger semantics
(§3–§5 of that document). This amendment **accepts its persistence
placement in `oob-dac`** and names the entity set and sole writers
for F6-4 compliance. Where that specification uses the superseded
"ArchaiTel" or "Oob Console's business-system role" wording, prose
alignment follows the superseded-brand rule and the ADR-005
2026-12-12 addendum (Customer Manager primary applet) — a follow-up
sweep lands with the first `oob-dac` entity-skeleton PR under W10, not
in this ADR.
