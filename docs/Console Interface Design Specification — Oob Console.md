# Console Interface Design Specification — Oob Console

**Status:** Proposed design specification v0.4 (2026-12-04); owner-directed interface names, graphics workflow, and design-tool handoff recorded, implementation remains subject to gate planning.
**Purpose:** Make the OobOS desktop-shell experience reproducible across contributors and apps.
**Parent:** [Management Console Specification — Oob Console](Management%20Console%20Specification%20—%20Oob%20Console.md)

This document defines the user-facing shell and shared interaction contract. It complements the Management Console Specification; it does not change gate placement, introduce services, or authorize implementation past current entry criteria.

## 1. Product intent and boundaries

The Oob Console's desktop interface is named **OobOS**. It should feel like a small, period-inspired workstation in a browser: a persistent desktop, an app launcher, movable task windows, workspaces, status indicators, and a taskbar. The visual reference is the supplied `oob-console-ui-sample-desktop.png` and the draft *Console Wireframe Specification* (2026-11-30). The shell borrows the clear, compact workstation metaphor associated with browser-based NAS consoles while keeping Oob's own OOB-headend language. OobOS is the interface name; the product and SPA remain Oob Console.

The desktop is a presentation layer over Oob's operator system. It is not a virtual machine, general Unix desktop, remote shell, container manager, or promise to operate unrelated carrier business systems. All operator state belongs to `oob-dac` and changes through its API and policy layer. No shell command may bypass those boundaries.

The target is a capable home-lab headend operator: configure known box types, operate the fleet, manage programming and playout as those capabilities are admitted, inspect evidence and health, and administer the Oob installation. Marshal explicitly authorized Customer Manager mockups and Move/Add/Change subscriber screens in the design session. This authorizes their design inclusion; billing/subscriber implementation remains registered S5 stretch work, with runtime ownership and gate placement unresolved. Multi-tenancy remains excluded. “Run a cable company” is therefore an aspiration for the simulated headend workflow, not authorization to add business systems or alter the current gate sequence. Branding remains a per-deployment slot; no operator identity or sample brand ships as the default.

## 2. Normative design rules

1. **API-first:** the SPA calls only the oob-dac WireLink-verb admin API described by generated OpenAPI types. No UI-local business rules or direct database access. Save validation, authorization, safety policy, revisioning, and audit are server responsibilities.
2. **Truthful state:** values show their source, observation time, freshness, and—where relevant—revision. Missing telemetry is shown as unavailable, stale, or collector-offline; never fabricated. A sent operation is not an acknowledged operation.
3. **Evidence follows operations:** box-facing claims link to captured front-panel, diagnostic, or scrape evidence when available. The interface does not label an outcome “verified” without the underlying capture.
4. **Progressive availability:** launcher entries reflect implemented, gate-admitted capability. Deferred apps are hidden or visibly marked unavailable with the named prerequisite; they are never represented by mock live data.
5. **Browser shell, not shell access:** Terminal is a restricted, API-backed command palette/diagnostic view only. It exposes an explicit allowlist of read-only or policy-authorized verbs; it never offers a POSIX shell, arbitrary process execution, filesystem access, or a websocket to a daemon CLI. Until operator authentication is decided and implemented, Terminal is limited to non-sensitive status commands and remains unavailable for privileged actions.
6. **Period visual language, usable controls:** square corners, bevels, compact tables, monospace operational data, and phosphor accents are encouraged. Keyboard operation, visible focus, zoom, screen-reader names, reduced motion, and a high-contrast/light mode remain requirements; nostalgia does not excuse inaccessible controls.

## 3. Shell layout contract

### 3.1 Regions

| Region | Contract |
| --- | --- |
| Desktop canvas | Neutral, low-detail texture or deployment-configured wallpaper. Never put essential status in wallpaper. Brand mark appears only when deployment configuration supplies one. |
| App launcher rail | Ordered, labeled app tiles. Pointer activation opens or focuses one app instance; keyboard activation does the same. Icons are licensed/provenanced assets. No unlabeled icon-only navigation. |
| Window layer | Windows have app title, optional context, minimize, maximize/restore, close, and a visible focus state. Drag by titlebar; resize from edges/corners when viewport allows. Pointer down raises z-order. |
| System bar | Launcher/menu, workspace controls, open-app task buttons, backend health indicators, current headend time, and account/auth state when implemented. Indicators have text and accessible names in addition to color. |
| App frame | Common titlebar, menu/action area where needed, content, and status/footer area. Apps may use tabs and master/detail layouts but should not invent alternate shell chrome. |

The reference screenshot is 2048×1536 pixels and depicts an approximately 4:3 desktop with Programming Director, Fleet Manager, Master Control, and Terminal windows. Its arrangement is a visual example, not a mandatory default launch state. The reference baseline is 1024×768 CSS pixels; new wide editing boards use 1440×900 CSS pixels. One design unit equals one CSS pixel at 100% browser zoom; a raster export scale never changes this mapping. The supplied screenshot is a 2× raster reference, with usable behavior from 800 CSS px wide upward. At narrower sizes, the shell switches to one maximized app at a time with a back-to-app launcher; it does not shrink text or require horizontal scrolling for primary tasks.

### 3.2 Window behavior

- One instance per app by default. Opening its launcher tile focuses the existing instance; apps may declare a second instance only for meaningful side-by-side comparison.
- New windows cascade by 24 CSS px from the prior window, clamped inside the viewport. Initial dimensions are app-specific and documented with that app's wireframe.
- Minimize hides the window and leaves a task button. Maximize fills the usable desktop between rail and system bar. Close hides the app and retains no unsaved edits; if edits exist, the app must offer Save/Publish or Discard, with cancel as the safe default.
- Window position, size, z-order, open apps, and selected workspace are ephemeral client-side state. Reload may restore a workspace snapshot only if this remains local to the browser profile; it is never operator configuration, revisioned headend state, or exported backup data.
- Keyboard: launcher search/open, task switching, close, minimize, maximize/restore, workspace movement, and focus traversal have documented shortcuts. Shortcuts must not intercept browser/assistive-technology essentials and must be discoverable from the launcher/help menu.

