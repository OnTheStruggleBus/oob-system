# ADR-013 — Theming System and Pluggable Prevue-channel Backends

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role);
  oob-dev-console (consulted; AGENTS.md §14 step 3)
- **Addresses:** Marshal's theming-system ruling of 2026-12-09:
  minimal shipped format + generator (phase 1, Oob Console) +
  designer (phase 2, Downlink Art Director applet) + pluggable
  Prevue-channel backends (external, chromium, uae, ffmpeg). The
  Chromium backend ships as a **bundled Podman image**; the generator
  v0 parameter set is **frozen at `{era, region, palette, typography}`**,
  extensible via version bump (Marshal's ruling 20).
- **Builds on:** ADR-003 (community packs; one envelope, siblings),
  ADR-005 (applet contract), ADR-006 (Prevue is Oob-rendered,
  Downlink-fed; callsign slot empty-and-optional), ADR-010 (firmware
  theming compile-time baked), ADR-011 (scenario packs + theme packs
  siblings), ADR-012 (MCP asset-gen tools).
- **Cross-repo limit:** The Downlink designer and roundtrip in the
  owner direction are product targets. Their interface and timing
  remain subject to Downlink PO/architect decisions and the proposed
  seam extension; this Oob ADR accepts Oob's format and backends.
- **Does not decide:** which specific FOSS PrevueGuide project the
  external backend connects to (research; oob-expert follow-up); the
  specific visual language of the three sample packs; the Amiga-era
  **palette profile** or **period-font ship list** that the end-goal
  aesthetic engine (decision 3) targets — deferred to a later
  revision after an oob-expert research pass (see "To revisit").

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- **Minimal shipped:** theme-pack format (JSON manifest + assets),
  2–3 sample packs showcasing it.
- **Generator** (phase 1, Oob Console): slider UI — **era, region,
  palette, typography** — generates a theme pack from parameterized
  templates. v0 parameter set frozen; extensible via version bump
  (ruling 20).
- **Designer** (phase 2, Downlink Art Director applet): upload
  SVG/bitmaps, edit strings, live preview, MCP-tool-assisted asset
  gen (ADR-012).
- **Roundtrip.** Generator output → designer input → shareable pack.
- **Prevue-channel renderer: pluggable backend** — `backend::external`,
  `backend::chromium`, `backend::uae`, `backend::ffmpeg`.
- **Chromium backend bundled as a Podman image** (ruling 20).

## Context

Themes span at least four target surfaces: boot splashes on the
DCT2000 (monochrome overlay), VueGuide+ consumer UI on the box, the
Prevue-style video guide channel (Oob-rendered), and the Console
shell/applet skinning (ADR-005). Each has different capabilities. A
single theme-pack format encodes all four and lets a labber author
once, apply where it fits.

The Prevue renderer is an interesting case: it is Oob-side and
data-fed by Downlink (ADR-006 D7), but the rendering backend is
genuinely plural — from a modern browser compositor to a period-
authentic Amiga-emulated stack. ADR-013 makes the backend pluggable.

Forces:

- **Minimal shipped scope.** Ship the format and 2–3 sample packs;
  grow from there.
- **Two authoring surfaces.** Generator (Oob Console) for quick
  parameterized themes; Designer (Downlink Art Director) for full
  hand-authored themes. Roundtrip must work.
- **Prevue backends plural.** Ship four backends with clear phasing.
- **Compile-time baking for firmware.** The theme pack knows which
  assets are firmware-compile inputs (ADR-010 D9); the
  generator/designer surface the subset of theme-pack fields that
  firmware consumes.
- **Sibling packs envelope (ADR-011 ruling 6).** Theme packs ride the
  community-pack envelope as a sibling to scenario packs; one
  manifest, `pack_kind` discriminates.

## Decision

1. **Theme-pack format.**

   - **JSON manifest** (`theme.json`) + an `assets/` folder.
   - Manifest sections:
     - `metadata` — name, author, license, version, created-at,
       `pack_kind: "theme"` (community-pack sibling tag).
     - `identity` — operator-name string override, callsign-slot
       string (may be empty per ADR-006 D9 and ADR-011 D1), era tag.
     - `palette` — named colours; subset used for box OSD
       (constrained), subset for Console shell, subset for Prevue
       renderer.
     - `typography` — font refs (filename in `assets/fonts/`);
       fallback chain.
     - `assets` — bitmap/SVG/font refs with role tags (`boot_splash`,
       `channel_logo`, `prevue_bumper`, `console_wallpaper`, ...).
     - `slides/` **subdirectory** — the authored-content shelf that
       the phase-2 designer (decision 4) writes to and the Prevue
       renderer / `oob-playout` read from. Content types (each a PNG
       plus a sidecar metadata JSON pair in the same directory):
       channel bugs / station IDs, channel logos, channel ident cards,
       into-/out-of-commercial bumpers, into-/out-of-show bumpers,
       technical-difficulty cards, please-stand-by cards,
       EAS/emergency-alert overlays, test patterns. A sidecar
       `slides/aesthetic.json` documents the Amiga-aesthetic
       constraints the pack claims (palette profile, intended fonts,
       interlace flags, scanline flags); the validator enforces
       shape, not pixel-accurate conformance (that is a renderer
       concern). The `slides/` subdirectory is defined here by the
       theme-pack format; no directory is created in-tree by this
       ADR.
     - `bindings` — maps roles → target surfaces. A labber can bind a
       single splash asset to both `boot_splash` and `prevue_bumper`
       or specify different ones.
     - `backend_hints` — per-Prevue-backend overrides (CSS for
       Chromium, workbench-skin for UAE, filter-graph string for
       FFmpeg, connection shim for external).
   - **Validate-by-construction** on Oob import and generation (same
     validators as the ADR-012 D5 path and the Console upload path).
     Downlink validator reuse and roundtrip are pending the joint
     versioned-schema review in the seam note; this Oob decision does
     not bind Downlink's internal asset model.

2. **Sample packs shipped.** Three: *small-town* (friendly, late-90s
   palette), *regional* (corporate, slick), *upstart* (DIY, early-90s
   palette). Each exercises every manifest section so they double as
   reference for the format. Callsign slot is left blank in two of
   the three; the third uses an obvious placeholder (e.g., `WTTY`) to
   demonstrate the slot without claiming an identity (ADR-006 D9,
   ADR-011 D1).

3. **Generator (phase 1, Oob Console).**

   - **Slider UI.** v0 parameter set **frozen at `{era, region,
     palette, typography}`** (Marshal's ruling 20). Extensible via a
     version bump: future generator versions declare a new parameter
     set with their own frozen tuple; the manifest records which
     generator version produced each pack so the designer can flag
     a mismatch cleanly.
   - Click "generate" → produces a theme pack from parameterized
     templates. Generator output is a complete pack — labber may
     refine in the designer.
   - Lives as a Console applet under ADR-005's contract. It is an
     **overlay** in the Console applet directory (ADR-006 Console
     budget: **5 primary + 3 overlays + 1 poppable wall**, as amended
     by Marshal on 2026-12-09 during PR #168 review; the Theme
     generator is one of the three overlays alongside the Trafficking
     overlay (C6, ADR-006) and the virtual-box Emulator applet
     (ADR-009 D5)).
   - **MVP vs end-goal (Marshal, 2026-12-10).** The v0 described above
     is the **MVP**: a sliders-and-knobs generator that writes a
     theme pack from parameterized templates against a modern
     rasterizer. The **end-goal is both**: the same slider input is
     rendered through an **Amiga-era aesthetic engine** (chunky
     32-colour or 64-colour EHB palette, 320×200-ish NTSC-interlaced
     bitmap, period fonts, dithering, sprite overlays, scanline /
     interlace artefacts) that targets the hardware-shaped look the
     DCT fleet expects to decode and the look the era authored. The
     aesthetic engine is a later revision of the generator, not of
     the theme-pack format; v0 packs remain loadable in the aesthetic
     generator (the manifest records which generator version produced
     each pack, so the designer can flag a mismatch cleanly).

4. **Proposed designer (phase 2, Downlink-owned scope).**

   - The candidate Downlink designer is a **DPaint-like chunky-palette
     bitmap editor**
     targeting the Amiga-era aesthetic (decision 3's end-goal). It
     authors channel graphics, bumpers, and program-interruption
     screens; outputs land in the theme pack's `slides/` subdirectory
     (decision 1). **Content types to support:** channel bugs /
     station IDs, channel logos, channel ident cards,
     into-/out-of-commercial bumpers, into-/out-of-show bumpers,
     technical-difficulty cards, please-stand-by cards,
     EAS/emergency-alert overlays, test patterns.¹
   - Full editor: upload SVG/bitmaps, edit strings, preview per-
     surface. **MCP-tool-assisted asset gen (ADR-012)**: Oob tools
     (`generate_boot_splash`, `generate_channel_logo`,
     `generate_osd_tone_bitmap`) and Downlink tools
     (`generate_bumper`, `generate_prevue_strip`, `generate_promo`)
     surface into the designer's asset shelf.
   - Live preview: Prevue mock, OSD mock, boot-splash mock, Console
     shell mock; the designer honours the aesthetic constraints the
     pack's `slides/aesthetic.json` declares.
   - Proposed export targets the Oob theme-pack format; cross-repo
     compatibility awaits the joint schema and import review.
   - **Scope.** The content-type list is an Oob-side proposal for
     Downlink PO and architect review. Downlink's existing role brief
     mentions an Art Director journey, but its Console, applet name,
     exact editor scope, and build timing require Downlink decisions.
     No Downlink implementation follows from this Oob ADR.

   ---

   ¹ Prevue and Preview Channel were historically authored on Amigas
   (Video Toaster / ToasterPaint / Deluxe Paint IV); the Amiga-era
   aesthetic is period-authentic fidelity, not stylistic affectation.

5. **Proposed cross-repo roundtrip.** Oob generator output →
   Downlink designer input → Oob-authorized import is a design target,
   not a verified or adopted Downlink contract. Joint schema/version,
   validator, and import/export rules must be agreed before claiming
   that a generated pack can be edited and re-imported. Within Oob,
   `metadata.version` carries the pack's declared version.

6. **Prevue-channel renderer: pluggable backend.** Trait in
   `crates/oob-guide-prevue/` with four backends:

   - **`backend::external`** — connects to an existing FOSS
     PrevueGuide project (community-maintained). Ships a connection
     shim + docs; does not vendor the project. oob-expert pass will
     name the default external target.
   - **`backend::chromium`** — **baseline, modern authoring. Bundled
     as a Podman image** (Marshal's ruling 20). Headless Chromium
     renders HTML/CSS with theme-pack bindings; a compositor produces
     MPEG-2 480i output into `oob-mux`. Shipped with Oob.
   - **`backend::uae`** — period-authentic Amiga stack bundled in a
     Podman image. Phases in later; targets a known-good Workbench +
     PrevueGuide-era demo environment; licensing verified by an
     oob-expert pass before the image ships.
   - **`backend::ffmpeg`** — minimal filter-graph fallback. For
     labbers who want the Prevue strip without a heavy backend;
     renders listings in a plain filter graph.

   **Placement.** All four Prevue backends (`external`, `chromium`,
   `uae`, `ffmpeg`) run on the Oob side as the Prevue renderer per
   ADR-006 D6 ("Prevue is Oob-rendered, Downlink-fed"). Downlink
   supplies authoritative library and listings records through their
   existing bindings; bumper and Prevue-strip asset delivery needs a
   separately reviewed transport/binding before implementation.
   Downlink hosts no Prevue backend.

   Labber picks per-install default; may override per-channel (one
   channel's Prevue uses UAE, another uses Chromium). The per-channel
   choice lives in `oob-dac`'s lineup rows (not a new table; a
   `prevue_backend_hint` column).

7. **Theme-pack bindings and on-air strip travel across backends.**
   Each backend honours the theme-pack's Prevue bindings (palette,
   typography, promo rotation, callsign slot if set). Differences
   between backends are visual-stack details, not content-selection
   details. The compositor interface is the same: input = (listings
   snapshot, theme pack, callsign slot string or empty, current
   time); output = MPEG-2 480i frame sequence to `oob-mux`.

8. **Firmware theming subset (ADR-010 D9 coordination).** The theme
   pack's firmware-affecting fields (boot splash bitmap, OSD tones,
   operator-name string, help text, palette constraint, optional
   callsign-slot binding) are surfaced in the generator/designer as
   the **firmware prefs projection**. Oob's own generator or
   authorized import may update the bound `firmware_prefs` row
   (ADR-010 D3); a Downlink designer only exports a candidate pack
   and never writes Oob state directly. The labber then regenerates
   the firmware revision explicitly. **No implicit rebuild.**

9. **Community-pack sibling tag.** `theme.json`'s `metadata.pack_kind`
   is `"theme"`. Scenario packs use `"scenario"`. Brand-skin assets,
   box-type profiles and message-template packs use their own
   `pack_kind` values. ADR-011 D1(b) records the envelope; this ADR
   reaffirms it on the theme side.

## Consequences

- `crates/oob-guide-prevue/` grows with the four-backend trait;
  `backend::chromium` (bundled Podman image) and `backend::external`
  (shim) ship with the first release, `backend::uae` and
  `backend::ffmpeg` come later but have reserved trait slots. The
  Podman image for Chromium is published alongside Oob release tags
  (same pin cadence as the firmware builder image, ADR-010 D2).
- **ADR-004 §2 compliance for the bundled Chromium image
  (Marshal-aligned, 2026-12-11).** The Chromium bundled Podman image is a
  specific Prevue-backend component carve-out from ADR-004's
  operator-sourced default. The image carries the full ADR-004 §2
  release-engineering checklist: pinned digest (not a floating tag);
  license text + upstream NOTICE captured in the deploy artifact
  (`licenses/` or `third-party/`); pinned upstream source reference
  (repository URL + exact build commit/digest) in the deploy
  documentation; a written corresponding-source offer alongside the
  image. The carve-out does not open ADR-004's general bundled-image
  question; it is scoped to this backend only.
- `crates/oob-theme/` is a new crate: Oob theme-pack validator and
  generator templates. A shared designer schema awaits joint review.
- Oob Console gains the generator overlay. A Downlink designer is a
  later Downlink-owned proposal, not an implementation disposition.
- Theme packs are a community-pack sibling format alongside scenario
  packs and brand-skin assets. ADR-003 community-pack machinery is
  reused.
- Prevue backend plurality lets the hobbyist pick fidelity vs
  convenience per plant/channel.

## Options considered

### Option A — JSON format + generator (Oob) + designer (Downlink) + four pluggable backends (SELECTED)

**Pros:** two authoring surfaces for two audiences; roundtrip; four
backends covering the real spread of hobbyist taste.

**Cons:** ships a Podman image (Chromium) with non-trivial size;
mitigated by making it optional per-install.

### Option B — Single-backend Prevue (Chromium only)

Rejected: forecloses the period-authentic Amiga path and the
external-project connection shim.

### Option C — No generator; designer only

Rejected: contradicts Marshal's phasing; closes the zero-barrier
"click to generate" UX for labbers who do not want to author SVGs.

## To revisit

- External backend target (oob-expert follow-up).
- UAE licensing (oob-expert follow-up; may land in a later ADR if
  licensing is tight).
- Firmware-prefs projection — confirmed read-only until explicit
  regen; revisit if operator feedback asks for implicit rebuild (do
  not implement without an ADR change).
- Generator v1 parameter set (version bump; v0 is frozen at the
  four parameters named in decision 3).
- **Amiga-era aesthetic end-goal (Marshal, 2026-12-10)** — two items
  not locked in by this revision:
  (a) which Amiga-era **palette profile** ships as the v0 aesthetic
      — 32-colour planar, 64-colour EHB, HAM-6, or a shortlist the
      labber picks from per pack. Trade-off is decode fidelity on the
      DCT fleet vs authoring freedom in the designer.
  (b) which **period fonts** are shipped and under what licensing.
      Candidates to investigate: **Topaz** (the Amiga 1.x/2.x system
      font, authored by Jim Hastings for Commodore, licensing status
      varies by revision and redistribution path), **Helvetica
      Narrow** (proprietary; a licensed revival or a metrics-
      compatible F/OSS substitute is needed), and the cable-industry
      Prevue/Preview Channel typographic revival candidates (e.g.
      TV-ident fonts whose licensing is unclear). oob-expert
      research pass: name the ship list and its licensing shape
      before the aesthetic engine's first release.

## Action items

1. [ ] Marshal: accept this ADR.
2. [ ] oob-architect: ADR-005 addendum names the Theme generator
   overlay in the Console applet directory (same batch).
3. [ ] oob-po: shape the theme-pack format issue; the generator v0
   applet issue; the three sample packs (as a single shape-and-ship
   issue). Include the `slides/` subdirectory shape per decision 1.
4. [ ] oob-expert: research pass to name the default
   `backend::external` target, to confirm UAE licensing shape for
   the future Podman image, and to name the Amiga-era aesthetic
   ship list (palette profile + period fonts with licensing
   shape — see "To revisit" item on the aesthetic end-goal).
5. [ ] oob-dev-console (follow-up): the generator v0 applet
   (sliders-and-knobs MVP first; aesthetic engine is a later
   revision per decision 3).
6. [ ] oob-po (Downlink repo, when it stands up): shape the Art
   Director applet issue against decision 4's content-type list.
