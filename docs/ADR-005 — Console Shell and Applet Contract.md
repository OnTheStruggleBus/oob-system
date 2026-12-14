# ADR-005 — Console Shell and Applet Contract (OobOS)

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-05
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** two directions given in the oob-architect session of
  2026-12-05, recorded below, and the drift review of a draft "Oob Console
  & On-Air Graphics" unified specification (that draft and the review note
  are held outside the repository; the review's finding IDs DA-2, DA-4,
  DA-5, DA-7 and DA-12 are cited for traceability only).
- **Builds on:** ADR-002 decision 7 (the Console and lab tooling are API
  clients only); ADR-003 §2 and §5 (server-validated saves with revisions
  and a journal; server-side guardrails for every client); ADR-004 (the
  dependency tiers, once accepted); the
  [Management Console Specification](Management%20Console%20Specification%20—%20Oob%20Console.md)
  (rules 1–3, §2 architecture, §5 phasing); `architecture/oob-dac-policy.md`
  (roles) and `architecture/oob-dac-config.md` (revisions, batches).
- **Does not decide:** where the on-air graphics renderer runs (DA-3 needs
  its own design note or ADR), the contents or names of any applet, the
  schedule of any phase, whether the unified draft supersedes the Console
  spec (DA-9), or the shell's visual language.

## Owner direction on record

The session operator, working under the git identity Marshal, said on
2026-12-05:

- "OobOS is the shell inside Oob Console, draft ADR-005."
- "O48 was Marshal's ruling, but evaluate alternative frameworks to meet the
  new in-browser OobOS system I am considering (new name)." (an earlier
  turn of the same session)

The second quote does not itself say what O48 ruled. O48 is defined only in
the draft unified specification, which records it as Vue 3; the repository
holds no O48 entry. Vue 3 is therefore recorded here as "O48, as relayed",
and the request to evaluate alternatives is answered in the Options table
below. The identity of the speaker is not verified by this ADR; Marshal
confirms the attribution, and whether the evaluation leaves O48 standing
(open question 6), by accepting or changing it.

Only two decisions below rest on owner direction: **the name and placement
(OobOS inside Oob Console)** and **Vue 3 as the framework (O48, as
relayed)**. Everything else is an architect proposal that Marshal accepts,
changes or rejects with the ADR.

## Context

The Console spec says the Console is a thin client of oob-dac's admin API,
with no state of its own, and names its stack as "Vite + React +
TypeScript". The draft unified specification instead describes a windowed
desktop with applets, a client-side stage-then-publish model, a terminal
applet, and Vue 3. Both cannot be normative.

This ADR fixes the boundaries the owner's choices must respect so the shell
cannot become a second control plane.

Forces:

- **One control plane.** Every operation enters oob-dac's command layer
  and policy layer (ADR-002 decision 7, F6-10). A desktop shell makes it
  easy to add a private path (a terminal, an applet-owned endpoint, a
  client-side "publish").
- **ADR-003 layering.** Operating the headend is runtime configuration.
  Anything beyond it is code, reached by an upstream PR or a fork. A shell
  that loads third-party applets at runtime would make a fourth layer.
