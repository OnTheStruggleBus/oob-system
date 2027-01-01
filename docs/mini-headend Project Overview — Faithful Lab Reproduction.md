# mini-headend — Project Overview

**Faithful lab reproduction of a GI/Motorola cable television headend, for home-lab use**

- **Date:** 2026-11-22 (status section updated 2026-11-24)
- **Status:** Living document — orientation layer over the plan, ADR, reviews, and specs
- **Owner:** Marshal (@Marshal)

---

## 1. What this is

**mini-headend** is a preservation-grade functional reproduction of the
decommissioned General Instrument / Motorola cable TV headend ecosystem —
the DAC 6000 controller, OM 1000/2000 out-of-band modulator, DLS code
download system, and their companion services — operated as a **closed
home-lab RF plant**. Its purpose is to return legacy DCT2000-series digital
cable boxes to full working operation: boot, authorization, channel map,
clear and encrypted tiers, firmware/application download, and the resident
interactive program guide, all behaving the way they did when these systems
were in service.

**MVP Console scope — Marshal, 2026-12-12.** Scope reference, not a
decision update: this restates the operator-facing MVP Marshal named in
the 2026-12-12 orchestrator session.

- QAM stream distribution; SEM management (not the streams fed to it —
  those come from Downlink).
- Local ad injection; PPV purchasing (streams from Downlink;
  purchasing/CRM on Oob).
- Billing; CRM / backoffice.
- Technical work: box issues, repair tickets, trouble calls.
- Station management: adding/removing fed-in stations (Downlink IP
  feeds, "pretend sat receivers"); viewer stats; applying station
  graphics; package management (pricing, per-user channel breakdown).
- Guide mapping. Guide **data** and feed come from Downlink; guide
  **graphics** are Oob-owned **except Prevue**, where station logos and
  package graphics flow through.
- Cable box interfaces and firmware with emulation and testing
  (ADR-009 / ADR-010); VueGuide+ output can feed firmware customization
  via `firmware_prefs`.
- A game-like frame: manage a fictitious cable company on real
  hardware.

This MVP statement is a scope reference and does not change any accepted
ADR. Anything it implies that is not already in an ADR gets shaped as an
upstream issue by oob-po.

The boxes this project serves are real, unmodified consumer hardware —
e-waste feedstock to the rest of the world, historically significant
artifacts here. They were designed to be helpless without a headend: no
connect message, no channel map, no guide, eventually an `E 01` on the
front panel forever. mini-headend rebuilds the other half of that
relationship, faithfully enough that the boxes cannot tell the difference.

This is reproduction work in the same spirit as vintage computer
restoration or period telephone exchange revival: the goal is authentic
*behavior* of the original system, verified against original documentation
and the original endpoints — not a modern re-imagining.

**Naming (adopted 2026-11-22; revised 2026-11-22).** The software is
**Oob** — OOB, *Out-of-Band*: *an out-of-band headend for DCT-class cable
boxes — an MVPD of one*. Full project identity: **Oob — An
AncientEnterprise Venture** (AncientEnterprise is Marshal's lab-project
umbrella; sibling projects carry their own names). mini-headend stays as
the lab/estate nickname. The parts:

| Part | Name |
| --- | --- |
| DAC reproduction — unit DB, entitlements, scheduler, WireLink-verb API | `oob-dac` |
| OOB transport — TS writer, PSI/SI, insertion-bandwidth shaper | `oob-mux` |
| GI message layer — the protocol document as code | `oob-msg` |
| Code download (DLS) | `oob-cdl` |
| Clear-tier playout | `oob-playout` |
| STARFONE modem-bank bridge (stretch) | `oob-starfone` |
| **Guide stack — listings synthesizer, guide feed, R12 fallback grid** | **VueGuide+** (`oob-guide`) |
| Operator front-end | **Oob Console** |

Releases are tagged after the OOB hunt-table carriers in box scroll order
(`rel/75.25` → `rel/104.20` → `rel/72.75` → …).