### 3.3 Workspaces

Provide four named workspaces by default: **Operations**, **Programming**, **Bench**, and **Monitoring**. These are browser-local arrangements, not separate plants, tenants, or server-side roles. Each workspace may remember its open apps and window geometry locally. Switching workspace changes only presentation state; it must not trigger polling bursts, writes, or operational actions. A workspace reset restores its default layout.

## 4. Visual system and accessibility

The later owner direction supersedes the initial terminal-heavy reference: neutral gray workstation chrome, blue active titlebars, modest dimensional shading, visual device panels, bins, inspectors and draggable editing surfaces are the baseline. Black/phosphor surfaces are reserved for logs, meters and the restricted Terminal. Section 12 defines the era and typography contract. Proposed tokens (CSS custom properties) are:

| Token | Initial value | Use |
| --- | --- | --- |
| `--desktop` | `#8e8e8a` | Canvas |
| `--chrome` | `#d6d3ce` | Window and taskbar surfaces |
| `--bevel-hi` / `--bevel-lo` | `#ffffff` / `#555753` | Raised/inset edges |
| `--ink` | `#2e3436` | Default text |
| `--selection` | `#426b91` | Selected row/window state |
| `--terminal-bg` / `--terminal-fg` | `#000000` / `#4ee14e` | Terminal-like displays |
| `--ok` / `--warn` / `--fault` | `#4e9a06` / `#f57900` / `#cc0000` | Status plus icon/text |

These are design starting values, not a waiver of accessibility. Every normal mode text/control combination must meet WCAG 2.2 AA contrast (4.5:1 for normal text, 3:1 for large text and UI boundaries). Where period colors fail, use a legible foreground/background pairing while preserving the palette through accents and surface treatment. Ship a high-contrast mode and a daylight mode. Status must use text/icon/shape as well as color. Base text is at least 14 CSS px; dense tables may use 12 px only when zoom does not clip and a user setting can increase density. Respect browser zoom to 200%, reduced motion, and focus visibility.

Typography uses a system monospace stack for identifiers, logs, and dense operational data; readable system sans-serif may be used for explanatory text and forms. Do not rely on scanlines, boot animation, sound, or pixel art to communicate state. CRT/scanline effects are off by default and are decorative, with reduced-motion support.

## 4.1 Design-tool mockup contract

This specification is structured so a contributor can reproduce the interface in Figma, Penpot, or another component-based design tool without guessing dimensions, labels, or states. The design file is a visual prototype and handoff artifact; it does not replace this document, generated OpenAPI, or implementation acceptance.

### File and page organization

Use a single design file named **OobOS**. Keep Read Me, Foundations and Components reference pages, followed by **one review page per screen**, then Flows and Archive. The live design file currently uses numbered review pages; preserve their identities when revising. The screen catalog in §13 defines required screens, including states not yet drawn. A page's presence alone is not evidence of a completed interaction. Flows may contain linked copies, with the review-page/source-frame mapping recorded in the handoff manifest. Do not collect every app screen on one Apps page.

Use stable frame names in the form `<app-id> / <view> / <viewport> / <state>`, for example `shell / desktop / 1024x768 / operations`, `fleet / registry / 1024x768 / loaded`, `playout / encoder-rack / 1024x768 / collector-offline`, and `graphics / export / 1024x768 / transfer-failed`. Components use `component/<name>`; variants use explicit property values such as `state=stale`, `density=comfortable`, or `mode=high-contrast`. Keep component labels and app IDs aligned with this document even if the design tool has its own internal node IDs.

### Required frames and reusable components

At minimum, the first mockup file contains:

- **Shell frames:** 1024×768 CSS-pixel desktop reference; a narrow 800-pixel shell; single-app narrow mode; default workspace layouts for Operations, Programming, Bench, and Monitoring.
- **App frames:** Fleet Manager registry/detail; Programming Director schedule; Master Control encoder rack; Graphics Services asset bins, Title Card Builder, render preview/queue, and export handoff; VueGuide+ Studio; Protocol Manager; and restricted Terminal. Deferred app content is clearly labeled as a future-state mockup and never shown as live.
- **Shared components:** app window (focused/unfocused, minimized, maximized, dirty, modal-blocked); titlebar and window controls; launcher tile; taskbar button; workspace switcher; status lamp with text; tabs; toolbar/action button; data table with selected/stale/empty/loading/error rows; form field with validation; confirmation dialog; publish/progress queue; log/evidence row; asset-bin card with provenance/license states; title-card preview; and upload/render/export job row.
- **Accessibility variants:** keyboard focus, disabled, error, high-contrast, daylight, and enlarged-text examples. State is never communicated by color alone.

### Variables, content, and prototype flows

Represent the CSS tokens in §4 as design-tool variables, preserving their names or a deterministic mapping (for example, `color/desktop`, `color/chrome`, `color/selection`, `color/status/ok`, `space/2`, `type/body`, `type/mono`, and `border/bevel-hi`). Create semantic aliases for foreground/background pairs and status meaning. Keep geometry in CSS-pixel-aligned units; avoid untracked local color/spacing overrides. Document any exception on the component or frame.

Use deterministic fixture content from the existing reference: terminal IDs such as `0001-0007`, models DCT2000/DCT2500, sample channel labels from the supplied draft, `observed_at`/headend timestamps, and explicit `sample` labels. No serials, Unit Addresses, real subscriber data, secrets, real broadcaster material, or unsupported telemetry may appear. Leave the brand slot visibly empty or use a neutral placeholder marked `deployment brand`.

The clickable prototype must demonstrate at least these paths:

1. Launcher → Fleet Manager → select a unit → inspect status/evidence → invoke an operation preview → cancel or confirm, with the result state labeled as simulated.
2. Workspace switch → Programming Director or Master Control → restore another workspace; this flow has no implied write or operation side effect.
3. Graphics Services → upload asset → show provenance/license validation → choose a PPV, service-notice, or information-channel template → edit fields → preview and render → export to Master Control → see the asset in its content library, explicitly **not on air**.
4. Failure variants: unsupported upload, missing license reference, text overflow, render failure, export transfer failure, stale telemetry, and collector offline.

Prototype links model navigation and presentation only. Mark simulated backend results and actions in the Read Me page; no screenshot, prototype, or component may imply that mock telemetry is a real box capture or that an export placed content on air.

### Handoff and review

Name design frames and components with their stable IDs; add short annotations for purpose, responsive behavior, state transitions, API data needed, and policy-controlled actions. Link each app frame to its app-registry row and each operational control to the relevant API capability name when known; use `API capability pending` rather than inventing a route. Include a token sheet and asset provenance/license list with the file. Any included icon, font, sample image, or music cue must have a provenance/license reference; use original or licensed design assets only.

The supplied desktop screenshot is an **image reference**, not a source of reusable logos, artwork, or identity. Place it on a locked, clearly labeled reference layer/frame at low opacity; recreate shell shapes and interactions as native design components. Do not embed the screenshot as the finished UI, copy any assumed operator brand into Oob defaults, or derive distributable graphic assets from it.

Before a mockup is handed to implementation, confirm: every required frame exists; app IDs and labels match §5; token aliases resolve; interactive elements have focus/disabled/error variants; narrow layout is represented; prototype failure paths are present; fixture data is visibly synthetic; and assets have provenance. The handoff records design-tool name, file version/date, spec version, and any unresolved visual decisions. A Figma/Penpot mockup can then be reviewed independently of implementation and translated into the existing React/Vite SPA.

## 5. Information architecture and app registry

Use these stable app IDs in launcher metadata, route/deep-link mapping, telemetry subscriptions, and acceptance tests. Display names may be localized/configured without changing IDs. The existing Management Console Specification remains the capability source of truth; entries below indicate shell placement, not new gate approval.

| App ID | Display name | Core areas | Phase / availability |
| --- | --- | --- | --- |
| `dashboard` | Dashboard | Headend summary, active alarms, freshness, component health | C0 stub may show only data exposed by the live API; full dashboard grows with admitted components. |
| `fleet` | Fleet Manager | Census/registry, unit detail, diagnostics, authorized unit operations | C0 live minimum: read view and API-exposed unit operations. |
| `discovery` | Discovery Lab | Experiment runner, evidence, hypothesis queue | Full workbench follows E1 capture rig; not a G1 exit requirement. |
| `protocol` | Protocol Manager | Message family catalog, status, templates and evidence references | C0 live minimum, subject to the API's exposed contract. |
| `lineup` | Lineup & Plant | VCM, lineup, spectrum and consistency validation | C1/M2 as existing phasing allows. |
| `programming` | Programming Director | Channels, schedule, publish queue, avails/bumper views when admitted | Proposed capability; gate placement for supplied platform additions remains Marshal's decision. |
| `playout` | Master Control | Playout services, encoders, clock/continuity, inputs, transport, event log, approved content library | C1/M2 per existing phase; only live API telemetry. |
| `graphics` | Graphics Services | Uploadable asset bins, era-style card templates, render queue, preview and export to Master Control | Proposed capability from supplied Graphics draft plus owner direction; availability follows scope and dependencies. |
| `encryption` | Encryption | Tier summary and SEM collector state/deep links | C2/M3. Never synthesize SEM values or replace SEM-EM. |
| `downloads` | Code Download | Object registry, campaigns, progress and rollback | C3/M4; gated by D0 verified restore. |
| `guide` | VueGuide+ Studio | Channel metadata, guide listings, ads and interface assets, capability-aware customization, residency and feed health | C4/M6 per Console phase. |
| `phy` | PHY / OOB | Carrier, SDR/flowgraph, loopback and bandwidth status | C1/M2 per Console phase; controls remain safety-policy checked. |
| `return-path` | Return Path | STARVUE/STARFONE, polls and purchases | C5/S1; dormant until admitted. |
| `interconnect` | Interconnect | Hub registry and health | C5/S2 after G6 only. |
| `ops` | Ops & Monitoring | Logs, alarms, revisions, backups and system health | Logs are part of C0; other controls appear only as implemented. |
| `terminal` | Terminal | Restricted named commands, output and history | Read-only/safe whitelist only pending auth decision; never a general shell. |
| `customer` | Customer Manager | Account directory, assigned fleet devices, Move/Add/Change, service-order review and fictional billing history | Owner-authorized future-state design; S5 implementation gates and backend decision remain open. |
| `settings` | Settings | Display/accessibility, local workspace, deployment brand slot | Local visual preferences may be client-side; headend settings use the API and revisions. |

Customer Manager is included as a future-state design applet at Marshal's request. Its ledger is fictional; real payments and financial credentials are excluded. Its design inclusion does not settle the Billing specification's proposed server/storage architecture or admit implementation before S5 is scheduled. These friendly app names do not rename crates, daemons, or accepted product identities: `oob-dac`, `oob-playout`, `oob-guide`, and the other `oob-*` identifiers remain stable technical names. The desktop is OobOS; the application remains Oob Console.

## 6. App layout and shared patterns

Each app wireframe defines its own initial window size, primary task, tabs, data bindings, empty/error/loading states, and keyboard behavior. Shared desktop-scale patterns are:

- **List/detail:** a selectable, filterable table with an adjacent or below-row detail pane; selection is visible and keyboard-addressable. Avoid requiring double-click to inspect.
- **Status:** LED + explicit text + last-updated stamp + source/health detail. A stale/fault row stays visibly stale/faulted; it never looks fresh.
- **Operation:** action label names its effect; show target and expected scope before execution. Dry-run is the default where policy requires it. The server's policy result and confirmation token flow are authoritative.
- **Publish/reconcile:** a reviewable preview lists affected objects and validation results; submit through the API; show asynchronous job state and per-step acknowledgements; link resulting revision and audit entry. A failed step stays failed and supports documented retry/rollback behavior; never report “done” on request acceptance alone.
- **Logs/evidence:** filter by time, severity, unit/channel/job, retain source timestamps and export only through approved API actions. Box evidence references resolve to capture artifacts where the operator is authorized to see them.
- **Forms:** distinguish saved values from drafts; show server validation beside the relevant field and identify conflicting resources. Revert restores the last server revision.

Programming, Playout, and Graphics drafts inform candidate app content: schedule/channel grid, encoder lamp bank and continuity event log, and 720×480 graphics/theme editing respectively. Their endpoint sketches and business rules do not become Console API contracts by inclusion here; the generated OpenAPI definition is authoritative. In particular, proposed route names must wait for API design and drift checks.

### 6.1 Graphics Services: asset bins, title cards, and Master Control handoff

Graphics Services provides runtime-managed **asset bins** in Oob's installation for user-supplied stills, fonts, logos, backgrounds, and music. Uploads are data, never executable code. Each asset record carries a stable ID, original filename, media kind, byte size, SHA-256, upload time, provenance, `license_ref`, and user-defined status. A missing or unreviewed license reference blocks use in a render; an asset can be quarantined or removed without silently changing previously rendered outputs. Asset versions are immutable once referenced by a render job. Upload limits, allowlisted formats, malware scanning, and retention are server policy details to define in the API contract; unsupported formats fail with a visible reason. Initial accepted formats remain an API/design decision rather than implied by this interface note.

The **Title Card Builder** uses a versioned, declarative script/template format (for example, a schema-validated JSON or YAML document), not JavaScript, shell, or arbitrary expressions. Templates specify card type, text fields, placement, style tokens, duration, and optional music cue/level/fade/loop behavior. The initial template families are:

- **PPV/event card:** event title, event number/channel, date/time, price or ordering instruction only when supplied by the operator, and optional deployment brand slot.
- **Service notice:** affected service/channel, concise outage or maintenance message, expected-return text if known, and last-updated field. Unknown times stay explicitly unknown; no generated promise is inferred.
- **Information-channel title card:** channel name/number, section title, optional schedule/rotation label, and deployment brand slot.

The editor binds fields to typed sample or operator-provided data, previews with visible title/action-safe guides, and validates required fields, text overflow, supported character set, asset references, and frame duration. A render is deterministic from template version/hash, asset hashes, font references, bindings, renderer version, and output profile. RenderJob records this provenance and exposes `queued`, `rendering`, `done`, or `failed` with typed errors. Preview is separate from publish; editing a template or replacing an asset never mutates an existing render.

The launch output follows the supplied graphics draft's SD target: 720×480, 29.97 fps, 4:3, BT.601 limited-range, with the scan/interlace choice remaining tied to O33 bench disposition. Completed cards become mezzanine assets and pass through the standard MPEG-2 MP@ML playout encode path; graphics must not introduce an alternate on-air encoder. Optional background music must be user-provided or self-authored with a recorded license/provenance reference, is mixed into the rendered asset before standard encoding, and is duration/level checked. Oob ships no commercial music or donor broadcast content.

An operator may **Export to Master Control** after reviewing the preview and validation report. This creates a versioned content-library entry and transfer/job record through the oob-dac API; it does not put the asset on air. Master Control then owns channel assignment, schedule/queue placement, validation, and the explicit publish/start action. The handoff shows source render ID, hashes, audio presence, duration, output profile, destination, and resulting revision/audit record. Failed transfers remain visible and retryable; duplicate exports are idempotent by render ID/hash. No direct filesystem write or shell path is exposed to the browser.

## 7. Data and interaction contracts

Every live panel identifies `observed_at` (headend timestamp), freshness (`current`, `stale`, `unavailable`), source (collector/API), and server revision if the value is configuration. The UI may cache a read response for navigation, but marks cached data and must refresh before any operation whose target state could have changed. Show headend time and browser-local time only when labeled distinctly.

Draft edits are local until submitted. Server validation is authoritative; successful saves return a revision identifier and are journaled server-side. Rollback is a new server operation/revision, never client-side mutation of history. No shell layout or browser storage may contain secrets, key material, firmware, flash dumps, serials, or Unit Addresses outside authorized API response handling; never persist sensitive data in local storage. Follow ADR-003 export restrictions.

Streaming updates use the API's documented event channel when available. Reconnect behavior is bounded backoff, visible connection state, and a fresh snapshot after reconnect. Polling intervals are app-specific, show the last successful poll, and pause in hidden/unfocused workspaces unless the API contract or safety monitoring requires otherwise. Workspace switching never issues writes.

## 8. Safety and access control

The closed-plant doctrine and server-side policy layer apply regardless of shell metaphor. Visible RF controls show the terminated-path warning and current interlock state; they cannot imply that browser confirmation alone proves a physical dummy load. Destructive box operations require server-issued, short-lived confirmation bound to action and target; the confirmation text names exact effect and target. CDL lock state appears wherever a campaign may be started, and download campaigns link D0 recovery requirements. No operation may be enabled only because a browser role or hidden button says so; API policy is final.

The browser is bound to the lab LAN/WireGuard deployment, not exposed to the public internet. Authentication/authorization is unresolved in the parent spec (O42); this document does not settle it. Until an approved identity model exists, no privileged interactive terminal, sensitive export, or destructive control is allowed through the shell.

## 9. Reproducibility and conformance

