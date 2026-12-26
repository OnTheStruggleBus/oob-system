# Management Console Specification — Oob Console

**The operator front-end for the whole estate — settings, templates, and day-to-day operations**

*Renamed 2026-11-22 with the naming adoption: the software is **Oob**, so
this is the **Oob Console** (formerly "mini-headend Console").*

- **Date:** 2026-11-22
- **Status:** Proposed (C0 design) — core tooling, not a stretch goal; console grows with the milestone plan
- **Parent docs:** `mini-headend Project Overview`, `Oob Reproduction Plan` (§5 repo, §8 stack), `Remote Service Delivery Specification`

---

## 1. What this is

Every piece of the original estate had an operator surface: the DAC 6000
had its serial operator terminals and the WireLink command interface; the
SEM has SEM-EM. Oob Console is ours — the single front-end
through which every setting, message template, lineup, object, campaign,
and hub is viewed and changed.

The shell is **OobOS** (ADR-005). Three rules shape it:

1. **API-first, always.** The Console is a *client* of oob-dac's
   WireLink-verb admin API (tokio+axum, plan §8). It has no privileged
   back door and holds no state of the system (browser-side UI drafts and
   preferences are not system state; ADR-005 D6). Anything the UI can do, `curl`, a
   script, or the nightly canary can do through the same verbs — the API
   is the product; the Console is its best showcase.
2. **Fully configurable in-system (ADR-003).** Every setting an operator
   needs — boxes, lineup, PID plan, class budgets, entitlements,
   campaigns, listings, message templates, the brand skin slot — lives
   in oob-dac's store and changes at runtime through the
   API. oob-dac validates every save, keeps a revision history with
   rollback, and journals every change (who, when, before/after). The
   running system needs no git and opens no PRs; git governs *developing*
   Oob, not operating it. Box-type profiles are the exception: they come
   from the upstream catalog, and a new box type is added only by
   upstream PR or a fork (Marshal, QA-6); the Console selects and shows
   them but cannot create them.
3. **The box is still the referee.** Wherever the Console shows a
   setting, it also shows — or links to — the box-visible evidence that
   the setting took: the d-screen scrape, the OCR'd front panel, the
   d 14 counters. Settings without telemetry are wishes.

### Aesthetic

The desktop interface is **OobOS**, with original SGI/Xwindows/Solaris-inspired gray chrome, restrained bevels and depth, movable overlapping applets, and visual data panels. Terminal/phosphor styling is confined to logs and diagnostics. Heavy station programming, Master Control and graphics-editing responsibilities are **Downlink**-side per ADR-006. After the 2026-12-12 MVP reshape (ADR-005 addendum, same batch), Oob's primary journeys are **Fleet Operations**, **VueGuide+ Studio**, **Master Control**, **Customer Manager** (backoffice) and **Firmware Prefs**; the earlier Programming Director primary is **dropped**, with its QAM/SEM management folding into Master Control and its guide mapping into VueGuide+ Studio. Downlink Console names remain a Downlink decision; the Oob Console carries a narrow Trafficking overlay (C6) for as-run reconciliation only. The detailed [Console Interface Design Specification](Console%20Interface%20Design%20Specification%20—%20Oob%20Console.md) records names, typography, window behavior and design-tool acceptance.

Customer Manager is a **primary journey** after the 2026-12-12 reshape; its persistence owner is `oob-dac` sqlite (same database file, durability `critical`) per the ADR-011 2026-12-12 amendment (same batch). The Downlink read-only embed described in the ADR-005 2026-12-12 addendum (D2) sits inside Customer Manager and VueGuide+ Studio as an in-context widget, not a top-level applet or overlay; it does not change the 5 + 3 + 1 budget.

## 2. Architecture