**Operator-agnostic by design (Marshal's direction, 2026-11-22).** Oob is
not oriented to any telco or provider, fictional or otherwise: the guide
and Console brand skin is a **per-deployment config slot** — no preset
operator identity ships, and each deployment fills the slot with its own.
The project is built so others can stand up their own plants, interconnect
them (the S2 Interconnect), share configs, and transfer subscribers between
systems. (This supersedes the ArchaiTel Digital Cable placeholder skin.)

## 2. Ground rules (what "faithful" means here)

1. **The boxes are the referee.** Every behavior is validated against real
   fleet hardware — front-panel codes, diagnostic screens, and observed
   state changes — not against what we assume the protocol ought to be.
2. **The census defines "correct."** The fleet's actual hardware, firmware,
   and resident applications (recorded per box at census) decide what the
   headend must speak and which guide experience is the fidelity target.
3. **Period-authentic means period-authentic.** MPEG-2 MP@ML only (these
   boxes decode nothing newer); 68k-era guide redraw lag is a feature to
   preserve, not a bug to fix; degradation modes behave the way the
   originals did.
4. **Closed plant, always.** All RF lives in coax, terminated into dummy
   loads and taps on the bench. Nothing radiates; nothing touches outside
   plant. Several of our operating frequencies sit inside the FM broadcast
   band — shielding and termination are policy, not preference.
5. **Self-authored content.** Playout is our own generated loops and
   authored listings. No off-air re-distribution, ever.
6. **Every experiment is a commit.** Discovery work is logged with message
   templates, box responses, and verdicts, so the protocol documentation
   grows from reproducible evidence.
7. **Software first; surplus is opportunism.** The reproduction is the
   path. Period hardware joins the estate when it appears (and it has —
   see the SEM below), but no milestone may depend on eBay.
8. **Documentation is a build artifact.** Heavy human-readable docs ship
   *with* the software from day one: the mdBook site builds in CI on every
   commit (broken links fail the build), every crate carries rustdoc, the
   API spec is drift-checked, and no stage gate passes with stale docs
   (gate rule 9).

## 3. What is being reproduced

| Original system | Role in the original network | mini-headend realization |
| --- | --- | --- |
| **DAC 6000** (Digital Addressable Controller) | System brain: unit database, entitlements, message scheduler, operator interface | `oob-dac` — Rust daemon, sqlite unit DB, WireLink-verb admin API |
| **OM 1000/2000** (OOB Modulator) | Generates the out-of-band control channel (QPSK, 1.024 Msym/s, 70–130 MHz) | GNU Radio flowgraph → a supported SDR (ADALM-Pluto, HackRF One clone, LibreSDR). The B220 is authorized (Marshal, 2026-12-26) but not yet supported (#230), and no radio is tested yet: see [the labels](Hardware%20Acquisition%20List%20—%20mini-headend.md#oob-tx-radios-authorized-supported-tested). Primary chosen at the G0.5 bench (Marshal, 2026-11-23) |
| **KLS/DLS** (Code Download System) | Delivers firmware and applications to boxes as 68k objects over the OOB stream | `oob-cdl` crate — .obj/.dat loader + carousel builder |
| **SEM V8** (SmartStream Encryptor Modulator) | Edge QAM + MediaCipher encryption | **Period hardware in the estate** — Motorola SEM V8, P/N 507199-001-00, ACP confirmed |
| **STARVUE II** | Upstream return-path receiver (5–42 MHz) | SDR receive flowgraph (M5) |
| **STARFONE** | Telephone return path for purchases/polls | VoIP-modem bridge to an mgetty bank (stretch) |
| **EPG inserter + TV Guide Interactive (i-Guide)** | Resident guide app fed listings over OOB | W8 / **VueGuide+**: donor app re-served over our own download system + synthesized listings feed |
| **DAC operator terminals + WireLink interface** | Day-to-day operations: units, messages, lineups, downloads | **Oob Console** — web front-end over the WireLink-verb API (see Console spec) |

Everything not marked "period hardware" is software we write, deployed on a
Debian 13 host: the Rust daemons and the Console in rootless Podman
containers, the PHY flowgraph as a host `systemd` service (ADR-002
decision 6, [§4](#4-lab-topology)). The one deliberate hardware
exception — the SEM — collapsed our two largest risks (QAM modulation and
MediaCipher FPK encryption) into a single period-correct appliance that was
already in the estate.

**Platform scope additions (strategy session 2026-11-24).** Three capabilities
are proposed as platform scope, not stretch goals; gate placement is for Marshal:

- **Programming** — the channel lineup, the service grid, sign-on and
  sign-off, and the schedule that drives playout and the listings.
- **Ad management** — avails, spots, campaigns and flights, trafficking, the
  as-run log and the affidavit. All ads are spliced at the headend, because the
  box has no per-subscriber ad path (hypothesized; see the Programming & Ad
  Management Specification).
- **Advanced encoding** — the MPEG-2 MP@ML 480i profile, closed-GOP splice
  points, the CBR transport budget, PCR and PSI timing, captions, and the
  verification checks. See the Encoding & Transport Specification.

**Configuration is UI- and database-driven.** Every operator setting lives in
oob-dac's store and is edited in the Oob Console or through the API. No
operator edits a YAML file by hand. `ops/*.yaml` are seed and example data
only (ADR-003).

## 4. Lab topology

This is the runtime that ADR-002 decided. Not all of it is built yet; the
[architecture chapter](architecture/runtime-architecture.md#built-and-not-yet-built)
says which parts are.

```text
  API clients         Oob Console    lab harness,    billing,
  (none of them       (browser SPA)  Discovery Lab   WireLink wire
  feeds the stream         │ REST + WS     │ API, C5      │
  directly)                │               │              │
┌─ Debian 13 host ─────────┼───────────────┼──────────────┼───────────────────┐
│ rootless Podman          │               │              │   ┌─────────────┐ │
│                          │               │              │   │ Console SPA │ │
│                          │               │              │   │ static files│ │
│                          ▼               ▼              ▼   └─────────────┘ │
│ ┌─ oob-dac: the one control-plane daemon ─────────────────┐ ┌─────────────┐ │
│ │ API adapters ─► command layer + policy layer            │ │ oob-playout │ │
│ │ all state: one sqlite file                              ├►│ supervisor  │ │
│ │ linked libraries: oob-msg · oob-cdl · oob-guide         │ │ ffmpeg/tsp  │ │
│ │ linked library oob-mux: scheduler ► packetizer ► pacer  │ │ host network│ │
│ └───────────────────────────────────────────┬─────────────┘ └──────┬──────┘ │
│                                request n  ▲ │ ▼  exactly n packets │        │
│ ══ data-plane boundary ═════════════════════╪═══ pull seam ═════   │        │
│ host systemd service                        │                      │        │
│ ┌─ GNU Radio flowgraph: the CLOCK MASTER ───┴─────────────┐        │        │
│ │ pulls transport packets; does the SCTE 55-1 coding,     │        │        │
│ │ interleaving and randomization                          │        │        │
│ └──────────────────────┬──────────────────────────────────┘        │        │
└────────────────────────┼───────────────────────────────────────────┼────────┘
                         ▼ USB or Ethernet                           ▼ UDP/GigE
                  OOB SDR (supported set)                    ┌──────────────┐
                         │ QPSK, hunt-table carrier          │ SEM V8      │
                         ▼                                   │ clear tier   │
                  BPF + attenuator                           └───────┬──────┘
                         │                                           │ QAM Annex B
                         └─────────────► combiner ◄──────────────────┘
                                            │
                                            ▼
                                     directional tap ──► plant (dummy load first)
                                                           │
                                                           ▼
       lab/captures/ ◄── lab harness ◄── capture rig ◄── boxes
```

- **Processes.** `oob-dac` is the only control-plane daemon. `oob-msg`,
  `oob-cdl`, `oob-guide` and `oob-mux` are libraries inside it, not services.
  `oob-playout` is a separate supervisor, in the host-network container
  (r4 F4-7), that `oob-dac` controls through its command layer.
- **One data-plane boundary.** The flowgraph owns the OOB stream's clock and
  pulls packets from `oob-mux`'s pacer, which fills any shortfall with null
  packets.
- **Deployment split.** The flowgraph is a host `systemd` service. The Rust
  daemons and the Console SPA run in rootless Podman containers.
- **API clients.** The Console and the lab tooling reach the system only
  through `oob-dac`'s API. Discovery Lab injection is traffic class C5
  through the same command layer and pacer.
- **Capture rig.** Camera and OCR on the front panel, a capture card for the
  diagnostic screens and an RS-232 scrape of the DCT2500: the discovery
  feedback loop's eyes.

The fleet: DCT2000 + DCT2500 boxes (DVR models included), each recorded at
census with its platform/family/model IDs, tuner variant, firmware,
resident modules, serial, and cord date. One DCT2500 is the designated
instrumented unit; a sacrificial DCT2000 fronts the risky experiments.

## 5. How the work is organized

The original workstream map, W1–W8, covers PHY/carrier, core+mux,
message discovery, clear-tier playout, code download, return path + polish,
and the guide; W5's FPK tier is retired by ADR-007. The 2026-12-09 ADR
batch adds W9 (emulator), W10 (operator layer), W11 (firmware subtree), and
W-ops (operations/scenario). Discovery runs **box-as-oracle**: the boxes *want* to connect and
their diagnostics report exactly how far each attempt got, so candidate
message formats iterate against a cooperative referee with an OCR-rigged
camera watching its front panel.

Key discoveries already banked (from the DCT2000 Installation Manual, in
hand): the full ten-carrier OOB hunt table in fixed scroll order; the
EMM provider-ID constraint (0x0000/0x0001) that gates stream acceptance;
the manual carrier-select diagnostic that serves as our acquisition test
harness; the official E-code table and its manufacturer-documented
remedies; and — best of all — a built-in fleet-wide protocol sniffer
(d 14 Message Types) that counts PIDs and message IDs on both the OOB and
in-band sides.

Milestones: **M0** documentation base (done) → **M0.5** PHY from manuals and box evidence →
**M1** connect (box reaches `E 00`) → **M2** clear tier → **G3/M3 retired** (ADR-007) → **M4** code download → **M5** return path (STARVUE) → **M6** polish, including the resident guide grid populating from our own listings feed. The definition of done is M2 + M4 + M5; M6 does not wait for M5 (Marshal, 2026-12-25; Stage Gates §2.1).

## 6. The guide question (a fidelity chapter of its own)

The interactive guide is box-side software historically delivered by the
headend's code-download system and fed listings over the control channel.
Our strategy is residency-first: census the fleet for the guide application
(i-Guide / TV Guide Interactive), re-serve a donor object to the rest of
the fleet through our own download infrastructure — a legitimate first use
of it — and then synthesize the listings feed in whatever format the
resident app parses, discovered through the box-as-oracle loop plus the
Gemstar/StarSight patent record.

Fidelity references are curated period footage and screenshots (13-frame
i-Guide analysis and a Passport Echo frame from Cincinnati Bell are already
logged): genre-colored grid cells, surf banners, quick menus, favorite
lists, the works. If no fleet box carries any guide application, the
fallback is a substitute grid themed after **Navigator/Passport** — the
interfaces the operator remembers most — with a headend-rendered
Prevue-style video guide channel as the zero-box-side-code option.

## 7. Stretch goals (registered, post-M6)

| # | Stretch goal | Document |
| --- | --- | --- |
| S1 | **STARFONE phone return** — modem-bank bridge for boxes that report purchases/polls by phone. Marshal reports no such box in the fleet, so there is nothing to test it on. The STARVUE RF return is not a stretch goal: it is M5, committed (Stage Gates §2.1) | Reproduction Plan W7 |
| S2 | **Interconnect — remote service delivery.** Operate boxes at remote sites over the internet off this headend, via small hub kits that regenerate RF locally. The modern stand-in for a master-headend-plus-hubs plant. | `Remote Service Delivery Specification — Interconnect (Stretch Goal).md` |
| S3 | **Analog tier** — the platform's period analog descrambling modes (gated sync suppression, video inversion, Hamlin compatibility) | noted in Plan §3.1; out of current scope |
| S4 | **VOD/PPV simulation** — scheduled PPV + call-ahead (P1), impulse PPV (P2, rides the M5 return path), NVOD (P3); true session VOD registered but unscoped | `VOD & PPV Simulation Specification — mini-headend.md` |
| S5 | **Billing & subscriber management** — accounts, rate cards, immutable ledger, period-styled (fictitious) statements, fictitious payments, non-pay disconnect/reconnect driving DAC entitlements; fully documented Billing API. The theater layer: the subscribers are friends and the monthly bill is half the fun | `Billing & Subscriber Management Specification — mini-headend.md` |

### 7.1 Expansion lanes

*Recorded from the strategy session 2026-11-24 (Marshal). This is a planning
construct. It orders candidate lanes and admits none of them to a gate. It
does not disposition G0–G6.*

Lanes are sorted by one question: was the set-top's trust rooted in a local
headend (reproducible on a closed plant), or in a third-party service (not
reproducible)?

| Order | Lane | Trust root | Planning status |
| --- | --- | --- | --- |
| 1 | **SciAtl cable** | Local headend: DBDS/DNCS with PowerKEY. Explorer 2000, 3000 and 8000 set-tops. The DAVIC-derived Mode B PHY is covered by the Sci-Atlanta spec (§3). | Sequenced first |
| 2 | **Satellite DCII** | Local headend: DCII, with DSR-4500-class IRDs and 4DTV receivers | Proposed to share the SciAtl CA workstream; the shared-lineage basis is open (see Sourcing) |
| 3 | **IP STBs** | Third-party service | Per-box opportunistic rescue only. Zero gates, zero planning weight. |
| 4 | **CableCARD** | Blocked at one anchor: the card factory CA and the PowerKEY/MediaCipher issuer hierarchy | Zero gates until the revival trigger below |

- **SciAtl cable.** Sequenced first. Its CA workstream is the one the
  satellite lane reuses.
- **Satellite DCII.** The strategy session proposed one CA workstream for
  both SciAtl and satellite. The shared-lineage basis is not relied on here;
  see Sourcing.
  Surplus headend hardware gives richer captures. An IRD can serve as a
  headend element: demodulator, then ASI, then mux, then QAM. The L-band never
  touches coax. If a physical satellite side is wanted, the LNB is its own
  L-band side plant. Shaw Direct runs DCII today and is a living reference.
  VideoCipher II is deprioritized. Attacks on live services are excluded by
  doctrine (AGENTS.md §7 and §11).
- **IP STBs.** Opportunistic per-box rescue only. This follows AGENTS.md §11:
  surplus finds carry no planning weight.
- **CableCARD.** The host side is reproducible: two commercial
  implementations exist, SiliconDust HDHomeRun Prime and Ceton InfiniTV
  (including SDV). The blocked anchor is the card's trust chain. Revival
  trigger: acquire a CableLabs test-CA or development M-CARD. Any such key
  material is handled under the secrets tier (AGENTS.md §5). Cheap referee: a
  used HDHomeRun Prime, about $30, as a certified host for observing the
  emulated DNCS. That purchase is Marshal's decision; nothing here orders it.

**Sourcing.** The DAVIC-derived SCTE 55-2 Mode B PHY is covered by the
Sci-Atlanta Ecosystem Specification (§3); DAVIC 1.x as a whole is not. The
Explorer 2000, 3000 and 8000 model list, Shaw Direct's DCII service, the
HDHomeRun Prime and Ceton InfiniTV host claims and the approximate $30 price
are strategy-session input and are not yet sourced to a document. The
shared PowerKEY lineage asserted for satellite DCII is contradicted by the
Sci-Atlanta Ecosystem Specification §1 table (PowerKEY on the Scientific-Atlanta
side, MediaCipher on the GI/Motorola side); it is not relied on here and is for
Marshal to resolve. The
standing searches in Prior Art §6.1 are where they get sourced.

**Lane entry step (planning construct; not a gate).** Each lane has its own
entry step, called "lane entry" here: donor box and docs acquired, plus a
first capture. The stale-docs principle of AGENTS.md §1, rule 9 is applied to
lane docs by analogy. It is not a gate rule and binds no gate. The gate
sequence G0–G6 is unchanged and still owner-dispositioned.

**Open tension (flagged for Marshal, not resolved here).** The document map
row for the Sci-Atlanta specification, Prior Art §6 and the Hardware
Acquisition List (item E) call the second front "far-future". This lane order
sequences SciAtl first. The Sci-Atlanta Ecosystem Specification's own timing is
the source to check against this order. Both statements stand until Marshal
decides which governs.

## 8. Where everything lives (document map)

| Document | What it is |
| --- | --- |
| **This file** | Orientation — start here |
| `Setup Guide.md` | Set up and run what exists today, step by step: tools on a Mac or Debian 13, the checks, the mock harness run, the no-RF loopback, git-crypt, updating, common problems |
| `ADR-001 — Emulated GI Cable Headend for DCT2000 Revival.md` (rev 8) | The decision record: scope, goals, kill criteria — **accepted (Marshal, 2026-12-11)** |
| `Oob Reproduction Plan — mini-headend.md` | The working plan: discovery methodology, workstreams, milestones, tech stack (§8), manual findings (§3.1/§3.2) — *renamed from "rust-dac Reproduction Plan" at the Oob naming adoption* |
| `DAC-6000 Operations Reference — Oob Design Basis.md` | Everything the DAC manual teaches, organized as design input |
| `Sci-Atlanta Ecosystem Specification — Explorer, DNCS, SCTE 55-2.md` | Companion spec for the rival ecosystem (theming source; possible far-future second front) |
| `Remote Service Delivery Specification — Interconnect (Stretch Goal).md` | The S2 remote-delivery design |
| `VOD & PPV Simulation Specification — mini-headend.md` | The S4 transactional layer: scheduled PPV + call-ahead, impulse PPV, NVOD, and the registered true-VOD stretch (proposed, awaiting disposition) |
| `Billing & Subscriber Management Specification — mini-headend.md` | The S5 theater layer: accounts, rate cards, immutable ledger, period-styled fictitious statements, dunning-driven disconnect/reconnect, and the documented Billing API (proposed, awaiting disposition) |
| `Programming & Ad Management Specification — mini-headend.md` | The platform's programming schedule, avails, spots, campaigns, trafficking, as-run and affidavit, with the UI-and-database configuration rule (proposed; gate placement for Marshal) |
| `Encoding & Transport Specification — mini-headend.md` | The advanced encoding profile: MPEG-2 MP@ML 480i, closed-GOP splice points, CBR transport budget, PCR and PSI timing, captions, and the lab-side verification (proposed; gate placement for Marshal) |
| `Console Interface Design Specification — Oob Console.md` | OobOS shell, era/typography contract, complete app/screen catalog, media/graphics/guide/MAC workflows and reproducible handoff (proposed) |
| `OobOS Design — Adversarial Review r1.md` | Design-specific adversarial findings, owner-request traceability, era references and remaining prototype evidence gaps; separate from the reproduction-plan review series |
| `Management Console Specification — Oob Console.md` | The operator front-end — every setting, template, and campaign, API-first over the WireLink verbs |
| `Project Milestones & Stage Gates — mini-headend.md` | The operating contract: milestone/gate map G0–G6 with entry/exit/evidence rules, enabling tracks, the living gate register, and the full development tool stack |
| `Hardware Acquisition List — mini-headend.md` | The prioritized buy list: what to acquire, in P0→P3 order, and which gate or track each purchase unblocks |
| `Capture Rig Specification — mini-headend.md` | The E1 capture rig (G1 entry): the box's three signal sources, the direct-to-PC capture paths (RCA composite, RS-232, front-panel camera), the d-screen payload map, the OCR pipeline, and the harness contract for `lab/captures/` — proposed 2026-11-23 |
| `Prior Art & External References — mini-headend.md` | The 2026-11-22 prior-art scan: closest relatives (a Mode B OOB decoder; the 33c3 DigiCipher II talk), vendor-side corroboration, box-side hobby docs, adjacent scenes, and the gap this project fills |
| `ADR-002 — Oob Runtime Architecture.md` | Runtime shape: one control-plane daemon, the pull-driven mux ↔ PHY seam with the flowgraph as clock master, traffic classes for the insertion budget, deployment split — **accepted (Marshal, 2026-11-22)**; gates Slice C/D design |
| `ADR-003 — Configuration, Extensibility and Distribution Model.md` | How Oob is configured and distributed: an operator system users run and configure themselves at runtime (no git, no PRs), three layers of change, `user-defined` trust label, community packs, firmware import tooling, server-side guardrails — **accepted (Marshal, 2026-11-22)**; the amended r6 F6-4 |
| `ADR-004 — Dependency Licensing Tiers and External-Component Packaging.md` | Dependency licensing policy: the A/B/C tiers made normative (A permissive → in-process; B copyleft/LGPL/GPL → external process only; C reference-only/barred), the packaging and compliance obligations for non-GPL-3 tools Oob ships or deploys (aggregation boundary, digest pinning, notice + corresponding-source, GPL-2.0-only incompatibility), and cargo-deny alignment — **accepted (Marshal, 2026-12-11)**; makes the #83 survey normative |
| `ADR-005 — Console Shell and Applet Contract.md` | The Oob Console shell contract: OobOS as the windowed shell inside the Console (not a product or platform), Vue 3 (O48, as relayed) with an in-house window manager, compiled-in applets declared by a typed manifest, applets as API clients only, staged edits as UI state with publish as a store save (base revision, conflict, batch), no shell or exec on the daemon host, C0 scope unchanged, a dependency register — **accepted (Marshal, 2026-12-11)**; records Marshal's applet names and Vue 3 decision; station-editor authority remains Downlink-owned. 2026-12-09 addendum establishes the applet directory (5 primary + 3 overlays + 1 poppable wall; Trafficking C6 from ADR-006, Art Director (theme-pack generator) from ADR-013, Emulator applet from ADR-009; Operator Wall at `/wall` from ADR-011). 2026-12-12 MVP addendum reshapes the primary set to **Fleet Operations, VueGuide+ Studio, Master Control, Customer Manager, Firmware Prefs** (Programming Director retired from the primary set; its surfaces fold into Master Control and VueGuide+ Studio); adds a Downlink read-only embed as an in-context widget inside Customer Manager and VueGuide+ Studio |
| `ADR-006 — Downlink Seam and Station Headend Split.md` | The seam between Oob (headend/plant) and the sister project Downlink (station): program-feed TS to the modulator adapter plus **four sideband wires** (library, listings, lineup/VCM mirror, and the Oob → Downlink outbound-only monthly upstream-report rollup — CSV + XML, NCTA-style; PPV fees / carriage counts / churn — added by the ADR-006 2026-12-12 amendment extending Decision 1) with JSON/HTTPS, file-drop/rsync and FTP transports, interactive-guide carve-out (VueGuide+, R12, Prevue renderer stay Oob), one write path per repo (F6-4 reaffirmed), Trafficking overlay as Console slot C6, Prevue callsign slot empty-and-optional. Graphics packages ride existing library/metadata and listings wires, not a wire of their own — **accepted (Marshal, 2026-12-11; amended 2026-12-12)** |
| `ADR-007 — DCII Scope Correction.md` | Remove DCII crypto from committed scope (no CA material available): retire milestone M3 and gate G3; shrink the AGENTS.md §5 secrets tier to captures-only; add a `reserved` label to `oob-msg` for former crypto family shells; the committed definition of done becomes clear-tier (M2 + M4 + M5) — **accepted (Marshal, 2026-12-11; amended 2026-12-25, gate contents in decision 3)**; scope-correction note NEW-A2 batched with this ADR's merge |
| `ADR-008 — QAM Modulator Adapter Abstraction.md` | The modulator trait and backends: two first-class Oob-shipped backends (`oob-mod-sem`, `oob-mod-swqam`) CI-tested; a community pattern for ZeeVee, Blonder-Tongue, Pico Digital, VeCOAX, Thor, Harmonic; input kind `TsOverIp` or `Hdmi`; codec-pin enforced upstream at `oob-playout`; r4 F4-7 host-net/macvlan scoped to SEM-style IP-TS adapters — **accepted (Marshal, 2026-12-11)** |
| `ADR-009 — Virtual Box Subsystem.md` | The `oob-emu` two-tier virtual box subsystem (`oob-emu-proto` zero-barrier state machine + `oob-emu-m68k` m68k CPU core booting the homebrew firmware), USB peripherals (ATSC tuners, HDHomeRun, USB-IR, USB-serial for the diagnostic port), on-screen remote widget as the default input path, shell placement in the Oob Console browser surface with WebRTC streaming from a headless Rust process, unit DB labels `virtual_proto` and `virtual_m68k` — **accepted (Marshal, 2026-12-11)**; workstream W9 with WIP cap 1 |
| `ADR-010 — DCT2000 Reference Firmware and Build Pipeline.md` | Ship a homebrew cleanroom DCT2000 reference firmware under GPL-2.0-only (deliberate split from Oob main's GPL-3.0-only to match the kernel/m68k embedded era; separate artefact, no linking); in-tree at `firmware/dct2000/`; `oob-fwbuild` orchestrator with `firmware_prefs` and `firmware_revision` tables in `oob-dac`; CDL as primary delivery and TL866/BDM as bootstrap/recovery; semver versioning; D0/F3-3 tightening with the `sacrificial-unit-verified` label at G4; same binary runs on real DCT2000 and `oob-emu-m68k` — **accepted (Marshal, 2026-12-11)**; workstream W11 with WIP cap 1 |
| `ADR-011 — Operator Layer.md` | The hobbyist operator layer: identity bundle, scenario packs + theme packs riding the same community-pack envelope, gameplay loops reusing period-authentic degradation (NVRAM-death, VCM-update-failure, hunt-carrier-degradation, trouble-ticket simulator), Operator Wall both as a Console journey and a poppable page at `/wall`, **full Customer Manager billing/CRM chain persisted in `oob-dac` sqlite** (subscriber, package, subscription, invoice, invoice-line, payment, dispatch, upstream-report entities; durability `critical`, full journal — D2 closed by the 2026-12-12 amendment), max 10 physical boxes profile enforced as `ops/units.yaml` schema CI only (not a save-path validator), Oob → Downlink monthly upstream-report rollup as the fifth seam wire (ADR-006 extension) — **accepted (Marshal, 2026-12-11; amended 2026-12-12)**; workstream W10 (W-billing retired), WIP cap 1 on W10 |
| `ADR-012 — MCP Host Integration.md` | Sibling `oob-mcp` crate on Oob and `dl-mcp` on Downlink: local MCP servers exposing per-install, labber-controlled tool surfaces (theme packs, asset generation, firmware prefs/regen, scenario/operator primitives on Oob; library/schedule primitives on Downlink), destructive tools tied to the F6-10 policy layer, localhost-only by default, shared manifest schema drafted by oob-po on the Oob side — **accepted (Marshal, 2026-12-11)** |
| `ADR-013 — Theming System and Pluggable Prevue Backends.md` | Theme-pack JSON format + three sample packs; generator (phase 1, Oob Console) with v0 parameter set frozen at `{era, region, palette, typography}`; designer (phase 2, Downlink Art Director); pluggable Prevue-channel backends (`external`, `chromium` as a bundled Podman image, `uae` later, `ffmpeg`); theme packs ride the community-pack envelope as a sibling to scenario packs — **accepted (Marshal, 2026-12-11)** |
| `ADR-014 — SD-HD Chain Scope and §8 Codec-Pin Amendment (Proposed).md` | Proposes admitting MPEG-2 MP@HL (1080i and/or 720p) as a second permitted ingest profile for the 2001–2005 SD/HD chain (ADR-006 §1 wire unchanged; ADR-007 clear-tier unchanged); enumerates HD codec parameters (profile, level, bitrate ceiling, audio range, caption carriage, PCR jitter, 720p ship/defer) as questions for Marshal to pin; names the F6-3 recost as an SUB-B dependency; explicit non-goals: nothing newer than MPEG-2; SD clear-tier playout unchanged — **proposed; draft for Marshal's acceptance** |
| `ADR-015 — Non-DCT Clear-QAM Receiver as Secondary Oracle (Proposed).md` | Proposes admitting a named standalone clear-QAM receiver as a *secondary* evidence instrument for the clear tier (ADR-007 made encrypted tier empty anyway); DCT fleet remains the primary oracle per §2; a secondary-oracle-only capture stays `hypothesized` (promotion to `verified` still needs a DCT capture + reviewed upstream PR, F6-6/F6-7); closed-plant rules (§7) and firmware custody (§5) unchanged; canary role off by default; questions owed to Marshal (model, custody, canary, promotion wording, where the policy lives, intake-runbook owner) — **proposed; draft for Marshal's acceptance** |
| `ADR-006-seam-note — PAT-without-PMT reconciliation.md` | Design note (not an ADR, not a replacement for ADR-006): reconciles the PAT-without-PMT shape that Downlink PR #14's architect review flagged with ADR-006 D6's path (b); defines the on-wire sentinel-PID convention Downlink emits, the fail-fast decision tree `oob-playout` runs, the fixture pair (`pat-sentinel-no-pmt.ts` + `pat-plus-pmt.ts`) and `tsduck analyze` invocations #175 uses, and the acceptance criteria #175 must meet before leaving Backlog — **accepted SD design (Marshal, 2026-12-11); capture pending** |
| `protocol/README.md` | The O4 protocol chapters: message families with documented/hypothesized/verified status and capture backrefs, generated from `oob-msg`, plus the PHY record |
| `architecture/README.md` | The architecture chapter (ADR-002 action 7): the runtime architecture page (topology, the PHY pull seam, traffic classes and the ADR-003 configuration layers, and what is built so far), plus crate-internal pages that land with their code (the oob-dac store, command layer, policy layer and configuration store); pages are picked up automatically |
| `VueGuide+ Specification — Guide Authoring and Management.md` | VueGuide+ as the operator's guide authoring and management tool, with the box as the rendering referee (proposed, awaiting review) |
| `corpus/README.md` | Corpus specs under the cleanroom doctrine (Plan §3.3): facts from acquired artifacts, all `hypothesized` — donor image facts, TVGOS feed research and TVGOS interface facts; pages are picked up automatically |
| `research/README.md` | Cited research notes from oob-expert (research desk): each note names its question, lists sources, labels its claims (**documented / community-corroborated / single-source / speculation**) and states the design consequence; notes are picked up automatically |
| `runbook/README.md` | The lab runbook: one entry minimum per gate — what was attempted, what broke, lessons learned; entries are picked up automatically |
| `ADR-001-adversarial-review.md`, `-r2.md` | Reviews of the ADR (rounds 1–2) |
| `Reproduction Plan — Adversarial Review r3.md`, `r4.md`, `r5.md` | Reviews of the plan (rounds 3–5; r5 is the full-corpus pass with the dedicated Sci-Atlanta section). **All three dispositioned 2026-11-22 — all findings accepted** |
| `Reproduction Plan — Adversarial Review r6.md` | First software-architecture pass (F6-1…F6-16): process topology, mux ↔ PHY timing, insertion-budget classes, config write paths, data durability, evidence chain, CI/deploy, API safety, contract drift — **dispositioned 2026-11-22: all accepted; F6-4 amended via ADR-003** |

Reviews are part of the process, not an obstacle course: every round so
far has ended with "the approach survives; here are deltas," and the deltas
get folded in at the next revision.

## 9. Status snapshot (2026-11-28; base 2026-11-22, post-dispositions)

- **Progress since 2026-11-22 (status only; gate states are unchanged —
  G0 PASS, G0.5 open):** the core of Slices C and D landed under
  Marshal's 2026-11-23 exception, which has since retired (AGENTS.md §1): the
  rest waits for the normal G1-entry rule. Merged to `main`: #14 (PR #42),
  #21 (PR #43), #15 (PR #47), #22 (PR #51), #16 (PR #52), #17 (PR #55),
  #23 (PR #57), #18 (PR #60), the policy-layer fixes #59 (PR #64) and
  #25, the runtime configuration store (PR #87). None has passed a gate.
  The Slice C/D issue-by-issue tracking is in the Milestones & Stage Gates
  doc §4.1. Outside those slices, #38 (the runtime diagrams and the
  architecture chapter, PR #89) was merged on 2026-11-28.
- **Follow-ups opened (Backlog):** #53 (replace the linear scheduler
  candidate scan with a heap or index if queue depth grows; deferred until
  a bench trigger fires), #54 (WireLink vocabulary cross-check page against
  the Oracle DAC 6000 cartridge vocabulary), and #56 (research: source the
  GI/Motorola DCII `CA_system_id` for the PSI CA descriptors).
- **WireLink corpus:** a WireLink v3.0 corpus document has been ingested on
  branch `docs/wirelink-v3-corpus`, not yet merged. Open item **O15** (the
  full WireLink 600/700 dialect reference) is therefore partly acquired;
  its §4 and §5 are still missing, and the O15 wording stays open.
- **Next steps (order for after G1 entry opens; Marshal picks each build):**
  #26 (save-path validators), then #27 (REST adapter), #49 and #29 (daemon),
  then #24 (backup and restore); #19 (message catalog) has no hard
  dependency and can take any slot. None of them can be scheduled now,
  because the Slice C/D exception has retired. That includes #49, which
  Marshal added to it on 2026-12-04 (Milestones & Stage Gates §4.1).
- Documentation base: **done** (M0). Two manuals mined in full (DAC 6000
  V3.1, SEM V8 7.1.x), DCT2000 Installation Manual in hand and folded in.
- Tech stack: **decided** — Rust workspace, GNU Radio PHY, ffmpeg/tsp
  playout, SEM for QAM + encryption; rootless Podman for the daemons and
  Console, the PHY flowgraph as a host `systemd` service (ADR-002).
  Development tool stack (build, discovery, capture, RE, CI) documented in the
  Milestones & Stage Gates doc §6.
- Process: **stage gates adopted** — every milestone G0–G6 now has entry
  criteria, exit criteria, an evidence-pack requirement, and a review
  level; G0 recorded as passed; gate register open.
- Naming: **adopted** — the software is **Oob** (OOB — Out-of-Band), the
  guide stack is **VueGuide+**, crates are `oob-*`; docs are a build
  artifact (ground rule 8).
- Prior art: **scanned** — no public attempt at a 55-1 Mode A headend reproduction found; the closest living relative is a receive-only Mode B (55-2) decoder, and the CA deep dive is Gerlinsky's 33c3 talk. Full results and follow-up actions in the Prior Art & External References doc.
- SEM V8: **in the estate**, ACP encryption module confirmed by part
  number; bench bring-up (provisioning, license check, first-contact
  archive of its management payload) is on the two-week list.
- Reviews: **dispositioned** — r3 (×11), r4 (×8), r5 (×14) all accepted
  2026-11-22; deltas folded into the plan, gates doc, AGENTS.md, HW list,
  S-A spec, and Interconnect spec in the disposition commit set. The unit
  DB is declared derived state (F5-12, since amended by F6-5); release
  tags are `rel/<carrier>` (F5-13).
- Software architecture: **decided** — r6 (×16) dispositioned 2026-11-22,
  all accepted; **ADR-002** (runtime topology, pull-driven mux ↔ PHY
  seam, traffic classes) accepted; **ADR-003** accepted as the amended
  F6-4: Oob is an operator system users configure themselves at runtime
  (no git, no PRs), ships self-authored sample content, a community pack
  format and firmware import tooling, and never ships firmware, keys or
  box-identifying data. One sqlite file is the installation, with
  one-click backup/restore (F6-5, amending F5-12). Contract drift swept
  and `docs/facts.yaml` added (F6-13).
- Since done: ADR-001 rev 8 accepted (2026-12-11); git-crypt set up in the
  repository; all 13 required checks of AGENTS.md §6 rule 6 active on both
  `main` and `dev` (seen in the branch rules on 2026-12-26).
- Awaiting (Marshal's manual actions): the git-crypt key escrow, if it is not
  done yet (F5-11; the repository cannot show it); the buy list (RF chain,
  capture rig, flash tooling, sundries — see the Hardware Acquisition List).
  No OOB TX radio is on it now: a B220 is at the bench, still to be supported
  (#230) and tested (#224).
- Pre-G0.5-exit tasks: mdBook scaffold + CI link-check + utoipa drift
  stub (F5-10), with the prose-vs-`facts.yaml` check (F6-13) — built
  (CI jobs `mdbook (link check)`, `docs facts`, `openapi drift`, the last
  a stub until Slice D); the 24 h mux ↔ PHY pull loopback (F6-2) remains.
- Awaiting (owner action from r6): repository setting "require approval
  for workflows from outside collaborators" (F6-8).
- Next physical actions: box census, SEM bench bring-up, PHY bench at a
  high hunt carrier, first connect-message experiment.

## 10. A note on intent

Nothing here touches a live cable network, a licensed service, or anyone
else's content. The plant is coax and terminators on a bench; the
subscribers are boxes that would otherwise be landfill; the programming is
made in-house. The output of the project is working history — plus a
public protocol document, so the next person who finds a DCT2000 at a
thrift store can bring it back to life too.
