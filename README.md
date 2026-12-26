# Oob — a faithful homelab reproduction of a DCII-shape cable headend

**Oob** is a software reproduction of a GI/Motorola DCII-shape cable
television headend — the DAC 6000 controller, OM-class out-of-band
modulator, KLS/DLS code download system, STARVUE II / STARFONE return
paths, and the guide-data feed — operated as a **closed home-lab RF
plant** so real DCT2000-class cable boxes boot, tune clear services,
receive code download, and show a period-authentic program guide again.

The project is a **homelab / hobbyist tradition** piece. The fleet
hardware is the referee: every behaviour is validated against box
diagnostics, never assumptions. The lab/estate nickname is
**mini-headend**; the guide stack is **VueGuide+**; the operator UI is
**Oob Console**. The operator brand skin is a per-deployment config
slot — no preset operator identity ships.

**Commercial deployment is unsupported** — that is a scope and support
statement, not a license restriction. Oob is GPL-3.0-only (the firmware
subtree is GPL-2.0-only; see "License" below); the GPL permits unlimited
commercial use of the program and bars further restrictions. ADR-011
simply says: this project is for hobbyist closed-plant reproduction, so
no roadmap weight, SLA, conformance claim or upstream support attaches
to a commercial operator-headend deployment.

## Can I run it?

**Not as a headend yet.** There is nothing to install: no program to
start, no container and no Console. You can build the code, run every
check, and do two test runs that need no cable box and send no RF.
The [Setup Guide](docs/Setup%20Guide.md) takes you through it step by
step, on a Mac or Debian 13, and lists what works today.

## What's in — what's out

This is the committed scope: what Oob is meant to become. Most of it is
not built yet.

ADRs 006–013, landed as one batch on 2026-12-09, reset the project's
committed scope:

**In scope (committed):**

- **Clear-tier plant.** OOB QPSK signalling, hunt-table carriers, VCM,
  entitlements, unit DB, factory-init → unit-creation → connect
  enrolment, STARVUE return. (STARFONE phone return is a stretch goal.)
- **Clear-tier playout** through `oob-playout` + a pluggable
  [modulator adapter](docs/ADR-008%20—%20QAM%20Modulator%20Adapter%20Abstraction.md)
  (first-class: Motorola SEM V8, software QAM over GNU Radio + an SDR
  from the supported set; community-contrib: ZeeVee, Blonder-Tongue,
  Pico Digital, VeCOAX, Thor, Harmonic).
- **Homebrew DCT2000 reference firmware** —
  [GPL-2.0-only cleanroom firmware](docs/ADR-010%20—%20DCT2000%20Reference%20Firmware%20and%20Build%20Pipeline.md)
  authored from datasheets and air-reverse-engineered protocol
  knowledge; delivered to boxes over CDL (primary) or TL866/BDM
  (bootstrap). Same binary runs on real DCT2000s and on `oob-emu-m68k`.
- **Virtual boxes** —
  [`oob-emu-proto`](docs/ADR-009%20—%20Virtual%20Box%20Subsystem.md) (Rust
  state machine, zero firmware, zero barrier) and `oob-emu-m68k` (m68k
  CPU core + DCT2000-shaped I/O harness; boots the same firmware a
  real box does). Virtual boxes live in the unit DB with the same
  validators as physical boxes.
- **USB peripherals** for virtual boxes: **ATSC USB tuners** (Hauppauge
  WinTV-dualHD via `libdvbv5`) and **HDHomeRun Connect** for sourcing
  clear OTA content; USB-IR, USB video capture, USB audio out, and
  USB-serial for the diagnostic port as enhancements.
- **Operator layer** —
  [identity bundle, scenario packs, gameplay loops, Operator Wall at
  `/wall`, fictional subscribers](docs/ADR-011%20—%20Operator%20Layer.md).
  Period-authentic degradation (NVRAM death, VCM-update failure,
  carrier degradation) drives a trouble-ticket simulator.
