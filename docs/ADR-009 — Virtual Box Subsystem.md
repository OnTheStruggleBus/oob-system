# ADR-009 — Virtual Box Subsystem (`oob-emu`)

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role);
  oob-dev-core and oob-dev-console (consulted, per AGENTS.md §14 step 3)
- **Addresses:** Marshal's virtual-box ruling of 2026-12-09:
  two-tier virtual box subsystem (proto + m68k), USB peripherals
  subsystem, on-screen remote as the default input path, labelled in
  the unit DB with the same validators as physical units. New
  workstream **W9 oob-emu** (Marshal's ruling 1), WIP cap one in
  flight (Marshal's ruling 7).
- **Builds on:** ADR-002, ADR-003 (unit DB validators; F6-10 policy),
  ADR-005 (applet contract and shell), ADR-007 (clear-tier scope);
  ADR-010 (homebrew firmware runs on the virtual m68k box);
  ADR-012 (MCP tools operate on virtual boxes identically); AGENTS.md
  §4, §7, §8.
- **Does not decide:** the specific m68k core crate (Marianne /
  musashi-rs / own); the specific software MPEG-2 decoder crate
  (deferred to the first `oob-emu-proto` dev issue); the on-screen
  remote's visual language (an authored asset in the theme pack per
  ADR-013).

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- **Console budget (Marshal, 2026-12-09):** the emulator applet is counted as the third overlay in the approved 5-primary + 3-overlay + 1-wall budget (ADR-005 addendum).
- Two tiers in `oob-emu`: `oob-emu-proto` (Rust state machine; clear
  MPEG-2 decode; minimal OSD; zero-barrier, no dumps) and
  `oob-emu-m68k` (m68k CPU core + DCT2000-shaped I/O harness; boots
  any DCT2000-compatible firmware blob — the Oob reference, a
  labber's own build, a third-party homebrew; **DCT2000 shape only
  for now**, room to grow later).
- Virtual boxes **labelled in the unit DB** as `type: virtual_proto`
  or `type: virtual_m68k`, same validators as physical units.
- USB peripherals: first-class **ATSC USB tuners** (Hauppauge
  WinTV-dualHD via `libdvbv5`), **HDHomeRun Connect** (networked);
  enhancements USB-IR (Flirc, LIRC), USB video capture / HDMI
  loopback, USB audio out, USB-serial for the virtual RS-232 port.
  Access layer `rusb` + `libdvbv5`, Linux-first.
- **On-screen remote widget** = default input path; USB-IR =
  enhancement.
- On-screen remote shell placement: *"whatever is architecturally
  easier"*. Architect decides in this ADR.

## Context

Hobbyists will not always have a physical DCT2000. Virtual boxes:

- Make the project usable with zero hardware (proto tier).
- Provide a unified test surface for the homebrew firmware (m68k tier
  running the same binary that real units run; ADR-010 D6).
- Let scenario packs (ADR-011) scale past the physical box count.

Forces:

- **Zero-barrier onboarding.** Proto tier must run without extra
  hardware or firmware files.
- **Fidelity ceiling.** The m68k tier must boot the homebrew reference
  firmware (ADR-010) bit-for-bit as the real DCT2000 does, so a bug in
  firmware reproduces in the virtual box and is debuggable on dev
  hardware.
- **Hobbyist diversity.** USB-tuner support opens the "virtual box
  watching OTA channels" workflow without touching regulated bands.
- **On-screen remote shell placement.** Marshal deferred to me; see
  decision 5.
- **WIP cap (Marshal's ruling 7).** One W9 in flight at a time. This
  shapes how the subsystem lands — it is a series of small landings
  under a shared crate umbrella, not one monolithic merge.

## Decision

1. **Two tiers under the `oob-emu` umbrella.**

   - **`oob-emu-proto`** — Rust state machine. Speaks `oob-msg`
     directly; models box state (`AUTH` / hunt / tune / `E 00` …
     `E 09` / powered-off); decodes clear MPEG-2 via a software
     decoder; renders a minimal OSD over the decode. No CPU emulation.
     Zero firmware needed. Purpose: integration-tests `oob-msg` and
     `oob-cdl` message families end-to-end; fastest unit of test; viable
     virtual box for scenario packs that do not need hardware-accurate
     behaviour.
   - **`oob-emu-m68k`** — m68k CPU core + DCT2000-shaped I/O harness.
     Boots any DCT2000-compatible firmware blob: the Oob reference
     (ADR-010), a labber's own build, a third-party homebrew. DCT2000
     shape only for now; the harness is written to grow more models
     later but does not try to be a generic STB emulator.

2. **Unit DB labels.**

   - Virtual boxes appear in `oob-dac`'s units table with
     `type: virtual_proto` or `type: virtual_m68k`.
   - Same validators run on them as on physical units. Same enrolment
     flow. Same VCM binding. Same lineup binding.
   - `type: virtual_proto` supports a subset of the behaviours
     `type: virtual_m68k` supports; the subset is declared in the
     box-type catalog (upstream, per ADR-003 QA-6: new box types land
     only through upstream PRs) so operators can see what each virtual
     type is capable of.
   - `ops/units.yaml` schema CI covers the virtual types alongside
     the physical ones; the max-10-boxes profile statement (ADR-011
     D4) is a schema-CI check on seed data, not a runtime save-path
     refusal.

3. **USB peripherals subsystem.**

   - First-class subscriber hardware:
     - **ATSC USB tuners (Hauppauge WinTV-dualHD via `libdvbv5`).**
     - **HDHomeRun Connect** (networked; no OS-USB driver surface).
   - Enhancements:
     - **USB-IR receivers (Flirc, LIRC)** — for the labber with a
       real remote in hand.
     - **USB video capture / HDMI loopback** — for routing emulator
       video to external displays or capturing the virtual box's
       output for evidence.
     - **USB audio out** — same purpose, audio tier.
     - **USB-serial** for the virtual RS-232 diagnostic port — exposes
       the virtual box's `d 02` / `d 15` surface to a labber's
       terminal.
   - Access layer: `rusb` (libusb) + `libdvbv5`; Linux-first;
     Windows/macOS parity deferred. The `oob-emu-usb` subcrate wraps
     access; `oob-dac` records which USB peripherals a virtual box has
     attached (with persistent udev-style identifiers where available).

4. **On-screen remote widget is the default input path.** A
   Cisco-softphone-style DCT2000-ish remote rendered in the emulator
   surface. Full button set: power, channel up/down, numeric pad,
   volume, menu, guide, info, exit, A/B/C, FAV. The widget emits IR
   codes into the emulator's I/O harness exactly as a USB-IR receiver
   would, so the emulator never cares which input path drove it.

5. **On-screen remote and emulator window placement: Oob Console
   browser surface.** Chosen as "architecturally easier" (Marshal's
   deferral) for these reasons:

   - Labbers already run Oob Console; adding a second desktop toolkit
     splits dev weight and documentation surface.
   - ADR-005 already fixes the Console shell; an applet view with the
     on-screen remote + emulator video fits ADR-005's applet contract
     naturally.
   - The emulator process runs out-of-band (headless Rust process;
     m68k core; software MPEG-2 decoder) and streams video + OSD +
     audio to the Console browser surface over a **local socket**
     (WebRTC for video/audio; websocket for control, remote presses,
     state).
   - The emulator process is **not** in-browser: WASM m68k emulation at
     frame-rate plus MPEG decode is doable but inflates the browser's
     attack surface and the dev loop. Headless Rust process is simpler,
     respects the one-control-plane rule (the Console is the view; the
     emulator is a backend subject to `oob-dac` config), and plays
     nicely with ADR-012 MCP tooling.
   - The browser surface is an applet under ADR-005's contract:
     emulator applet in the Console applet directory (the third overlay
     in the 5+3+1 budget, per Marshal's 2026-12-09 amendment to ADR-005).
     Launches a specific virtual box by unit DB ID; displays the on-screen
     remote; renders decoded video + OSD; exposes a d-screen scraper for
     integration tests.
   - **Second-screen case:** the applet is poppable to its own window,
     like the Operator Wall (ADR-011 D3). One UI code path, two
     framings. This keeps the pop-out pattern uniform across the
     Console.

6. **Same binary runs on real DCT and `oob-emu-m68k`.** The m68k harness
   presents the DCT2000's I/O map, interrupt vectors, and timer model;
   a firmware binary built by `oob-fwbuild` (ADR-010) runs unmodified.
   Diagnostic-port output is captured through the USB-serial virtual
   device for scripted integration tests. CI builds the firmware and
   runs it on the virtual box as part of every PR touching `firmware/`
   or `oob-emu-m68k`.

7. **Scenario packs scale through virtual boxes (ADR-011).** A scenario
   pack may declare N virtual boxes with types, lineup assignments, and
   subscriber bindings. The unit DB accommodates them like real boxes.

8. **WIP cap.** W9 has a WIP cap of one in-flight issue at a time
   (Marshal's ruling 7). The subsystem lands in a sequence of small
   issues under this ADR: `oob-emu` crate skeleton → `oob-emu-proto`
   state machine → MPEG-2 decoder integration → on-screen remote applet
   → USB subsystem skeleton → HDHomeRun first — then m68k harness in a
   later wave.

## Consequences

- `oob-emu` is a new top-level crate under `crates/`; subdivided into
  `oob-emu-proto`, `oob-emu-m68k`, `oob-emu-usb`, `oob-emu-remote`.
  Workstream W9 owns all of these.
- `oob-dac`'s unit-type catalog grows two entries; validators unchanged.
- The Console SPA gains the emulator applet (overlay in the ADR-005
  applet directory, not a primary journey); its OpenAPI surface grows
  endpoints for launching, pausing, querying state, scraping d-screens.
- The homebrew firmware test surface collapses to one path: real box
  runs it; virtual box runs it; CI runs it on virtual box; captures
  speak the same language.
- Zero-barrier onboarding: a fresh clone can run through `oob-emu-proto`
  with no hardware.
- USB subsystem is Linux-first; Windows/macOS labbers get the proto
  tier out of the box and the m68k tier running against networked
  peripherals (HDHomeRun) and the on-screen remote only, pending libusb
  parity.

## Options considered

### Option A — Two tiers, Console applet (SELECTED)

**Pros:** zero-barrier proto tier; m68k fidelity for firmware testing;
one toolkit (Console); one control plane; same validators as physical.

**Cons:** two codepaths to maintain (proto state machine vs full m68k);
mitigated by sharing the OSD renderer and USB subsystem.

### Option B — Desktop (Tauri/GTK) emulator window

Rejected: splits toolkit from Console; duplicates applet shell
affordances; harder to integrate with the F6-10 confirmation flow for
destructive emulator ops.

### Option C — Full in-browser WASM emulator

Rejected: feasible but inflates browser attack surface (MPEG-2 decoder
+ m68k core as WASM); forecloses the "same binary as real DCT" test
guarantee; harder to attach USB peripherals cleanly.

## To revisit

- The m68k core crate choice (open question for the first
  `oob-emu-m68k` dev issue).
- The software MPEG-2 decoder choice (`ffmpeg-next` proposed; purer-Rust
  option deferred).
- Windows/macOS USB parity when a labber actually needs it.
- Whether the HDHomeRun path becomes the recommended default for
  virtual-box OTA (likely yes, once tested).

## Action items

1. [x] Marshal accepted this ADR on 2026-12-11.
2. [ ] oob-po: shape the W9 issue series under the WIP cap (ruling 7):
   `oob-emu` crate skeleton → `oob-emu-proto` → MPEG-2 decoder →
   on-screen remote applet → USB subsystem → HDHomeRun → m68k harness.
3. [ ] oob-architect: ADR-005 addendum (this batch) adds the emulator
   applet to the Console applet directory as an overlay with pop-out.
4. [ ] oob-dev-core (follow-up): m68k core selection and the I/O
   harness shape.
