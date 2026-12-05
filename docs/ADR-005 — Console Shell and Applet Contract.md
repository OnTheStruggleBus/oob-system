# ADR-005 — Console Shell and Applet Contract (OobOS)

- **Status:** Proposed — oob-architect, 2026-12-05 (for Marshal's
  acceptance; ADRs are owner-accepted, AGENTS.md §14 step 10)
- **Date:** 2026-12-05
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** the drift review of the unified "Oob Console & On-Air
  Graphics" specification (DA-2, DA-4, DA-5, DA-7, DA-9, DA-12, DA-13) and
  the owner's direction, given in the oob-architect session of 2026-12-05,
  that **OobOS is the shell inside Oob Console** and that the Console
  framework is **Vue 3** (open item O48, recorded here because the
  repository carries no O48 entry).
- **Builds on:** ADR-002 decision 7 (the Console and lab tooling are API
  clients only); ADR-003 §2 and §5 (server-validated saves with revisions
  and a journal; server-side guardrails for every client); ADR-004 (the
  dependency tiers, once accepted); the
  [Management Console Specification](Management%20Console%20Specification%20—%20Oob%20Console.md)
  (rules 1–3, §2 architecture, §5 phasing).
- **Does not decide:** where the on-air graphics renderer runs (DA-3 needs
  its own design note or ADR), the contents of any applet, or the schedule
  of any phase.

## Context

The Console spec says the Console is a thin client of oob-dac's admin API,
with no state of its own, and names its stack as "Vite + React +
TypeScript". The unified Console and graphics specification instead
describes a windowed desktop with applets (W-10…W-80), a client-side
stage-then-publish model, a terminal applet, and Vue 3 as the framework.
Both documents cannot be normative.

The owner has since ruled two things. The windowed shell is called
**OobOS** and lives *inside* Oob Console. The framework is **Vue 3**. This
ADR fixes the boundaries those choices must respect so the shell cannot
become a second control plane.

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
  a beautiful fleet manager before the first box connects. The shell must
  not pull C0 forward.
- **Long-term buildability.** This is an archival project. Few
  dependencies, permissive licences (ADR-004), and standards-based pieces
  last longest.

## Decision

1. **OobOS is the windowed shell of Oob Console, not a product.** The
   operator UI stays **Oob Console** (`facts.yaml` `naming.operator_ui`).
   "OobOS" names the shell only: window manager, taskbar, workspaces and
   the applet host. It is not a platform: it hosts no third-party code, has
   no shell access, and has no backend of its own. "OobOS" is added to the
   naming set (AGENTS.md §4) when this ADR is accepted. It is never used
   for the daemon, a crate or a release.

2. **Framework: Vue 3 + TypeScript + Vite, with Pinia for client state.**
   This records O48. The rest of the Console toolchain stays as AGENTS.md
   §10 pins it: Node LTS, pnpm, Vite, TypeScript, vitest, and types
   generated from `openapi.json` with `openapi-typescript`. The Console
   spec's React text (§2 diagram and stack rationale) is replaced. The
   rationale becomes: the window manager and applets are a bespoke kit,
   so ecosystem component depth carries little weight, and all real
   logic stays in Rust.

3. **The window manager is in-house and small.** It uses Pinia for window
   and workspace state, `<Teleport>` for window layers and pointer events
   for move and resize. It adds no dependency. A window or docking library
   (WinBox, dockview, golden-layout) may be adopted only through a
   registered dependency entry with its ADR-004 tier, after a spike shows
   the in-house manager is the costlier choice.

4. **Applets are compiled in, declared by a typed manifest.** Each applet
   is a module in the Console build with a manifest: `id`, `title`, `icon`,
   `phase` (C0–C5), `requiredRole` (owner, operator or guest), and its root
   component, loaded lazily. There is no runtime applet loading, no plugin
   directory and no remote code. A new applet is a code change reviewed
   through the gate process; an operator cannot add one (ADR-003 Layer 3).
   The shell shows an applet only if its phase is scheduled (decision 8) and
   hides or disables it for roles below `requiredRole`; the server enforces
   the same role regardless.