- **MCP host-mode** — a sibling
  [`oob-mcp`](docs/ADR-012%20—%20MCP%20Host%20Integration.md) crate
  exposes per-install, labber-controlled tool surfaces (theme packs,
  firmware prefs, CDL campaigns, scenario primitives). Localhost-only
  by default; destructive tools require the F6-10 confirmation token.
- **Theming system** — a
  [JSON theme-pack format](docs/ADR-013%20—%20Theming%20System%20and%20Pluggable%20Prevue%20Backends.md)
  with a sliders-and-knobs generator (Oob Console, MVP) and a
  DPaint-like Amiga-era designer (Downlink Art Director applet,
  end-goal). Prevue-style channel renderer is Oob-side with a
  pluggable backend (external, chromium, uae, ffmpeg).

**Out of scope (explicitly):**

- **No DCII crypto.** Scope-corrected on 2026-12-09:
  [ADR-007](docs/ADR-007%20—%20DCII%20Scope%20Correction.md) retires
  milestone M3 and gate G3 — no CA material is available for a
  cleanroom reproduction. The former crypto message families survive
  as `reserved` shells in `oob-msg` so a future custom-CA profile
  could land without wire-format churn, but no such profile is
  planned. The committed definition of done is clear-tier.
- **No station-side authoring.** Program scheduling, the library/clip
  store, bumpers, promos, Master Control and Art Director live in the
  **Downlink sister repo** (see below). The seam between Oob and
  Downlink is fixed by
  [ADR-006](docs/ADR-006%20—%20Downlink%20Seam%20and%20Station%20Headend%20Split.md).
- **No real broadcaster content, ever.** Playout is self-authored
  loops and authored listings only. No off-air redistribution.
- **No GitHub credentials or cloud API keys in the running system.**
  Oob opens no PRs. The running system is operated through its
  Console; the repository is for developing Oob.

## The hobbyist stance

