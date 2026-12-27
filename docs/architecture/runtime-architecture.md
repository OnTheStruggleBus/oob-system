# Runtime architecture

How the running system is shaped
([ADR-002](../ADR-002%20—%20Oob%20Runtime%20Architecture.md)) and how it is
configured
([ADR-003](../ADR-003%20—%20Configuration,%20Extensibility%20and%20Distribution%20Model.md)).
Both are accepted (Marshal, 2026-11-22) and stay the decision records; this
page explains the result and points to the pages that hold the detail.

**Decided is not built.** This page describes the whole decided design.
[Built and not yet built](#built-and-not-yet-built) says what is on `main`.
Nothing here is a claim about box behavior.

The two diagrams of the same design are the Overview's
[lab topology](../mini-headend%20Project%20Overview%20—%20Faithful%20Lab%20Reproduction.md#4-lab-topology)
(on the bench) and the Plan's
[repository and harness design](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#5-repository-and-harness-design)
(which code runs where).

## Topology

Crates are not processes. These are the processes:

| Process | Runs as | Job |
| --- | --- | --- |
| `oob-dac` | rootless Podman container | The one control-plane daemon. It owns all state, the scheduler, the policy layer and the API adapters, and links `oob-msg`, `oob-cdl`, `oob-guide` and `oob-mux` as libraries. |
| `oob-playout` | a separate supervisor process, in the host-network container (r4 F4-7) | Runs the ffmpeg/tsp playout jobs that feed the SEM over UDP/GigE. `oob-dac` controls it through the command layer; ADR-002 does not fix the transport of that control. |
| GNU Radio flowgraph | host `systemd` service | The OOB PHY and the stream's clock master. It pulls packets from `oob-mux`'s pacer. |
| Oob Console | browser SPA, its static files served from a rootless container | An API client. It holds no state and no logic the API does not expose. |

The lab tooling is an API client too. `oob-starfone` (the stretch modem-bank
bridge) is not placed by ADR-002.

### One command path

Every operation enters `oob-dac` through one internal command layer
(ADR-002 decision 1, r6 F6-11). Each front door is an adapter over it: REST
(the Console and other API clients), the Discovery Lab, the WireLink-wire
listener (bound to localhost or the lab VLAN), billing, and the DAC's own
timers.

```text
              ┌──────────────── the command layer ────────────────┐
adapters ───► │ validate, resolve ─► policy check ─► pace, encode │ ───► oob-mux
              └───────────────────────────────────────────────────┘      scheduler
```

A command that sends no message, such as a configuration save or a cancel,
goes from the policy check to its handler.

Targeting, the status lifecycle, campaign pacing and the safety policy
therefore exist once, and the command layer is the only path into the
scheduler. A Discovery Lab injection is ordinary class C5 traffic on this
path, not a second stream source (ADR-002 decision 7). How the Discovery
Lab's door is reached is left to the issue that builds it.

The policy layer still tells the doors apart: it accepts a destructive
operation only from the owner, through REST or the Discovery Lab, with a
confirmation token. Detail: [the command layer](oob-dac-command.md) and
[the policy layer](oob-dac-policy.md).

### One failure domain

ADR-002 chose one daemon over a service per crate and over a tsduck-paced
stream. The price is that a daemon crash stops both the API and the message
source. The decided mitigations are a `systemd` restart policy for the
daemon, the flowgraph emitting null packets while the daemon is gone so the
carrier does not gap, an alert on restarts, and catching encoder panics per
command rather than per process. **The restart policy is the daemon's alone.
The OOB transmitter's unit never restarts by itself:** after any end it stays
off until [a person starts it](#configuration-layers). The design expects boxes to ride out a restart (carrier lock, with a
long Control Channel Timeout during development); no capture shows that yet.

### Deployment split

This is the decided split. The host side is built
([OOB TX host service](../runbook/oob-tx-host-service.md), #37) but has not
run on the lab host or with a radio yet; the container side is not built.

- The flowgraph runs on the host. A USB-attached radio (HackRF One clone,
  ADALM-Pluto) gets a udev rule; a network-attached LibreSDR gets a
  reachability check in its place. The primary radio is chosen at the G0.5
  bench.
- The Rust daemons and the Console SPA run in rootless Podman containers.
  Keeping the PHY out of them avoids combining rootless containers, USB
  passthrough and near-realtime GNU Radio (r6 F6-9).
- The seam's socket directory is shared between the two sides:
  bind-mounted into the container and group-owned by the flowgraph service's
  group.

## The pull seam

The system has **one data-plane boundary**, between the mux and the PHY. The
flowgraph is the **clock master** and **pulls**: it asks for *n* transport
packets when it has room, and the pacer answers with exactly *n*. Only the
SDR's sample clock defines when a symbol leaves, so a mux that pushed at its
own pace would drift against it; r6 F6-2 sets out why that fault would look
like a protocol fault at the box.

Behind the boundary `oob-mux` has three layers (ADR-002 decision 3,
r6 F6-12):

| Layer | Job |
| --- | --- |
| Scheduler | Holds PDUs with a traffic class, priority, release time and deadline; hands out one only when a pull needs it |
| Packetizer | Turns that PDU into transport packets |
| Pacer | Answers each pull and fills any shortfall with null packets (PID 0x1FFF) |

The local deployment runs all three inside the daemon. The S2 Interconnect
would move the pacer to a remote hub; no hub code is built before G6.

Rules that hold at the seam:

- **Null insertion lives in the pacer.** The one fallback is a failure: if a
  reply is late or the daemon is gone, the flowgraph fills with nulls itself
  and counts an underrun, so normal pacer fill and seam failure stay
  separable.
- **Time-bearing messages are stamped at pull**, not when they are queued.
- **The unit is the 188-byte transport packet.** That framing is
  `hypothesized` (the r4 lead) until a capture verifies it. SCTE 55-1 coding,
  interleaving and randomization belong to the flowgraph.
- **One puller**, over a local `AF_UNIX` socket with one request outstanding.

The wire contract, timeouts and counters are in
[the pull seam protocol](../protocol/seam.md); the three layers are in
[the mux pipeline](../protocol/oob-mux-pipeline.md). G0.5 asks for a 24 h
loopback with zero pull underruns and the null ratio logged (F6-2).

## Traffic classes

All DAC traffic shares one insertion budget of about 1000 Kbps. A
class-based scheduler divides it, with reserved floors and caps (ADR-002
decision 4, r6 F6-3). These classes are unrelated to the Console's build
phases, which are also numbered C0–C5.

| Class | Carries | Policy |
| --- | --- | --- |
| C0 system | time, the connect/config carousel | guaranteed floor, highest priority |
| C1 addressed | lifecycle operations, EMMs, polls | floor; never sent before its release time |
| C2 EAS | alert messages | preempts C3–C5 within its cap; no floor |
| C3 guide | listings carousel | floor |
| C4 CDL | code-download carousel | best effort, capped |
| C5 lab | Discovery Lab injection | capped, isolated, off outside lab mode |

- **Semantics are code; numbers are settings.** What each class means is
  fixed in `oob-mux`. The floors and caps are runtime operator settings in
  `oob-dac`'s store, edited through the API and Console.
- **The server refuses a budget that starves C0**, whichever client sends it.
- **Campaign spacing is not the scheduler's job.** The command layer sets each
  PDU's release time; the scheduler honors it and infers nothing (F6-11).

The selection order, the validation rules and the tolerances are in
[the class budget](../protocol/oob-mux-pipeline.md#the-class-budget-f6-3).

## Configuration layers

Oob is an operator system its users run and configure themselves (ADR-003).
Pull requests, gates and reviews govern **developing** it, never
**operating** it: the running system needs no git and opens no PRs. These
three layers of change are not the three layers of `oob-mux` above.

| Layer | Covers | Lives in | Changes by |
| --- | --- | --- | --- |
| 1. Operating the headend | boxes, unit records, lineup, PID plan, class budgets, entitlements, campaigns, listings, brand skin slot | `oob-dac`'s store | Console or API, at runtime |
| 2. Message templates | user-defined templates | `oob-dac`'s store | created or imported in the Console, at runtime; exportable |
| 3. Code and box types | protocol behavior, encoders, subsystems, box-type profiles | the repository (profiles in the upstream catalog) | upstream pull request, or a fork |

- **A box of a known type is Layer 1.** A new box type is Layer 3 only; the
  running system cannot create one.
- **Every Layer 1 save** is validated on the server, kept as a revision that
  can be rolled back, and written to an append-only journal.
- **Guardrails are server-side**, for every client: no lineup above 860 MHz,
  no STD/HRC mismatch, no EMM provider ID other than 0x0000/0x0001, no budget
  that starves C0. Destructive operations need the owner role and a
  confirmation token, with dry-run the default for bulk operations. The
  sacrificial-only CDL lock is a per-install owner setting, on by default.
- **Trust labels.** Upstream profiles and templates carry `documented`,
  `hypothesized` or `verified`, and `verified` needs a capture in a reviewed
  upstream pull request. Anything a user creates or imports is
  `user-defined`.
- **The database is the installation.** One sqlite file holds it, with each
  table classified for durability; the design includes continuous whole-file
  backup, one-click restore and whole-install export (F6-5).
- **The repository holds seed data only.** `ops/lineup.yaml` and
  `ops/units.yaml` are to be seed data and the box-type catalog. No box
  instance is committed to git.

**One file sits outside these layers: `/etc/oob/oob-tx.toml`** on the PHY
host ([OOB TX host service](../runbook/oob-tx-host-service.md)). It is host
bootstrap, like the seam socket path, and not a Layer 1 object: the store
keeps no revisions of it, and its backup and export do not cover it. Back it
up with the host.

- **It owns** which radio is attached and how to reach it (`device`, `uri`),
  the sample rate, the seam socket path and the closed-plant statement.
- **`closed_plant` stays on the host.** It is the operator's statement about
  one physical TX port, made by someone who has looked at it. No API or
  Console control sets it.
- **`freq_mhz` and `gain` are there for now.** They are operating settings,
  and the Console's PHY page is meant to control them (Console spec §4.10).
  This file is their only write path until that is designed, and the design
  must again leave exactly one (r6 F6-4, ADR-003): either the store takes
  them over and they leave this file, or they stay here.
- **The unit never starts by itself.** Someone starts it by hand after looking
  at the plant, every time: not at boot, and not after a crash
  (`Restart=no`, Marshal's ruling, 2026-12-25, #37). Each start needs a
  one-time mark that only root can set, so a tool's `systemctl restart`
  leaves it off. So neither a reboot, a
  saved setting nor a fault keys a transmitter.

Detail: [the store](oob-dac-store.md) and
[the configuration store](oob-dac-config.md).

## Built and not yet built

State of `dev` on 2026-12-25, with #37 (PR #208) added. "Built" means code
with box-free tests; no gate has passed on any of it (G0.5 is open). Update this table in the commit
that changes it.

| Piece | State | Issue |
| --- | --- | --- |
| `oob-mux` scheduler, packetizer and pacer, class budget, PID plan, PSI assemblers | built (library) | #14, #16, #17 |
| Pull-seam endpoint and reference puller | built | #15 |
| Box-free stream verification: golden vectors, property tests, `tsduck analyze` in CI | built | #18 |
| `oob-dac` store, command layer, policy layer, configuration store | built (library) | #21, #22, #23, #25 |
| Save-path validators and guardrails; today the configuration store checks unit structure only | not built | #26 |
| Daemon binary: serves the seam, applies saved configuration to the mux | not built | #29 |
| REST adapter and generated `openapi.json` | not built | #27 |
| WireLink-wire adapter | not built | #28 |
| Backup, restore and export | not built | #24 |
| `oob-msg` message catalog (the crate is empty) | not built | #19 |
| Flowgraph pull source block, OOB TX flowgraph (`.grc` + runner) and box-free loopbacks | built (box-free, null sink; no RF) | #36 |
| The 24 h RF loopback into a dummy load (G0.5 evidence) | not done (bench hardware) | #36 |
| Flowgraph host `systemd` unit, udev rules, radio check (USB or LibreSDR reachability) | built (checked in a Debian 13 container, no radio) | #37 |
| Radio check called after a container restart (F4-7, F6-9, ADR-002 action item 6) | not built | #29 |
| Nightly hardware canary, which calls the same check without a reset (F6-8) | not built (design only until G1 passes) | #215 |
| Container build and run files for the daemons and Console | not built | — |
| Pacer control channel and carousel statistics | not built | #49 |
| E1 capture rig | not built | #45 |
| Lab harness: inject, capture, verdict | built (scaffold; mock injection and capture, no box) | #190 |
| Seed data and box-type catalog under `ops/` | not built | #30 |
| `oob-cdl`, `oob-guide`, `oob-playout`, `oob-starfone` crates; Oob Console | not started | — |