```text
┌────────────────────────────────────────────────────────────┐
│ Browser (bench laptop / tablet / wallboard)                │
│   SPA — Vite + Vue 3 + TypeScript, OobOS desktop         │
└──────────────┬───────────────────────────────┬─────────────┘
     REST/JSON │                     WebSocket │ (live telemetry)
               ▼                               ▼
┌────────────────────────────────────────────────────────────┐
│ PROCESS oob-dac, the control-plane daemon                  │
│                                                            │
│ admin API (axum)                        ← the ONLY backend │
│  • WireLink verbs → REST resources                         │
│  • WS channels: telemetry, experiments, logs, alarms       │
│  • OpenAPI (utoipa) — self-documenting                     │
│  • config store: validate on save, revisions + rollback,   │
│    journal                                                 │
│ command layer + policy layer: every operation enters here  │
│                                                            │
│ linked libraries: oob-msg, oob-cdl, oob-guide, oob-mux     │
└──────────────┬───────────────────────────────┬─────────────┘
               │                               │ controls, through
               ▼                               ▼ the command layer
┌────────────────────────────┐  ┌────────────────────────────┐
│ sqlite (one file, F6-5):   │  │ PROCESS oob-playout        │
│ unit DB, config,           │  │ separate supervisor        │
│ templates, journal         │  │ ffmpeg/tsp jobs            │
│ (box types: upstream       │  │ host-network container     │
│ catalog)                   │  │                            │
└────────────────────────────┘  └────────────────────────────┘
```

- **Processes (ADR-002 decisions 1 and 5).** `oob-msg`, `oob-cdl`,
  `oob-guide` and `oob-mux` are libraries linked into `oob-dac`, not
  services. `oob-playout` is a separate supervisor process that `oob-dac`
  controls. The OOB flowgraph, which pulls packets from `oob-mux`, is
  outside this picture; the
  [runtime architecture](architecture/runtime-architecture.md) shows the
  whole system. The capture-rig adapters that feed the Console's telemetry
  are not placed by ADR-002.
- **No Console-side database.** State lives in oob-dac's sqlite file
  (unit DB, configuration, templates, journal — ADR-003; box-type
  profiles are read from the upstream catalog). Restarting the Console
  loses nothing.
- **AuthN/Z:** lab-scale. Owner account (full) + read-only "museum mode"
  guest (for demos and visitors). Token-based; the whole thing binds to
  the lab LAN / WireGuard only — never internet-exposed, matching the
  closed-plant doctrine.
- **Deployment:** one more container. The SPA is static, served by axum
  (or nginx); build in CI, version with the workspace.
- **Stack rationale:** Vue 3 + TypeScript + Vite (ADR-005 D2, accepted
  2026-12-11): single-file components and Pinia keep the shell and applet
  contract small, and types come generated from `openapi.json`; all real
  logic stays in Rust. The SPA is deliberately thin so it can be
  rewritten someday without touching the system of record.

## 3. The DAC menu, mapped

The DAC's own operator menu structure is the Console's information
architecture — period-faithful *and* proven. Top-level sections:

| Console section | Original counterpart | Plan workstream |
| --- | --- | --- |
| Dashboard | headend status displays | all |
| Fleet | DAC §9 unit DB + §11 Manage Operations | W1–W3 |
| Discovery Lab | (no original — our box-as-oracle method) | W3 |
| Protocol | (the O4 document, browsable) | W3/O4 |
| Lineup & Plant | OM/DAC channel & source config | W2/W4 |
| Playout | (OM-side services) | W4 |
| Firmware preferences | Operator firmware profile and revision controls (ADR-010) | W11 |
| Code Download | KLS/DLS console | W6/W8 |
| Guide | EPG inserter config | W8 |
| PHY / OOB | OM 1000/2000 front panel | W1 |
| Return Path | STARVUE II / STARFONE status | W7 (M5; STARFONE S1) |
| Interconnect | (hubs — period interconnects) | S2 |
| Ops & Monitoring | DAC event/alarm logs | all |
| System | DAC system parameters | — |

## 4. Feature inventory (complete)

### 4.1 Dashboard