- **Max 10 physical DCT2000 boxes per install** — a profile statement,
  to be enforced only as `ops/units.yaml` schema CI on seed data (not
  built yet, #30). The runtime save path does not refuse an 11th box;
  homelab-friendly.
- **Unbounded virtual boxes.** `oob-emu-proto` runs with no hardware
  whatsoever; `oob-emu-m68k` runs the homebrew firmware against an
  m68k core. Scenario packs scale through virtual boxes.
- **USB ATSC tuners and HDHomeRun** source clear content to virtual
  boxes (for the "watching OTA channels" workflow) without touching
  regulated bands.
- **Software QAM** (GNU Radio + ADALM-Pluto range-hacked / HackRF One
  clone / LibreSDR) is a first-class modulator backend alongside the
  period-authentic Motorola SEM. The primary SDR is chosen at the
  G0.5 bench by the F4-1 level log.
- **Fictional subscribers** (future-state, S5) — temporal box↔subscriber
  bindings with easy reassign (F6-10-gated) that moves entitlements with
  the household. Persistence owner is open pending the Billing spec
  (ADR-011 D2, reopened 2026-12-10).
- **Gameplay loops** — NVRAM dies, VCM updates fail, hunt-table
  carriers degrade; fictional-subscriber trouble tickets drive the
  diagnostic surface.
- **Scenario packs** ship worlds: *1997 upstart with 32 channels*,
  *college-town micro-op*, *converting a 1985 analog plant in 1998*.

## Downlink sister repo

Station-side authoring — schedule DB, library/clip store, theme-pack
designer, Master Control — lives in a separate **Downlink** project
that Marshal creates. Oob is the plant; Downlink is the station that
sends via uplink to the plant's downlink. The seam is fixed by
[ADR-006](docs/ADR-006%20—%20Downlink%20Seam%20and%20Station%20Headend%20Split.md):

- Program-feed wire (primary): MPEG-2 TS carrying PAT and the
  elementary-stream PIDs (PES in TS, PCR in TS adaptation); `oob-mux`
  inserts PMT/CAT/SI.
- Library/metadata and listings wires: three transports —
  JSON/HTTPS pull (default), file-drop/rsync, FTP (Tribune TMS
  style; passive default; anonymous allowed per binding).
- Lineup/VCM read-only mirror Oob → Downlink.
- **One write path per repo (F6-4 reaffirmed).** Neither repo writes
  the other.

Interactive guides (VueGuide+, R12 fallback, the Prevue-style video
guide channel renderer) stay on the Oob side and consume Downlink's
wires. The brand-skin asset slot stays on Oob; Downlink supplies the
asset.

## Status

- **G0 passed** (retroactive); **G0.5 open** (the PHY-ready gate; see
  the Milestones doc).
- **Foundation ADR batch (ADR-006 through ADR-013) landed in PR #168**
  — the scope correction, the Downlink seam, the modulator adapter
  trait, the virtual box subsystem, the homebrew firmware pipeline,
  the operator layer, the MCP host integration, and the theming
  system all accepted as one coherent pack.
- The core of Slices C and D (`oob-mux` and `oob-dac`) is on `main`;
  nothing is through a gate. Their open issues wait for G1 entry.
- Backlog #118–#167 shaped post-batch by oob-po against the expanded
  scope (seam consumers, Trafficking C6 overlay, Operator Wall,
  subscribers, scenario packs, firmware prefs, `oob-fwbuild`,
  modulator adapter + first two backends, `oob-emu-proto`, USB
  subsystem, `oob-mcp`, theme-pack format, generator v0 applet,
  sample theme packs).

Gate register and workstream state are authoritative in
[`docs/Project Milestones & Stage Gates — mini-headend.md`](docs/Project%20Milestones%20&%20Stage%20Gates%20—%20mini-headend.md).

## Governance / contributing

[`AGENTS.md`](AGENTS.md) is the operating contract — read it before
you contribute. The short version:

- **Marshal is the owner.** He authorizes feature scope and merges
  every PR (his merge is the approval).
- **Role reviews, two lenses.** oob-qa reviews bugs; oob-architect
  reviews drift. No other role comments on a PR.
- **Closed plant is a hard rule** (§7). Dummy load first; leakage
  sweep before connecting any coax; nothing radiates.
- **Destructive box operations default to the sacrificial unit** (§7,
  §11). Code download, cold initialize, flash write-back —
  sacrificial DCT2000 first, D0 verified restore before any fleet box.
  The `sacrificial-unit-verified` label attaches at G4 on any
  firmware-subtree or physical-DCT2000 card.
- **Every experiment is a commit.** The box is the referee; no
  capture, no evidence.
- **Documentation is a build artifact** — change and docs land in the
  same commit; mdBook builds in CI; no gate passes with stale docs.

## License

- **Oob main repository:** GPL-3.0-only (see [`LICENSE`](LICENSE)).
- **Firmware subtree (`firmware/dct2000/`, planned — not yet in-tree;
  see Repository layout below):** GPL-2.0-only, a
  deliberate split documented in
  [ADR-010](docs/ADR-010%20—%20DCT2000%20Reference%20Firmware%20and%20Build%20Pipeline.md)
  D1 to match the kernel/m68k embedded era. The firmware is a
  separate artefact built with a cross-toolchain and loaded as opaque
  bytes; there is no in-process linking with Oob's Rust code, so the
  license split carries no linking issue (ADR-004 tier reasoning).
- Both licenses **permit unlimited commercial use** and bar further
  restrictions on recipients (GPL-3 §§2, 10; GPL-2 §§5, 6). The
  hobbyist scope above is a project posture, not a legal restriction.

## Safety and intent

Closed plant only. Several OOB carriers sit inside the FM broadcast
band, so shielding and termination are policy, not preference.
Self-authored content only. Self-owned hardware only. Sacrificial-
unit discipline on every destructive box operation. Nothing here
touches a live cable network, a licensed service, or anyone else's
content — the subscribers are boxes that would otherwise be
landfill, and the output is working history plus a public protocol
document.

## Documentation map

Everything human-readable lives in [`docs/`](docs/) and builds into
an mdBook site in CI. The [Setup Guide](docs/Setup%20Guide.md) shows
how to build it on your own computer. Start here:

| Start with | What it is |
| --- | --- |
| [Setup Guide](docs/Setup%20Guide.md) | Set up and run what exists today — tools, checks, two test runs, git-crypt |
| [Project Overview](docs/mini-headend%20Project%20Overview%20—%20Faithful%20Lab%20Reproduction.md) | Orientation — ground rules, topology, document map |
| [Milestones & Stage Gates](docs/Project%20Milestones%20&%20Stage%20Gates%20—%20mini-headend.md) | The operating contract — gates G0 → G6, tracks E1–E4, gate register |
| [Reproduction Plan](docs/Oob%20Reproduction%20Plan%20—%20mini-headend.md) | Workstreams W1–W11 + W-ops, discovery methodology, tech stack |
| [`AGENTS.md`](AGENTS.md) | Working rules for AI agents in this repo |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to take an issue and send a change back |
| [ADR-002](docs/ADR-002%20—%20Oob%20Runtime%20Architecture.md) | Runtime architecture (accepted) |
| [ADR-003](docs/ADR-003%20—%20Configuration,%20Extensibility%20and%20Distribution%20Model.md) | Configuration + distribution (accepted) |
| [ADR-006](docs/ADR-006%20—%20Downlink%20Seam%20and%20Station%20Headend%20Split.md) | Downlink seam (accepted) |
| [ADR-007](docs/ADR-007%20—%20DCII%20Scope%20Correction.md) | DCII scope correction (accepted) |
| [ADR-008](docs/ADR-008%20—%20QAM%20Modulator%20Adapter%20Abstraction.md) | QAM modulator adapter (accepted) |
| [ADR-009](docs/ADR-009%20—%20Virtual%20Box%20Subsystem.md) | Virtual box subsystem (accepted) |
| [ADR-010](docs/ADR-010%20—%20DCT2000%20Reference%20Firmware%20and%20Build%20Pipeline.md) | Homebrew DCT2000 firmware pipeline (accepted) |
| [ADR-011](docs/ADR-011%20—%20Operator%20Layer.md) | Operator layer (accepted) |
| [ADR-012](docs/ADR-012%20—%20MCP%20Host%20Integration.md) | MCP host integration (accepted) |
| [ADR-013](docs/ADR-013%20—%20Theming%20System%20and%20Pluggable%20Prevue%20Backends.md) | Theming system + Prevue backends (accepted) |

## Repository layout

```
crates/      oob-dac, oob-mux, oob-msg (current)
             oob-cdl, oob-playout, oob-starfone, oob-guide,
             oob-mod + oob-mod-sem + oob-mod-swqam + community
             backends, oob-fwbuild, oob-emu (-proto/-m68k/-usb/
             -remote), oob-guide-prevue, oob-theme, oob-mcp
             (planned per the ADR batch)
flowgraphs/  GNU Radio OOB TX (software QAM and STARVUE RX are planned)
firmware/    planned, not in the tree: dct2000/ (GPL-2.0-only
             cleanroom, W11)
lab/         harness/ discovery runner (mock runs only today),
             captures/ run logs and box evidence; captures/box/, keys/
             and firmware/ are git-crypt folders
ops/         agent-guard.py, check-agent-hooks.py, docs checks,
             ci/ (TSDuck stream check, dev sync)
             planned: lineup.yaml, units.yaml (seed data + box-type
             catalog; ADR-003, #30) and the nightly canary (#215)
docs/        mdBook source — specs, protocol, ADRs, runbook,
             adversarial reviews, facts.yaml
.github/     agent role files, PR template, workflows
.claude/     Claude Code subagent launchers, one per role, and
             settings.json (agent guard on every shell call)
.cursor/ .gemini/ .codex/ .github/hooks/
             the same agent guard for Cursor, Gemini CLI, Codex,
             Copilot (Kimi Code users: uv run --python 3.12 python3
             ops/install-agent-guards.py)
```