- **API-first is enforced by the build.** The Console consumes types
  generated from `openapi.json`; hand-written API types are not allowed
  (AGENTS.md §3, §10; #50).
- **C0 is a stub on purpose.** The Console spec §5 warns against building
  a beautiful fleet manager before the first box connects.
- **Long-term buildability.** This is an archival project. Few
  dependencies, permissive licences, and standards-based pieces last
  longest.

## Decision

1. **OobOS is the windowed shell of Oob Console, not a product.** *(Owner
   direction for name and placement; the limits are proposals.)* The
   operator UI stays **Oob Console** (`facts.yaml` `naming.operator_ui`).
   "OobOS" names the shell only: window manager, taskbar, workspaces and
   the applet host. It is not a platform: it loads no third-party code, has
   no shell access and no backend of its own. Community-pack content
   (brand skins, guide themes, templates) shown in the shell is inert
   data: the Console renders it and never executes it, never feeds it to
   `v-html` or an in-DOM template, and ships the Vue runtime-only build.
   Skins and themes are consumed as values (colours, sizes, an image through
   `<img>` or a CSS custom property), never as markup or stylesheet text,
   and nothing loads a remote resource.
   Two follow-ups sit outside this ADR: sanitising on import belongs to
   the pack importer ADR-003 §4 defines, and a content-security policy
   forbidding inline script and `eval` belongs to whatever serves the SPA
   (#50's design note). "OobOS" is added to the naming set (AGENTS.md §4) when this ADR
   is accepted, and is never used for the daemon, a crate or a release.

2. **Framework: Vue 3 + TypeScript + Vite.** *(Vue 3 is O48 as
   relayed, see "Owner direction on record"; Pinia for client state is a
   proposal.)* The rest of the Console toolchain
   stays as AGENTS.md §10 pins it: Node LTS, pnpm, Vite, TypeScript, vitest,
   and types generated from `openapi.json` with `openapi-typescript`. The
   Console spec's React text (§2 diagram and stack rationale) is replaced.
   The new rationale: the window manager and applets are a bespoke kit, so
   ecosystem component depth carries little weight; all real logic stays in
   Rust; and the SPA stays deliberately thin so it can be rewritten without
   touching the system of record.

3. **The window manager is in-house and small.** *(Proposal.)* It uses
   Pinia for window and workspace state, `<Teleport>` for window layers and
   pointer events for move and resize, and adds no dependency. A window or
   docking library (WinBox, dockview, golden-layout) is adopted only
   through a registered dependency entry (decision 10), after a spike shows
   the in-house manager is the costlier choice.

4. **Applets are compiled in, declared by a typed manifest.** *(Proposal.)*
   Each applet is a module in the Console build with a manifest: `id`,
   `title`, `icon`, `phase`, `requiredRole` and its root component, loaded
   lazily.
   - `phase` is a C-phase from the Console spec §5 table. A surface with no
     phase there (for example a future-state mockup) is not built as an
     applet until Marshal adds it to that table.
   - `requiredRole` uses the roles the oob-dac policy layer defines (guest,
     operator, owner; `architecture/oob-dac-policy.md`) as the REST adapter
     (#27) exposes them. Authentication is the token scheme the Console spec
     §2 and #27 define; this ADR does not change it. Every configuration
     change is owner-only in the policy layer, so an applet that saves
     configuration declares `owner`.
   - Whether a phase is enabled is a build-time setting changed by the PR
     that schedules it, never a runtime switch. Applets for unscheduled
     phases are absent from the build.
   - There is no runtime applet loading, no plugin directory and no remote
     code. A new applet is a code change reviewed through the gate process;
     an operator cannot add one (ADR-003 Layer 3).
   - The shell hides or disables an applet below `requiredRole`; the server
     enforces the same role regardless.

5. **Applets are API clients only.** No applet has its own backend,
   namespace, event bus or transport. Every read and write is a call on the
   oob-dac admin API (#27) using types generated from `openapi.json`. Live
   channels (the WebSocket telemetry the Console spec §2 draws) are part of
   that API surface when the #27/#29 design notes admit them; an applet adds
   none of its own. An applet that needs a capability the API lacks changes
   the API first, in its own design note and PR. The OpenAPI document is the
   parity mechanism: if it is not in `openapi.json`, the Console cannot do
   it. No endpoint is bound to a particular applet; scripts and the nightly
   canary use the same verbs.

6. **Staged edits are UI state; publishing is a store save.** *(Proposal.)*
   An applet may keep unsaved edits in Pinia (draft, undo, dirty marker).
   That state is lost on reload and is never shown as the installation's
   state.
   - **Publish** is a save or a batch save through the command layer,
     sent with the revision the editor loaded (`If-Match` in #27). A stale
     base is `conflict` (HTTP 409) and the shell shows it; the editor
     reloads and shows the difference for the operator to re-apply by hand;
     it never overwrites or re-applies silently. A batch publishes several
     singleton kinds (for example lineup and PID plan) as one candidate,
     all or nothing; a unit is never part of a batch
     (`architecture/oob-dac-config.md`). Unit edits are separate saves. If
     #27 does not yet expose `If-Match` or batch saves, the API changes
     first (decision 5).
   - A publish is validated on save, written as a new revision with
     rollback, journalled, and subject to the F6-10 policy layer. A
     destructive operation takes its dry-run and confirmation-token calls
     first; a publish is therefore not always one call, but it is always the
     same calls a script would make.
   - There is no server-side draft, no second audit log and no applet-local
     versioning. A server-side draft, if wanted, is a store design change
     with its own issue, not an applet feature.
   - Window layout and workspace preferences are client-side (browser
     storage). Console spec rule 1 ("no state of its own") means no state
     of the *system*; UI preferences and drafts are not that. If preferences
     ever become server-side settings, that is a config kind with its own
     issue.

7. **No shell, no exec.** *(Marshal's call; the architect's recommendation.)*
   The Console has no terminal applet that runs commands on the daemon host
   and no exec whitelist in runtime config. A terminal-styled applet is
   allowed only as a command-line front end in which each line maps to one
   API call and is subject to the same roles and confirmation tokens.
   Reconsidering this needs a new ADR.

8. **Phasing follows the Console spec; the shell does not move it.**
   - C0's scope stays as Console spec §5 and #50 define it: a thin live
     workbench against #27 (Protocol, Fleet read and unit ops, Logs). C0 is
     not required to use the window manager. C0's framework changes with
     decision 2, so #50's scaffold text changes when this ADR is accepted.
   - The OobOS shell is built only when Marshal schedules it. Like the
     Console phases generally, it has no schedule weight before G0.5 closes
     (AGENTS.md §1 rule 3); the Slices C and D exception does not cover the
     Console.
   - Every applet's manifest names its C-phase from the Console spec §5
     table. New phases or sections are Marshal's change to the Console spec.
   - Applets are never shown with mock data. The Console spec states this
     for C0 (§5 C0 scope; #50); this ADR extends it to every applet.

9. **Look and accessibility.** *(Proposal.)* This ADR does not set the
   shell's visual language; a Console interface design document would (none
   is in `main` today; a draft is open as PR #105). Whatever it chooses, the
   shell keeps the two properties Console spec §1 requires today: a theme
   readable in daylight at the bench, and a wallboard mode that strips
   window chrome. The Console mdBook page that #50 creates states contrast
   and keyboard-operation criteria; none exists yet, and until it does the
   shell is not claimed to meet any. An intentionally non-conforming
   palette is never the only theme. Changing either property is a change to
   Console spec §1 made by Marshal, not a side effect of a skin. Period
   authenticity (AGENTS.md §8) governs box behaviour, not Console chrome.

10. **Dependencies are registered and screened.** *(Proposal.)* The Console
    mdBook page keeps a dependency register: name, version policy, licence,
    tier and reason. A dependency not in the register is not added. The
    register includes the pinned toolchain (decision 2) and the shell's
    runtime packages (Vue, Pinia). ADR-004 (accepted Marshal 2026-12-11)
    defines dependency tiers for the Rust binary and external processes; the
    register applies them to npm and browser bundles. Where the SPA is served from (axum, or nginx as
    the Console spec §2 allows) is decided in #50's design note; a separate
    web-server container needs its own decision. An npm licence check is
    proposed in the same PR that adds it to the required checks (AGENTS.md
    §6 rule 6), not before.

### Dispositioned open questions (Marshal, 2026-12-11)

1. **D7 browser terminal** — kept as written: shell-exec ruled out; a
   command-line front end in which each line maps to one API call is
   allowed under the same roles and confirmation tokens. Reconsidering
   remains an ADR-gated change.
2. **Applet and component naming** — the TV-production-metaphor set is
   approved:
   - Primary journey 1 (factory-init & enrol): **Fleet**
   - Primary journey 2 (lineup & VCM): **Programming Director**
   - Primary journey 3 (guide/listings): **VueGuide+ Studio**
   - Primary journey 4 (code-download campaign): **Master Control**
   - Primary journey 5 (firmware, ADR-010): **Firmware Prefs**
   - Overlay 1 (C6, ADR-006): **Trafficking**
   - Overlay 2 (ADR-013): **Art Director**
   - Overlay 3 (ADR-009 D5): **Emulator**
   - Poppable wall (ADR-011): **Operator Wall** at `/wall`
3. **Draft unified "Oob Console & On-Air Graphics" spec** — rejected.
   Oob-side content folds into Console spec; cross-project surface already
   documented in `docs/architecture/downlink-seam.md`.
4. **Console spec §1 daylight theme + wallboard mode** — kept; both remain
   Console spec §1 guarantees.
5. **Server-side drafts in the store** — rejected; D6 publish-only model
   stands. UI-side autosave of Pinia drafts to browser storage may address
   long-edit loss.
6. **Vue 3 framework (O48)** — stands; D2 confirmed.

## Options considered

This is a recommendation-level evaluation: the verdicts are the architect's judgement from the documented properties of each option, and none was prototyped. The criteria: fit with ADR-002 and ADR-003 (it excludes only options that bring their own backend or runtime code); dependency weight and licence; the window-manager work each option leaves to us; contributor pool; and how long the option is likely to stay buildable.

| Option | Verdict |
| --- | --- |
| **Vue 3 + in-house window manager** (this ADR) | Chosen. Vue is O48 as relayed. No new dependency. A few hundred lines to own |
| Vue + a window/dock library (WinBox, dockview, golden-layout) | Spike only if the in-house manager proves costly. Each library needs a registered entry and a look-and-feel fit |
| Svelte 5 or Solid | Smaller runtime, but too little gain to justify moving away from Vue and shrinking the contributor pool |
| React + dock libraries | Largest contributor pool and most ready-made parts. Right only if the Vue direction is reversed. Console spec §2 would then stay |
| Lit / Web Components applets under a thin shell | Standards-based, with real isolation, but weaker state tooling and a second component model. Worth a spike only if applets must be independently forkable |
| Existing web-desktop projects (Puter, OS.js, daedalOS) | They bring their own backend and file model, which conflicts with the single daemon (ADR-002). Puter is, as recalled, under a network-copyleft licence that ADR-004 would exclude from the product. Read for ideas only |
| Electron or Tauri | The Console is a LAN browser client, including wallboard mode. Rejected |

Licence names in this table come from memory. Verify each against the
project's own licence file before any of them enters the dependency
register.

## Consequences

**Good**

- One control plane: the shell cannot hold state or privileges the API
  lacks, so a script, the canary and the UI see the same system.
- Revisions, rollback, journal, conflict detection and policy apply to every
  publish with no second mechanism.
- A closed applet set keeps ADR-003's three layers intact and makes each
  applet a reviewable PR.
- No new dependency for windowing.

**Cost**

- Window management (focus, z-order, keyboard access, touch) is code we
  maintain, and it has to meet decision 9.
- Contributors need Vue, a smaller pool than React.
- The draft unified specification's applet-owned API namespaces, EventLog,
  `pack_version` and `/api/term` do not survive. They must be re-expressed
  against #27 and the config store (DA-4, DA-5, DA-7).

**Risks**

- "OS" reads as a platform. Mitigated by decisions 1, 4 and 7 and by never
  using the name outside the shell.
- Shell polish pulls effort ahead of C0 and G1. Mitigated by decision 8.
- Another proposal overlaps this one: draft PR #105 (to `dev`) states
  React/Vite as normative, rewrites Console spec §1, lists a different
  applet name set, and defines server-persisted drafts. Whichever PR lands
  second reconciles with the first; see the PR description.

## Changes that must land with acceptance (same-commit rule, AGENTS.md §3)

The proposing PR carried this ADR, its Overview §8 map row and the
regenerated `SUMMARY.md`. The Console spec edits below land in the
acceptance PR (Marshal, 2026-12-11); the Marshal-owned and issue-side items
remain follow-ups.

- Console spec §1 (name the shell; read rule 1 as "no state of the
  system"), §2 (diagram, deployment and stack rationale: Vue, not React),
  §5 (applets map to existing phases).
- `docs/facts.yaml`: `decisions.ADR-005`, and the shell name under
  `naming`.
- AGENTS.md §4 (OobOS added to the naming set) and §10 (Console framework
  line). Marshal-owned: not edited without his go-ahead.
- #50: the scaffold becomes Vue 3 + TypeScript (PO edit on the issue, after
  Marshal's authorization is recorded).
- The Console mdBook page that #50 adds: dependency register, contrast and
  keyboard criteria.
- **MCP/applet shared origin (ADR-012 addendum, accepted 2026-12-11).**
  The MCP server and Console applet surface share origin (localhost-only
  by default per ADR-012 D1); the Console applet directory grows MCP tool
  views as applets evolve.
- **Overlay 2 name (ADR-013 addendum, accepted 2026-12-11).** The theme
  pack generator overlay is named **Art Director** per the TV-production
  set recorded in the dispositioned questions above.
- Follow-ups outside this ADR: pack sanitising in the importer (ADR-003 §4
  scope) and the content-security policy in #50's serving design note.

The role files name no framework. The Console specification and the
Console Interface Design Specification are aligned to accepted Vue 3 +
TypeScript + Vite; historical React alternatives remain in this ADR.

## Open questions for Marshal

*All six dispositioned 2026-12-11; see the dispositioned open questions under Decision. Text below is retained as the historical record.*

1. Decision 7: is a browser terminal ruled out, or allowed as the
   API-call front end described?
2. Which applet and component names are approved? The draft unified
   specification uses "Art Director" and "Box Director"; draft PR #105 uses
   "Fleet Manager", "Programming Director", "Master Control" and others;
   the Console spec calls the section Fleet. None of these is in
   AGENTS.md §4 and this ADR approves none of them.
3. Does the draft unified specification supersede the Console spec, or
   become an annex under it (DA-9)?
4. Console spec §1 requires a daylight theme and a wallboard mode, and
   decision 9 preserves them. Do they stay?
5. Do server-side drafts belong in the store? That would reverse
   decision 6 and needs a store design of its own.
6. Does the request to evaluate alternative frameworks leave O48 (Vue 3)
   standing?

## Addendum — 2026-12-09 (Marshal, orchestrator session 2026-12-09)

**Budget amendment (Marshal, 2026-12-09, PR #168 review):** the approved Console budget is **5 primary journeys + 3 overlays + 1 poppable wall**. The emulator applet is the third overlay; ADR-006, ADR-009, ADR-011 and `facts.yaml` use the same count.


Batched with ADR-006 through ADR-013 and the amendments to ADR-002 and
ADR-003. ADR-005 was **proposed** when this addendum was written and is now
accepted (Marshal, 2026-12-11); this addendum records the
Console-applet-directory deltas that the batch introduced.

- **Applet directory (Oob Console).** The Console budget from ADR-006
  D2 and ADR-011 D3 resolve to **5 primary journeys + 3 overlays + 1
  poppable wall** (Marshal's ruling 3, 2026-12-09):
  - **Primary journeys (5).** Fleet (factory-init & enrol);
    Programming Director (lineup & VCM); VueGuide+ Studio (narrowed
    board item #114; stays Oob per ADR-006); Master Control
    (code-download campaign); Firmware Prefs (ADR-010).
  - **Overlays (3).** Trafficking (new Console slot **C6**,
    ADR-006; read schedule + write Oob-local reconciliation state
    only; never writes Downlink schedule); Art Director (theme-pack
    generator, ADR-013 D3; parameters frozen at `{era, region,
    palette, typography}` in v0, Marshal's ruling 20); Emulator
    (ADR-009 D5).
  - **Poppable wall (1).** Operator Wall at URL **`/wall`** (ADR-011
    D3; Marshal's ruling 11; one UI code path, two framings — embedded
    journey and standalone window).
  - **Emulator applet (third overlay).** The `oob-emu` applet (ADR-009 D5)
    renders the on-screen remote + virtual-box video + OSD inside the
    Console browser surface over a local socket; it is poppable using
    the same pattern as the Operator Wall. Marshal's budget amendment
    above explicitly includes it as the third overlay slot for virtual-box views.
- **Downlink station responsibilities (informational).** Station
  programming, Master Control, graphics authoring and brand-asset
  supply remain Downlink-owned. Downlink's current role briefs use
  Art Director, Programming Director and Master Control as provisional
  journey names. A Downlink Console exists (ADR-006 D2 places the Art
  Director, Programming Director and Master Control applets there;
  ADR-013 D4 specifies the Art Director designer). **This Oob ADR does
  not itself create or rename the Downlink Console.** Marshal's
  2026-12-12 answer, verbatim: *"Allow a downlink console but make it
  read only, still need to go to donwlink to do most things. Users
  should be able to view and 'purchase' ppv for their customers etc as
  well as grab the graphics packages for guide graphics like station
  logo."* Oob accordingly embeds a **read-only** view of the Downlink
  Console that surfaces, at minimum, PPV purchase-on-behalf (a
  customer-support affordance that writes the Oob-side purchase; Oob
  does not write Downlink state, F6-4 / ADR-006 D4) and a
  graphics-package grab for guide graphics (station logos, Prevue
  assets flowing through the ADR-006 D1/D2/D7 library and listings
  wires and the ADR-013 theme-pack format). Full Downlink work stays
  in Downlink. **VueGuide+ Studio remains Oob-owned** per ADR-006 D2.
- **Pop-out pattern.** ADR-005's applet shell supports a pop-out
  framing (one UI code path, two framings) for the Operator Wall and
  the Emulator applet. Not a separate implementation.
- **MCP surface coordination (ADR-012).** The MCP server surface
  (ADR-012) and the ADR-005 applet shell share origin: every MCP tool
  has a corresponding Console affordance, and destructive tools go
  through the same F6-10 policy layer. Adding a tool means adding its
  applet affordance in the same ADR update. The MCP manifest schema is
  drafted by oob-po on the Oob side; Downlink picks it up (Marshal's
  ruling 15).
- **Scheduler Applet open question (ADR-005 open question 2)** —
  resolved: **withdrawn** from Oob per ADR-006 D3. Downlink owns
  station scheduling and Master Control, but its Console names and
  implementation timing remain Downlink decisions. Oob's narrow
  lineup/VCM and code-download journeys use the accepted Oob applet
  names above; identical words do not transfer station authority.

## Addendum — 2026-12-12 (Marshal, orchestrator session 2026-12-12)

The 5 + 3 + 1 Console budget from the 2026-12-09 addendum is unchanged.
This addendum reshapes the **primary** set to Oob's cable-operator MVP
scope (Marshal's orchestrator-session directive, 2026-12-12: "Oob
Console houses cable-headend / cable-operator concerns only"). Station
programming leaves the Oob primary set (ADR-006). The names recorded
here supersede the 2026-12-09 addendum's primary names. The overlays
and poppable wall are unchanged.

### MVP applet-budget reshape

- **Primary (5), new set.** Fleet Operations, VueGuide+ Studio, Master
  Control, **Customer Manager (backoffice)**, Firmware Prefs.
  **Programming Director is dropped from the primary set**: station
  programming is Downlink-owned per ADR-006, so a dedicated primary
  journey slot for it on the Oob side no longer earns its keep. Its
  surfaces fold into VueGuide+ Studio (guide mapping) and Master
  Control (QAM/SEM management); see the fold assignments below.
- **Fold assignments.** Each primary absorbs the related MVP surfaces
  Marshal listed in the 2026-12-12 directive:
  - **Fleet Operations** — box inspector, enrollment, trouble-ticket
    queue, trouble-call schedule, box transfer.
  - **VueGuide+ Studio** — guide authoring, listings, guide mapping,
    fed-in-stations manager, station-graphics apply.
  - **Master Control** — QAM/SEM management, code-download campaigns,
    local-ad scheduling, plant health.
  - **Customer Manager** — subscribers, packages/pricing/channel
    breakdown, PPV purchase-on-behalf, invoices, upstream-report queue,
    viewer stats.
  - **Firmware Prefs** — unchanged (ADR-010 projection; the
    VueGuide+ → `firmware_prefs` hand-off lands as an ADR-010
    addendum in this same batch).
- **Overlays (3), unchanged.** Trafficking (C6, ADR-006), Art Director
  (ADR-013), Emulator (ADR-009 D5).
- **Poppable wall (1), unchanged.** Operator Wall at `/wall`
  (ADR-011).

The 2026-12-11 disposition 2 ("applet and component naming") recorded
Programming Director as primary journey 2 and Fleet as primary
journey 1; those names are retained for history but superseded by the
set above. Stable applet IDs (ADR-005 D4's typed manifest, IDS §5) do
not change for the surviving primaries — `fleet`, `master-control`,
`vueguide-studio`, `firmware-prefs`. **`customer`** moves from
future-state S5 to a primary-journey host. The `programming-director`
ID is retired from the primary set; its concerns now live under
`master-control` (QAM/SEM management, VCM) and `vueguide-studio`
(guide mapping, fed-in stations). A future surface named "Programming
Director" is not reinstated by this addendum.

Customer Manager's promotion from future-state (ADR-011 D2 was reopened
2026-12-10 over the persistence-owner question) is unblocked by the
ADR-011 amendment landing in this same batch: `oob-dac` sqlite,
same file, durability `critical`. That amendment names the Customer
Manager entity set and sole writers; this ADR records only the
applet-directory seat.

### Downlink read-only embed (in-context widget)

Marshal's 2026-12-12 directive allows a **read-only Downlink Console
view** inside Oob (orchestrator-session answer 7, 2026-12-12). This
addendum places that view as an **in-context widget inside Customer
Manager and VueGuide+ Studio** — **not** a top-level applet, overlay
or poppable wall. The 5 + 3 + 1 budget is unchanged (the widget
consumes no slot). The widget surfaces Downlink's existing read-only
seam surfaces inside the hosting applet's chrome.

**Credentials (per-binding).** Each Downlink binding in `oob-dac`
carries a **read-only Downlink API token** stored in configuration
under the secrets tier (ADR-003 §5). The operator enters the token
**once in Settings per binding**. Its scope is read-only on the
Downlink side; it never carries merge or admin rights, and it is
never surfaced in a Console export (ADR-003 §4 export redaction).

**Read-only surfaces (what the embed shows).** Station list, library
records, schedule, graphics packages, Prevue assets.

**What the embed cannot trigger.** Station add/remove/edit, schedule
edits, library mutations, theme edits. Those are Downlink-side only,
consistent with ADR-006 D4 (one write path per repo).

**Write affordances (land in `oob-dac` only, F6-4 preserved).**

1. **PPV purchase-on-behalf.** Operator picks a PPV event in the
   Downlink embed **and** a subscriber in Customer Manager. Oob writes
   an `invoice_line` row with `kind=ppv` and the Downlink PPV event ID
   as its reference (the entity lives in `oob-dac` per the ADR-011
   2026-12-12 amendment; Marshal's `invoice_line` kind set is
   `service`, `ppv`, `adjustment`, `upstream-fee`). **Nothing writes
   back to Downlink.** The Downlink event ID is a foreign reference,
   not a write-back channel.
2. **Graphics-package grab.** Operator picks a graphics package in the
   embed. Oob pulls the package over the ADR-006 D1/D2/D7 wires
   (library/metadata and listings-feed transports, plus the Prevue
   data flow) into Oob's **theme-pack store** (ADR-013 `theme.json`
   format). **No upload back to Downlink.**

**Failure modes.** When Downlink is unreachable, the widget shows a
**"Downlink unreachable"** banner with a **retry** control, and falls
back to the **last-known station list cached for read-only display**
(mirroring the R12 local-file cache pattern from ADR-006 D3 and
`docs/architecture/downlink-seam.md` §2 TTL rule).

**Placement, not a slot (recorded per D1).** Per the D1 reshape above,
the widget is a feature of **Customer Manager** (PPV purchase-on-behalf,
upstream references) and **VueGuide+ Studio** (graphics-package grab,
read-only station alignment for guide mapping). It is not a separate
applet, overlay or poppable wall — the 5 + 3 + 1 budget is not touched,
and the ADR-005 D4 typed-manifest contract does not grow a new
`downlink-view` applet ID.