- Plant-at-a-glance: OOB carrier + regen rate + level log; SEM QAM
  summary; box state board (each unit: last E-code, auth state, last
  seen); guide carousel health; hub status; active alarms.
- Wallboard mode: auto-cycling full-screen status for a dedicated
  monitor — the ops-room vibe, zero interaction required.

### 4.2 Fleet (unit management)

- **Registry table:** every census field — serial, UA, Platform/Family/
  Model ID, tuner variant, firmware (d 06), resident modules (d 10),
  site/hub, cord date (CPSC 02-227 flag), battery state, role
  (sacrificial / instrumented / fleet), notes. Filters and saved views.
- **DAC terminal record (the Define Terminal schema, plan §3.2):** the
  operational half of every unit — Terminal Type (One-Way / **Fone-Way** /
  Two-Way / Ethernet / DOCSIS), 40-bit Unit Address (burned-in, shown
  `nnn-nnnnn-nnnnn-nnn`), 24-bit Terminal ID (system-assigned,
  1–16777215), Account Number, On-Plant flag, Last Response, Failures,
  Power-Leveling Attempts, Non-Participating Counts, Chronic
  Non-Responding flag (threshold tunable), Install/Activation dates,
  downstream/upstream plant assignment. Census fields identify the
  hardware; these fields run it.
- **Add box (enrollment wizard):** there is no over-the-air
  auto-enrollment on the classic platform (plan §3.2) — enrollment is
  operator-side. The wizard walks it: enter UA + serial from the unit
  label (or read them off d 01/d 05 via the capture rig) → assign
  Terminal ID, type, plants, account; pick the box type from the
  upstream catalog (a type not in it needs an upstream PR or a fork —
  ADR-003) → save to oob-dac's store
  (validated, journaled; no git, no PR — ADR-003) → guided
  recovery sequence with live box evidence: factory init if `E 09`,
  unit creation if `E 11`, then connect → watch `E 00` + d 02 data
  activity land inline. Dead NVRAM batteries (r4 F4-4) surface as
  recurring `E 09` and get a maintenance flag.
- **Unit detail:** identity card, state history timeline, diagnostic
  snapshots gallery (every d-screen scrape the capture rig has taken),
  message-traffic log excerpt for this UA.