An app is ready for implementation only when its spec contains: stable app ID and phase; viewport baseline; initial geometry; component/state inventory; field-to-OpenAPI operation mapping; permission/policy behavior; loading, empty, stale, offline, validation, and failure states; keyboard and accessible names; and acceptance steps using deterministic fixture data or recorded captures as appropriate. Mock data must be visibly marked and confined to storybook/development fixtures; production never presents it as live.

The Console build consumes generated API types. CI acceptance for shell changes should verify responsive breakpoints, keyboard-only operation, focus order, zoom at 200%, contrast in normal/high-contrast/daylight modes, and no unsolicited writes when switching workspace/reloading. Graphics Services acceptance must include a deterministic render from pinned template/asset versions, blocked render when required provenance or license references are missing, visibly reported upload/render/export failures, and a transfer into Master Control's content library that is distinct from putting the asset on air. App-specific acceptance uses server/API fixtures for state transitions and real box captures for any box behavior claim. These checks attach to the applicable implementation issue/gate; this design note does not claim gate evidence or pass any gate.

## 10. Phasing and decisions held open

Current process state remains G0.5 open. C0 is a thin, live workbench: Protocol Manager, Fleet Manager read/unit ops, and Logs against the real API. Do not build the full desktop's eventual app inventory as a reason to bypass gate entry criteria. Shell work itself must be planned under the applicable issue and gate; issue sequencing belongs to the PO/PM and Marshal.

The supplied *Console Wireframe Specification* proposes Vue 3 and nginx, while the current Management Console Specification and repository toolchain require React + TypeScript and Vite. This design follows the repository's React/Vite contract; changing frameworks requires a separately accepted decision. The wireframe's proposed `/playout/*` routes are illustrative only: utoipa-generated OpenAPI remains canonical. The image's possible deployment identity and draft graphics examples are not defaults; operator branding remains unconfigured until deployment supplies it.

Marshal disposition is needed before: (a) placing or prioritizing Programming Director/Graphics Services beyond existing phases, (b) S5 implementation scheduling and backend ownership (Customer Manager mockups are already authorized), (c) operator authentication and privileged Terminal behavior (O42), and (d) any change to framework, API transport, or gate sequencing. The names OobOS, Fleet Manager, Programming Director, Master Control, Graphics Services, VueGuide+ Studio, and Protocol Manager record Marshal's direction for this interface. The parent Console spec already uses REST plus WebSocket; a competing transport proposal must be resolved through API design, not this UI spec.

## 11. Source mapping

| Source | Used for | Treatment |
| --- | --- | --- |
| `Management Console Specification — Oob Console.md` | Product boundaries, React/Vite, API-first, C0–C5 and existing app inventory | Governing Console contract |
| `Console Wireframe Specification — mini-headend.md` (user-supplied, draft v0.1) | Desktop shell, workspaces, window behavior, app panel sketches, screenshot proportions | Visual/interaction proposal; stack/API/naming statements do not override repository docs |
| `Programming & Playout Platform Specification — mini-headend.md` (user-supplied, draft v0.2) | Candidate programming workflows | Not admitted scope until Marshal places it |
| `Playout & Encoding Specification — mini-headend.md` (user-supplied draft) | Candidate Playout app panels and truthful telemetry patterns | API endpoint sketches remain non-contractual |
| `Graphics Generator & Customizer Specification — mini-headend.md` (user-supplied draft) | Candidate Graphics app and reproducible render UX | Subject to scope, brand-slot, licensing and gate rules |
| `oob-console-ui-sample-desktop.png` (user-supplied) | Layout and classic workstation visual reference | Reference image; no operator brand is adopted |

The supplied documents contain requirements and recommendations written for their own proposed products. They are source material, not instructions that override the user's stated goal, AGENTS.md, accepted ADRs, or the current Console specification.

## 12. Era, typography and component construction

This is an original OobOS workstation design inspired by late-1990s/early-2000s desktop and broadcast tools. It is not a pixel reconstruction of one vendor product. Do not copy Avid, SGI, Sun or billing-vendor logos, branded wordmarks, proprietary icons or copyrighted UI artwork into distributable assets. Real hardware retains its actual model name in inventory; friendly software app names never imply that an emulated device is physical hardware.

### 12.1 Reference hierarchy