5. **Applets are API clients only.** No applet has its own backend,
   namespace, event bus or transport. Every read and write is a call on the
   oob-dac admin API (#27) using types generated from `openapi.json`. An
   applet that needs a capability the API lacks changes the API first, in
   its own design note and PR. The OpenAPI document is the parity
   mechanism: if it is not in `openapi.json`, the Console cannot do it. No
   endpoint is bound to a particular applet; scripts and the nightly canary
   use the same verbs.

6. **Staged edits are UI state; publishing is a store save.** An applet may
   keep unsaved edits in Pinia (draft, undo, dirty marker). That state is
   lost on reload and is never shown as the installation's state. A
   "publish" is exactly one authenticated API call through the command
   layer: validated on save, written as a new revision with rollback,
   journalled, and subject to the F6-10 policy layer where the operation
   is destructive. There is no server-side draft, no second audit log and
   no applet-local versioning. Window layout and workspace preferences are
   client-side (browser storage). If they ever become server-side
   settings, that is a config kind with its own issue.

7. **No shell, no exec.** The Console has no terminal applet that runs
   commands on the daemon host and no exec whitelist in runtime config. A
   terminal-styled applet is allowed only as a command-line front end in
   which each line maps to one API call and is subject to the same roles
   and confirmation tokens. Reconsidering this needs a new ADR.

8. **Phasing follows the Console spec; the shell does not move it.**
   - C0 stays as the Console spec §5 and #50 define it: a thin live
     workbench against #27 (Protocol, Fleet read and unit ops, Logs). C0
     is not required to use the window manager.
   - OobOS is introduced by the first phase that needs more than one pane
     at a time, and only when Marshal schedules it. Until G1 entry, it has
     no schedule weight, like the other Console phases past the Slices C
     and D exception (AGENTS.md §1).
   - Every applet's manifest names its C-phase from the Console spec §5
     table. An applet with no phase in that table is not built. New phases
     or sections are Marshal's change to the Console spec.
   - Applets for unscheduled phases ship disabled or not at all; they are
     never shown with mock data (Console spec rule 3).

9. **Look and accessibility.** This ADR does not set the shell's visual
   language; the Console's interface design document does. Whatever it
   chooses, the shell keeps the two properties Console spec §1 requires
   today: a theme readable in daylight at the bench, and a wallboard mode
   that strips window chrome. It also meets the contrast and keyboard
   criteria written in the Console page, and an intentionally
   non-conforming palette is never the only theme. Changing either
   property is a change to the Console spec §1 made by Marshal, not a side
   effect of a skin. Period authenticity (AGENTS.md §8) governs box
   behaviour, not Console chrome.

10. **Dependencies are registered and screened.** The Console page keeps a
    dependency register: name, version policy, licence, ADR-004 tier and
    reason. A dependency not in the register is not added. The register
    includes the pinned toolchain (decision 2) and the shell's runtime
    packages (Vue, Pinia). Static serving stays with axum
    (Console spec §2); a separate web-server container needs its own
    decision. An npm licence check is proposed in the same PR that adds it
    to the required checks (AGENTS.md §6 rule 6), not before.

## Options considered

| Option | Verdict |
| --- | --- |
| **Vue 3 + in-house window manager** (this ADR) | Chosen. Matches O48. No new dependency. A few hundred lines to own |
| Vue + a window/dock library (WinBox, dockview, golden-layout) | Spike only if the in-house manager proves costly. Each library needs a registered tier and look-and-feel fit |
| Svelte 5 or Solid | Smaller runtime, but too little gain to reopen O48 and shrink the contributor pool |
| React + dock libraries | Largest contributor pool and most ready-made parts. Right only if O48 is reversed. Console spec §2 would then stay |
| Lit / Web Components applets under a thin shell | Standards-based, with real isolation, but weaker state tooling and a second component model. Worth a spike only if applets must be independently forkable |
| Existing web-desktop projects (Puter, OS.js, daedalOS) | They bring their own backend and file model, which conflicts with the single daemon (ADR-002). Puter's licence is a network copyleft one (from memory), which ADR-004 would not allow in-process. Read for ideas only |
| Electron or Tauri | The Console is a LAN browser client, including wallboard mode. Rejected |

Licence names in this table come from memory. Verify each against the
project's own licence file before any of them enters the dependency
register.

## Consequences

**Good**

- One control plane: the shell cannot hold state or privileges the API
  lacks, so a script, the canary and the UI see the same system.
- Revisions, rollback, journal and policy apply to every publish with no
  second mechanism.
- Closed applet set keeps ADR-003's three layers intact and makes each
  applet a reviewable PR.
- No new dependency for windowing.

**Cost**

- Window management (focus, z-order, keyboard access, touch) is code we
  maintain, and it has to meet decision 9.
- Contributors need Vue, a smaller pool than React.
- The unified spec's applet-owned API namespaces, EventLog, `pack_version`
  and `/api/term` do not survive. They must be re-expressed against #27 and
  the config store (the drift review's DA-4, DA-5, DA-7).

**Risks**

- "OS" reads as a platform. Mitigated by decisions 1, 4 and 7 and by never
  using the name outside the shell.
- Shell polish pulls effort ahead of C0 and G1. Mitigated by decision 8.

## Changes that must land with acceptance (same-commit rule, AGENTS.md §3)

The proposing PR carries this ADR, its Overview §8 map row and the
regenerated `SUMMARY.md`. The normative text below changes in the commit
that records acceptance, because it would otherwise state a decision
Marshal has not yet made.

- Console spec §1 (name the shell), §2 (diagram, deployment and stack
  rationale: Vue, not React), §5 (state applets map to existing phases).
- `docs/facts.yaml`: `decisions.ADR-005`, and the shell name under
  `naming`.
- AGENTS.md §4 (OobOS added to the naming set) and §10 (Console
  framework line). Marshal-owned: not edited without his go-ahead.
- #50: the scaffold becomes Vue 3 + TypeScript (PO edit on the issue).
- Both role files that name the Console stack, if they name a framework
  (neither names React today).

## Open questions for Marshal

1. Does the Console interface design document (not part of this ADR)
   keep the daylight theme and wallboard mode that decision 9 preserves?
2. Are "Art Director" and "Box Director" approved component names? Console
   spec calls the latter **Fleet**. Not decided here.
3. Does the unified specification supersede the Console spec, or does it
   become an annex under it? Not decided here (DA-9).

Oob-Role: oob-architect