- **Unit operations (DAC §11 catalog as actions):** Connect; **Disconnect**;
  Factory Initialize; Unit Create; Cold Initialize; Init/Refresh
  Authorizations; **Purchase / Diagnostic / Chronic-Non-Responding polls**;
  Virtual Channel push; Region; Interactive; General (log port enable,
  **code download enable**, RF bypass, purchase authentication);
  Multicast-16; Phone; **Configure Transmission Parameters** (Map Name,
  Amplitude, plants, Modem Bank, RPD channel + frequency, interactive
  IDs, impulse credit limits); Control Channel Timeout. Each action shows
  the underlying message template, supports dry-run, and links the
  expected box-visible confirmation (e.g., "`E 09` clears after factory
  init").
- **Bulk operations (Define Operations model):** target selector =
  All Terminals / Terminal-ID Range / Single Terminal, filtered by RADD,
  plant, terminal type, RPD channel, or Business System; inter-terminal
  delay enforced ≥250 ms; optional Repeat-Every schedule. Every bulk op
  runs as a trackable campaign with the DAC status lifecycle — New →
  Request Sent → Timeout → Downloaded → Retrieving Status → Completed /
  Failed — per unit, with dry-run first. The arrows follow the manual's
  list order (p. 11-4), not a documented transition sequence. The
  definitions are in the DAC-6000 Operations Reference §10. Oob's
  transition table is a `hypothesized` reconstruction, recorded on
  [#22](https://github.com/OnTheStruggleBus/oob-system/issues/22#issuecomment-7106984109).
- **Safety:** destructive ops (factory init, cold init) require typed
  confirmation (`FACTORY INIT <serial>`); bulk ops always dry-run first;
  the sacrificial box is clearly badged so experiments default to it.
  The Console only *presents* these rules: oob-dac enforces them for
  every client (F6-10 — owner role, a short-lived confirmation token
  bound to operation + target serial, dry-run default, audit log). The
  **sacrificial-only CDL lock** is a per-install owner-role setting, ON
  by default, shown here and on every campaign screen; turning it off
  needs only the confirmation token (Marshal, QA-7, ADR-003 §5).

### 4.3 Discovery Lab (the W3 workbench; minimal live for G1, full scope after E1)

- **Experiment runner:** pick template → fill fields (typed editors per
  field: hex, enum, address, checksum-auto) → inject now / schedule →
  live feedback panel (capture-rig camera OCR of the front panel,
  d 02 lock state, d 14 PID/message counters, RS-232 scrape on the
  instrumented DCT2500) → record verdict → save the experiment record
  (template hash + evidence) in the store. Templates the lab creates are
  `user-defined`; contributing one to the upstream protocol document is a
  PR with its capture, and only that PR can promote it to `verified`
  (F6-6, F6-7, ADR-003 §3).
- **Hypothesis backlog board:** the discovery queue (factory-init →
  unit-creation → connect → VCM → …, per r4 F4-4 ordering), drag to
  reorder, each card carrying its current evidence count.
- **A/B injection:** send variant A to the sacrificial box, variant B
  after reset, compare d 14 counter deltas side-by-side.
- **Rate discipline:** injection rate-limited against the insertion
  bandwidth budget (§4.10) so experiments can't flood the 2.048 Mb/s
  OOB stream (1.024 Msym/s QPSK); lab injection is traffic class C5
  (F6-3), capped and isolated; budget gauge visible in the runner at all
  times.

### 4.4 Protocol (O4, browsable)

- **Message catalog:** every message family with status badge —
  *documented* / *hypothesized* / *verified* — field dictionary, wire
  layout (hex map), evidence links (experiments that proved it),
  provenance (DAC manual §, install manual §, patent #, RE artifact).
- **Template editor:** templates versioned in oob-dac's store (upstream
  templates read-only, edits saved as `user-defined` copies; import/export
  as community packs — ADR-003); structural lint
  (length fields, checksum, address-mode legality per provider-ID
  rules); diff view between versions; "used by N experiments" backrefs.
- **Addressing model:** the d 05 taxonomy as a first-class reference —
  40-bit UA unicast, the headend's own Network Address, and the seven
  labeled Multicast-16 groups (NET / EMM / SCC / DWLD / DATA / VCN /
  POLL), with EMM provider-ID (0x0000/0x0001) scoping. Every template
  shows its address mode against this map; lint flags illegal
  combinations.
- **Clear-tier PSI/SI conformance row** per ADR-007 D5 tracked here alongside message families; d 15/d 16 box-side validation remains required, with no CA descriptors in committed scope.

### 4.5 Lineup & Plant

- **Channel table:** virtual channel ↔ source ↔ program ↔ QAM output ↔
  frequency; VCM editor; source-ID mapping for the EPG; per-hub variant
  view when Interconnect exists.
- **Spectrum map:** visual band plan — QAM assignments, the OOB carrier
  (highlighted within the hunt table), guard bands; guardrails enforced
  in the editor (≤860 MHz lineup limit, STD/HRC consistency with the
  SEM's plan setting — r4 F4-8).
- **Channel plan selector:** STD or HRC, one at a time, changeable later
  (Marshal, 2026-12-25; ADR-008 decision 7). The server works out the new
  frequencies and the Console shows them as a preview before the save. A
  rollback undoes the switch. Not built yet (#26).
- **Validation:** oob-dac validates every save (schema + lineup ↔ VCM ↔
  playout ↔ SEM consistency, moved from CI into the save path — ADR-003)
  and shows the result inline. The server refuses unsafe configuration
  for every client — lineup above 860 MHz, STD/HRC mismatch, wrong EMM
  provider ID, class budgets that starve C0, a channel that overlaps the
  OOB carrier (Marshal, 2026-12-26) — with no override; none of the lineup
  checks is built yet (#26). Other failed checks block the save and name the conflicting objects.

### 4.6 Playout

- **Service matrix:** which playout instance feeds which SEM input /
  program / QAM; SRT destinations (hubs) when present.
- **Content library:** loops, barkers, the recreation "how to use your
  service" channel; preview in-browser; loudness/codec lint (MPEG-2
  MP@ML only — F3-6 enforced here, not discovered on a box).
- **Job control:** ffmpeg/tsp process status, bitrates, PCR health,
  restart actions; per-service SCTE-35 placeholder (future).

### 4.7 Firmware preferences

- **Firmware profile:** edit the operator-primary firmware preferences in `oob-dac` (operator identity/theme fields, feature flags, VueGuide+ variant, and optional callsign-slot binding) per ADR-010.
- **Revisions:** show the semver firmware revision, source SHA, output hash, and build status; revisions are append-only and all edits/builds are journaled.
- **Build outputs:** generate the CDL image and the bootstrap image plus its flasher script. CDL is the normal delivery path; TL866/68k BDM are bootstrap and recovery paths, subject to the D0 and sacrificial-unit rules.
- **Boundary:** this applet does not configure the SEM's ACP or implement an encrypted tier. ADR-007 retires M3/G3 and the FPK panel from committed scope.

### 4.8 Code Download (CDL/DLS)

- **Object library:** .obj/.dat registry with the platform compatibility
  table (F0 census output: Platform/Family/Model → object); donor
  provenance (which box, dumped when, by which D0 route); storage
  pointers into private firmware storage outside the public repository (Plan §3.3).
- **Carousel builder:** object set → carousel config (segmentation,
  repetition rates) → start/stop; live DLS segment statistics.
- **Campaigns:** target selector (platform / site / explicit unit list),
  schedule, progress tracking per box (d 10 module state via capture
  rig), success/failure ledger, one-click rollback to the pre-campaign
  object set; **prominent link to the D0 flash-recovery runbook** on
  every campaign screen (r3 F3-3 discipline).

### 4.9 Guide

*The guide stack is **VueGuide+** (crate `oob-guide`): the listings
synthesizer, the guide feed, and — if the R12 fallback is ever reached —
the substitute grid. This section is its control room.*

What the operator authors here, and the rule that the box decides how the
guide renders, are set out in the
[VueGuide+ specification](VueGuide+%20Specification%20—%20Guide%20Authoring%20and%20Management.md)
(proposed).

- **Residency census view:** d 10 modules across the fleet, per platform
  (r4 F4-5 language: which platforms have which guide build).
- **Listings pipeline:** self-authored listings from the schedule DB in
  oob-dac's store (W4 amendment) → synthesizer → carousel; transport status (OOB vs
  in-band, per the F3-5 identification experiment); opacity-check
  results (r4 F4-3) surfaced as pipeline warnings.
- **Presentation config:** genre palette (factory defaults from the
  13-frame analysis; reminder that boxes can recolor box-side), brand
  slot (our operator logo), MSGS indicator / operator-message composer
  (writes to the Messages inbox — W8 stretch), Local Weather applet
  config (W8 stretch).
- **Ops:** carousel watchdog state and restart history (F3-10),
  cold-box repopulation latency measurements (M6 exit metric), day-skip
  spot-check results from the canary.

### 4.10 PHY / OOB

- **Carrier control:** hunt-table carrier select (104.2/110.25 class
  default), EMM provider-ID config (0x0000/0x0001 — with the
  re-hunt warning from §3.1 shown inline), level target and meter log
  (the F4-1 measurement results live here permanently).
- **Radio health:** status of the chosen OOB SDR (supported set),
  flowgraph start/stop, loopback BER test runner and history, drift watch
  (GPSDO escalation flag if d 02 ever shows drift).
- **Bandwidth budget:** the ~1000 Kbps insertion shaper as traffic
  classes C0 system … C5 lab (F6-3, ADR-002) — live per-class rate bars
  against each class's floor and cap. Floors and caps are operator
  settings, editable at runtime (ADR-003); the server refuses any
  configuration that starves C0 system.

### 4.11 Return Path (M5, present but dormant until W7)

- STARVUE demod monitor (burst log, d 13 socket states, d 12 sign-on
  state machine — `MAC CONNECT → … → WAIT_SO_ACK → RUNNING` — scraped per
  box), STARFONE modem bank status (stretch S1), poll/purchase ledger, power-leveling
  attempt tracking per unit (mirrors the DAC's Power Leveling Attempts
  field), non-participating dial counts for Fone-Way units.

### 4.12 Interconnect (S2 stretch)

- **Hub registry:** site.yaml per hub (ID, region tag, lineup mapping,
  radio roles), health (regen rate, buffer depth, tunnel RTT/loss),
  last-seen; per-hub actions (restart regen, push lineup, revoke keys).
- **Kit provisioning:** generates the hub bootstrap bundle (WireGuard
  keys, container compose, config) with a printed quick-start — the
  "ship a friend a hub" workflow.

### 4.13 Ops & Monitoring

- **Canary CI:** nightly reboot → `E 00` → AUTH assert history, trends,
  failure drill-down (which stage, which box, scrapes attached).
- **Alarms:** E-code transitions, OOB loss/regen stall, carousel stall,
  hub offline, SEM unreachable; routing (email/webhook); silence rules.
- **Log explorer:** unified view — experiment commits, admin actions,
  message traffic, container events; filter by unit/section/time;
  everything exportable for the runbook.

### 4.14 System

- **Users:** owner + read-only museum-mode guest; API tokens for
  automation (canary, capture rig, hub agents).
- **Config versioning:** revision history for every configuration object
  (units, lineup, templates, carousel configs, class budgets)
  and the append-only change journal; diff + rollback in UI (ADR-003).
- **Backup/restore:** the database is the installation (F6-5, ADR-003):
  one-click full backup and restore of the single sqlite file
  (continuous whole-file backup underneath), whole-install export, and a
  restore drill button (does a dry-run restore to a scratch dir and
  reports). Optional YAML export of runtime state for diffing — local
  only, never a gate.
- **Community packs:** import/export of templates, lineups, guide themes
  and brand skins; box-type profiles only as references to upstream
  catalog entries — an import that would add a new box type is refused;
  imported items are `user-defined`; the exporter strips or refuses firmware, keys and
  box-identifying data (ADR-003 §4).
- **Containers:** status, restart, image versions; update workflow note.
- **API explorer:** the WireLink verb reference (OpenAPI), try-it
  console — the same API the SPA uses, documented for scripting.

## 5. Phasing (C0 is a stub to live for G1; the full workbench follows E1)

| Phase | With milestone | Sections delivered |
| --- | --- | --- |
| **C0** | M0.5–M1 (G1) | **Stub to live:** a minimal live workbench against the oob-dac REST adapter (#27), with Protocol + Fleet (read + unit ops) + Logs. The full Discovery Lab / experiment workbench (§4.3) follows the E1 capture rig and is not a G1 exit criterion |
| **C1** | M2 | Lineup & Plant, Playout, PHY/OOB, Dashboard v1 |
| **C2** | — | Retired with M3/G3 per ADR-007; no encryption panel is in committed scope |
| **C3** | M4 | Code Download |
| **C4** | M6 | Guide, Ops & Monitoring polish, wallboard |
| **C5** | M5 (Return Path); S2 (Interconnect) | Return Path, Interconnect |

**Applet names (ADR-005, accepted 2026-12-11; primary set reshaped
2026-12-12)** map onto the phase rows above. After the ADR-005
2026-12-12 addendum the primary journeys are:
**Fleet Operations** (factory-init and enrol, trouble tickets, dispatch
schedule, box transfer; C0 read + unit ops, grows with M2),
**VueGuide+ Studio** (guide authoring, listings, guide mapping,
fed-in-stations manager, station-graphics apply; C4),
**Master Control** (QAM/SEM management, code-download campaigns,
local-ad scheduling, plant health; C1/C3),
**Customer Manager** (subscribers, packages/pricing/channel breakdown,
PPV purchase-on-behalf, invoices, upstream-report queue, viewer stats;
C0, persistence `oob-dac` sqlite per ADR-011 2026-12-12 amendment),
and **Firmware Prefs** (ADR-010; §4.7). The earlier **Programming
Director** primary is dropped (its concerns fold into Master Control
and VueGuide+ Studio). Overlays are unchanged — **Trafficking** (C6,
ADR-006), **Art Director** (ADR-013) and **Emulator** (ADR-009 D5) —
and the poppable **Operator Wall** at `/wall` (ADR-011) is unchanged.

C0 is deliberately thin everywhere except the Lab: the worst outcome
would be building a beautiful fleet manager before the first box
connects. The Console earns sections as the headend earns milestones.

**C0 scope: stub to live (Marshal's direction, 2026-11-23).** C0 ships in
two steps.

1. **For G1 (stub-to-live):** C0 is a minimal **live** workbench against the
   oob-dac REST adapter (issue #27). It calls the real adapter and shows
   real results; it is not mock data. This is the scope the G1 exit
   requires (Milestones, G1 full tier).
2. **Post-E1 (full workbench):** the experiment-workbench functionality in
   §4.3 (typed runner with live camera-OCR and d-screen feedback, the
   hypothesis backlog board, A/B injection) is deferred until the E1 capture
   rig exists. Its scope follows the [Capture Rig Specification](Capture%20Rig%20Specification%20—%20mini-headend.md).
   Because E1 is a G1 entry criterion, this full scope lands after G1 entry
   and is not a G1 exit criterion.

Every C0 operation still goes through the WireLink-verb admin API (§2). The
stub does not add logic that the API does not expose.

## 6. Non-goals

- **Not a SEM-EM replacement** (§4.7 boundary).
- **No external billing/subscriber-management runtime.** The period DAC
  interfaced to upstream billing; Oob replaces that with an in-system
  Customer Manager journey (ADR-005 2026-12-12 addendum) whose
  persistence lives in `oob-dac` sqlite (ADR-011 2026-12-12 amendment,
  closing D2). The purchase/poll ledger (§4.11) remains a log, and all
  subscribers are fictional (`simulated` marker); no real payment
  credentials or invoice pipeline is created. Integration with any
  external billing system is out of scope.
- **No multi-tenancy.** One operator, one estate, hubs are sites not
  tenants.
- **No internet exposure, ever.** LAN/WireGuard bind only; museum-mode
  guest is read-only by construction.
- **No mobile app.** The SPA is responsive enough for a bench tablet;
  that's the whole mobile story.

## 7. What "fully featured" means at done

At M6 exit, an operator can — from the Console alone, without SSH:

1. Enroll a box end-to-end: add it to the registry (UA + serial →
   Terminal ID, type, plants) and drive it from cold (`E 09`/`E 11`) to
   authorized (`E 00`) using only guided unit ops, watching box evidence
   inline.
2. Author or edit a message template, lint it, inject it, and file the
   experiment — saved with telemetry attached (contributing it upstream
   is a separate PR, ADR-003 §3).
3. Change the lineup and have validation, guardrails, VCM push, and
   playout follow in one save, with a revision to roll back to.
4. Run a full code-download campaign against a platform, with rollback,
   and read the per-box module states as proof.
5. Watch the guide carousel health, push an operator message to the
   MSGS inbox, and verify repopulation latency after a box cold boot.
6. See every setting the system holds, its current value, its source
   (store revision and journal entry; `user-defined` vs upstream), and
   the box-visible evidence that it's live.

Anything missing from that list is a Console bug by definition.