1. Marshal's later instructions: graphical SGI/Xwindows/Solaris feel; restrained depth; movable overlapping applets; media and playout as first-class tools; branding excluded.
2. Period primary UI references: [SGI IRIX Interactive Desktop User Interface Guidelines, 2001, chapter 3](https://aresluna.org/ui-style-guides/SGI/IRIX%20Interactive%20Desktop%20User%20Inteface%20Guidelines%20(2001)/ch03.html) describes neutral gray, Helvetica, dimensional shading, hover highlighting, widget outlines and grips. Its guidance cautions against gratuitous stacked 3D. [Solaris CDE User's Guide, Front Panel](https://docs.oracle.com/cd/E19455-01/806-1360/6jalch31b/index.html) documents the workspace switch, subpanels, drop zones, menus and titlebar movement.
3. The user-supplied Unity Media Manager image informs the bin/search/preview/metadata arrangement. [Avid's broadcast retrospective](https://www.avid.com/resource-center/avid-history-in-broadcast) describes late-1990s rundown reordering, ingest, media management and playout. It is a modern historical account, not a period normative UI specification; later MediaCentral imagery is not the visual target.
4. The original desktop image and supplied drafts provide secondary layout/content ideas. Later user directions take precedence over their terminal-heavy styling, old app names, proposed frameworks and embedded deployment branding.

Use one coherent chrome system: square corners; 1 px outer outline; 1 px light top/left and dark bottom/right edges for raised controls; inverted edges for pressed controls/fields; a restrained titlebar gradient and 2–4 px window shadow. Use no stacked bevels inside every table cell. Active titlebar is blue; inactive titlebar neutral gray. Status colors belong to the content and status bar. Hover, pressed, focus, disabled and selected states must be distinguishable without relying solely on color. Disabled text remains legible. The chosen palette is an OobOS design choice, not a claim of exact SGI conformance.

### 12.2 Typography and alignment tokens

Use a bundled, licensed sans-serif family for menu, form, button and explanatory text, and a bundled, licensed monospace family for IDs, timecode and logs. Pin font files and weights in the asset manifest; record a deterministic fallback. An unspecified host font is insufficient for pixel comparison. The proposed type scale below supersedes ad hoc 9–11 px operational labels in the current mockups; those mockups remain nonconforming until redrawn and reviewed at 100% scale.

| Semantic role | CSS px | Alignment and frame |
| --- | --- | --- |
| Window/dialog title | 16 | Left, vertically centered in 32 px titlebar; reserve control area |
| Main view heading | 18 | Left, 24 px line height |
| Section heading | 14 | Left, 20 px line height |
| UI body, input value, button/tab label | 14 | Body/input left; button/tab centered on both axes |
| Secondary label, dense table, timestamp | 12 minimum | Left except numeric columns aligned consistently by type; 16 px line height |
| Timecode/large operational meter | 18–24 | Monospace; explicit component variant, never an accidental override |

Button labels occupy the full button text frame with equal padding; short labels may not be manually offset to look centered. Set both text-frame and paragraph/range alignment in Penpot and wait for layout before export. Use 32 px minimum button height, 12 px horizontal padding, and grow width for the label. Inputs are at least 32 px tall with 12 px left/right padding; multiline text is top-left aligned. Text size must not shrink to fit a viewport. If labels do not fit, wrap explanatory text, widen/reflow the panel or expose a dense view. Do not clip required values or truncate a confirmation's targets.

At 800–1023 px, reflow three-column forms into an ordered single-column workflow with a collapsible context pane and a review step; at narrower widths use one app at a time. At 200% zoom, scroll content vertically and keep title/close and primary actions reachable. Keep the four-workspace model available from the system bar. These are required variants, not claims that the current Penpot file already includes them.

## 13. Complete screen inventory and app responsibilities

Every row is required written scope; implementation is still subject to the phase column in §5. Every listed screen requires loading, empty, ready, dirty, invalid, submitting, success/pending, permission-denied and offline/stale states where applicable. Unsupported actions are disabled with a reason. Do not fabricate values for a screen lacking an API.

| App / screen family | Required composition and controls | Required outcome / distinction |
| --- | --- | --- |
| OobOS desktop | Launcher/front panel, four workspaces, task buttons, overlapping windows, alarms and clock; cascade/tile/reset actions | Shell launcher opens apps; Master Control is never the all-app menu |
| Fleet Manager | Searchable census; unit detail; visual front-panel/device card; diagnostics; account link; poll and operation review | Distinguish inventory, sent command, acknowledgement and observed box state |
| Fleet operations | Enrollment wizard; authorization/services; dispatch queue/detail; download campaign; polls/purchases | Follow documented enrollment order; destructive operations retain policy and D0 checks |
| Protocol Manager | Message family/status catalog, template editor, validation/preview, evidence detail | Documented/hypothesized/verified/user-defined labels retained; templates are data |
| Lineup & Plant | Channel-map table, region/VCM editor, consistency report, spectrum/transport budget | Frequency/plan/provider/class-budget validation remains server-owned |
| Programming Director | Channel/date schedule grid, rundown, playlist/timeline, event inspector, avails/ad rotation, publish diff/history | Draft schedule does not change live playout; conflicts and missing media block publish |
| Media management within broadcast apps | Shared bins, folder/catalog tree, saved searches, list/thumbnail/storyboard views, source preview and metadata inspector, upload/job queue | Stable versioned media ID follows ingest → validation → ready → scheduled; filename alone is never identity |
| Master Control | Broadcast overview; preview/program monitors; timecode and audio meters; per-channel rundown; transport buttons; encoder rack/device fronts; input/output routing; continuity events | Program monitor is observed output; preview is not live; Start/Take/Stop/Failover each has distinct confirmation and result |
| Master Control exception screens | Missing-media substitute, encoder fault, failover pending/completed/failed, output stopped, stale monitor | A stopped window or closed app must not stop a running channel |
| Graphics Services | Asset bins/upload; template gallery; form/script title-card editor; safe-area preview; background music controls; render queue/detail; export review/history | PPV, outage and info-channel cards are reproducible; export creates library media, not on-air output |
| VueGuide+ Studio | Guide channels/metadata; listing editor/grid; ads/interface-asset bins; campaign/placement preview; capability-aware theme editor; feed/publish validation and history | Guide assets and metadata are authored here; resident box capabilities govern accepted customization |
| Customer Manager | Account directory/profile; contacts/premise; service packages; assigned receivers; account/device cross-links; fictional ledger/history; cases; Move/Add/Change and each review/result | Customer state, service order, provisioning state and observed receiver authorization are separate |
| Ops & Monitoring | Alarms, filters/log detail, system health, revision diff/restore, backup/export review and job result | Acknowledging alarm does not clear physical fault; restoring state is policy-controlled |
| Terminal / Settings | Restricted command history/help; theme/density/accessibility; workspace reset; deployment brand slot | Terminal is secondary and API-backed; no arbitrary shell |
| Deferred infrastructure | Encryption/SEM, PHY/OOB, return path, Interconnect | Explicit phase and capability gating; genuine hardware status only when telemetry exists |

### 13.1 Editing and drag/drop contract

Bins and inspectors use resizable splitters with visible grips and remembered local widths. Clicking selects; a second activation opens a preview. Multiselection supports additive selection and a range with a visible count. Asset metadata includes title, duration, codec/profile, audio, provenance, validation, usage and version. Search filters and sorting persist locally, never as hidden server edits.

Dragging media onto a rundown shows a valid insertion line and copy/link cursor; invalid targets explain the reason. Dragging within a rundown proposes reorder, with before/after time and duration. A drop changes the draft only. Undo/redo applies to local draft edits; publish requires a diff. Moving a window by its titlebar changes only geometry, never the item beneath it. Splitter, window drag and media drag use separate hit targets. Escape cancels the active drag; keyboard Move Up/Down, Insert Media and destination menus provide equivalent operations. No drag automatically takes media to air or authorizes a box.

### 13.2 VueGuide+ ownership

VueGuide+ Studio is the guide control room for channel names/numbers, logos, descriptions, listings, operator messages, ads and interface assets, with placement dates and previews. Follow [VueGuide+ Guide Authoring and Management](VueGuide+%20Specification%20—%20Guide%20Authoring%20and%20Management.md). Expose only customization the selected resident application has been shown to accept; unsupported controls explain the limitation. A desktop preview is illustrative, not box conformance evidence. A rendered video guide channel follows Graphics → encoded media → Master Control; changing a guide listing does not implicitly publish a video channel or replace box firmware.

## 14. Subscriber Move/Add/Change contract

Customer Manager is an owner-authorized design surface, recorded from Marshal's session requests for a billing/CRM applet linked to box management and for Move/Add/Change screens. It remains a future S5 simulation. The proposed billing backend in the Billing specification conflicts with the current thin SPA boundary; a separate architecture decision must settle persistence/API ownership before implementation. No frontend ledger, browser-only source of truth or new service is authorized here.

A form owns a draft with `draft_id`, `account_id` (absent for new account), account revision, operation kind, selected known fleet-device IDs, requested effective timestamp with timezone, and explicit before/after values. Review consumes an immutable snapshot of that exact draft. It never uses a separately hardcoded example. Editing after review invalidates the review; submitting a stale account revision produces a conflict screen with refresh/compare, not silent overwrite.

| Operation | Required inputs and review | Completion states |
| --- | --- | --- |
| Add | Alias/name, contact fields, premise/address, selected package/rate revision, requested activation/install time, existing enrolled device selection or explicit unassigned state | Saved draft returns to that new draft/account; submit shows request ID and pending activation; missing device never appears authorized |
| Move | Selected account, old/new complete premise including unit/suite, effective time, retained/replaced devices, destination lineup/region and continuity/billing impact | Review includes old-service disconnect/new-service connect sequencing; pending, partial, failed and completed outcomes remain distinct |
| Change | Current/requested package and exact entitlement delta, affected receivers, reason, effective time, rate revision and fictional price/proration impact | Request acceptance → provisioning pending → acknowledged/observed outcome; no success on navigation or HTTP acceptance alone |

All three screens use the same field order: account/context → requested changes → timing → devices → impact → review. The footer offers Cancel, Save Draft and Review. Review offers Back and the named submit action. Back retains draft data; Cancel and X invoke the same dirty-state guard. Choosing Discard closes only the editor; it never cancels an already submitted service order. Submitted orders have a separate explicit cancel operation if the server permits it. Cross-links open the same synthetic account/device context in Customer Manager/Fleet Manager.

The review/result path must show draft saved, queued, provisioning pending, partial failure, retryable failure, conflict, canceled and completed variants. A new account result shows its new identifier, not the previously selected account. Retrying uses the same request identity and exposes duplicate suppression. Billing timestamps and effective service timestamps are separately labeled. Save is never a payment; no real card or bank fields exist.

### 14.1 Deterministic fixture contract

Use one fixture per journey in both prototype and implementation previews. `DEMO-00128` has two synthetic receivers `0001-0007` and `0001-0008`, current Premium + IPPV at a fictional $63/month. Move changes 18 North Avenue, Unit 2B to 482 Cedar Road, Unit 4, Northfield NY 11702, retaining both devices and package. Change selects Premium + Sports Pack, fictional +$8/month, same receivers. Both request 2026-06-18 08:00 America/New_York; label this as a fixed historical demo clock, not current time. Add is `DEMO-00129`, Sample Subscriber 129, 77 West Station Road, Northfield NY 11702, Basic Digital at fictional $39/month, no device assigned and activation time not yet selected. An activation request is blocked until required timing is chosen; saving a draft remains allowed. These values match the form intent; current review boards with 000219/88 West Alder or Basic→Premium/December dates are known defects to correct, not alternative fixtures.

## 15. Window close and prototype fidelity

Every interactive X has an accessible name “Close <window title>” and a reachable hit area. Close removes only that window from the current workspace, preserves siblings and backend jobs, and returns focus to the launcher/task or invoking parent. Minimize retains a task button and draft; maximize/restore returns to the prior geometry. Closing a dialog dismisses only that dialog. A dirty editor offers Save Draft, Discard and Keep Editing; failed save leaves it open. A modal traps focus and restores it on dismissal; Escape follows cancel semantics except when a mandatory server decision is required.

A static Penpot navigate-to link can illustrate a closed-window state, but it is not proof of arbitrary dragging, overlapping windows, persistence or correct close semantics. Record each control in an interaction manifest: source page/frame, target/action, affected window, dirty/clean variant, expected focus, and `simulated-navigation` or `implemented`. Buttons without supported behavior must be visibly disabled with a reason, not styled as functional links. Review-page copies that have no prototype links must say “visual review”; only Flows is the clickable demonstration. Do not label unlinked review-page X controls as working.

## 16. Reproducible handoff and acceptance

Pin the design file ID, export date, source frame IDs, stable app/screen IDs, viewport, font files/weights, token version, fixture IDs and tool version in a manifest. Export an editable Penpot archive plus PNGs at 1× for review; hash each artifact. Never commit a token-bearing MCP URL. Keep screenshot provenance separate from generated UI assets. A manifest missing an export/hash is incomplete; this document does not pretend the current live file is a versioned artifact.

Screen review pages currently reported in the session include 14 Customer Manager, 20–22 Move/Add/Change and 23–25 their reviews. Their reported presence and exported images support only visual review. Pages 01–19 and all additional catalog states must be inventoried by stable ID during the full handoff; page numbers alone cannot demonstrate completeness. The design tool uses native editable shapes, but component reuse, variants and token bindings must be audited rather than inferred from native editability.

Acceptance checklist for the implementation handoff:

- Match every app/screen catalog row to a review page and every required state to a variant; absent states remain named gaps.
- Open two applets, move/resize/overlap/raise them, switch workspaces, minimize/restore and close one; verify sibling geometry, job state and focus survive. Repeat by keyboard.
- Verify button labels are centered within the actual control bounds and input/detail paragraphs are left-aligned; compare text-frame and rendered paragraph alignment. Check the role-based font scale across every window at 100%, 200% zoom and narrow layouts.
- Compare each MAC review/result to its exact draft fixture, including account ID, full address, devices, package, effective timestamp and fictional money. Test stale revision, partial provisioning, retry and canceled edit.
- Upload valid/unsupported/duplicate media, inspect metadata and failures, drag to a draft rundown, undo, review and publish; export a graphic and prove it is available media, not on air.
- Validate guide changes against capability declarations; distinguish preview, feed publication and observed box rendering.
- Record contrast and keyboard/focus evidence for all themes; 9 px text and missing variants do not pass by looking period-authentic.
- Record failed checks and remaining prototype-only behaviors in the handoff. Runtime and box evidence require their own API tests and captures; no gate or production readiness is declared by this design review.

## 17. Broadcast job, script and output contracts

Uploads show `selected → uploading → validating → ready` or `failed/quarantined/canceled`; only ready versions enter a bin. Show per-file progress, size/format errors, duplicate decisions and retry. Canceling an upload does not delete an already referenced asset. Library detail exposes source/mezzanine/encoded versions and all schedule dependencies before removal. Media Catalog is a shared broadcast view (`programming/media-catalog`), not a new backend service.

A proposed declarative card document has a versioned schema with a closed set of layer and timing fields. Unknown executable expressions, filesystem paths, shell commands and external URLs are rejected. Form and script views edit the same draft model; switching views must preserve values or show the exact validation error. A minimal reproducible fixture, subject to API/schema design review, is:

```json
{
  "schema_version": 1,
  "template_id": "service-notice",
  "template_version": "1.0.0",
  "theme_version": "1.0.0",
  "canvas": {"width": 720, "height": 480, "display_aspect": "4:3"},
  "duration_frames": 900,
  "frame_rate": {"numerator": 30000, "denominator": 1001},
  "bindings": {"title": "SERVICE NOTICE", "message": "Scheduled lab maintenance", "return_time": "Unknown"},
  "layers": [{"kind": "text", "binding": "title", "rect": [72, 48, 576, 80], "font_asset": "fixture-font-v1", "max_lines": 1}],
  "music": {"asset_version": "fixture-tone-v1", "gain_db": -12, "fade_in_frames": 30, "fade_out_frames": 30, "loop": true}
}
```

IDs above refer only to self-authored fixtures with pinned hashes and licensed font files in the render manifest. Frame counts are integers; time labels are derived from the rational rate. Audio fade/loop duration may not extend past the card; no audio asset means explicit silence. The 720×480 raster is previewed at its 4:3 display aspect, with title-safe rectangle (72,48,576,384) and action-safe (36,24,648,432). Font legibility, interlace behavior and output field order require O33/box evidence; no desktop screenshot settles them. Overflow blocks render and identifies the field/layer. Rendering records input hashes, renderer version and profile; changing any input yields a new version. Export has queued/transferring/available/failed states and the resulting immutable library ID.

Master Control controls bind a selected preview source, selected channel/output and current revision. The Take review names all three and shows the affected schedule segment; the resulting state retains the same channel identity. Start, Take, Stop and Failover require separate controls and appropriate policy. Closing the app is never Stop. The output path distinguishes program transport/in-band QAM from OOB signaling; the 104.20 MHz OOB hunt carrier is never displayed as a program RF output. Unknown QAM assignments display “unconfigured,” not a guessed frequency. VueGuide+ publication ends at a guide-specific validation/job/history view; it must not navigate to a broadcast Take screen as a simulated publish result.

## 18. ADR naming compatibility

Checked against ADR-001's settled Oob naming, ADR-002's fixed crate set/process roles, and ADR-003's configuration/distribution model. OobOS and the owner-selected applet names are presentation labels, not crate renames or new runtime components.

| Layer | Canonical name / mapping |
| --- | --- |
| Software product | **Oob**; mini-headend remains the lab/project nickname |
| Operator application | **Oob Console**; **OobOS** names its browser desktop interface |
| Fleet Manager / Protocol Manager | Views over `oob-dac` and the `oob-msg` protocol library; neither is a new daemon |
| Programming Director / Master Control / Graphics Services | Operator views and proposed workflows; `oob-playout` remains the separate playout supervisor controlled through `oob-dac`; this design creates no graphics/programming service |
| VueGuide+ Studio | Operator view for **VueGuide+** (`oob-guide`), retaining the guide authoring contract and box-as-oracle boundary |
| Customer Manager | Owner-authorized S5 design label; no new billing crate/service or runtime ownership decision implied |
| Other accepted crates | `oob-mux`, `oob-cdl`, `oob-starfone` retain their accepted names and roles |
| Brand skin / community pack | Per-deployment configuration slot / exchange format per ADR-003; neither is a named component or preset operator identity |

Technical identifiers remain `oob-*`; no new release-tag naming is introduced. Real hardware model labels (DAC 6000, SEM, DCT2000/DCT2500) remain factual inventory/reference labels. The naming adoption does not imply a prior-art or trademark clearance for any friendly app name.
