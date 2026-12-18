# ADR-010 — DCT2000 Reference Firmware and Build Pipeline

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role);
  oob-dev-core (consulted on the build orchestrator; AGENTS.md §14
  step 3)
- **Addresses:** Marshal's homebrew-firmware ruling of 2026-12-09:
  ship a homebrew cleanroom DCT2000 reference firmware, GPL-2.0-only
  (differs from Oob main), with an operator-primary + dev-secondary
  path, firmware-prefs/firmware-revision model in `oob-dac`, CDL as
  the primary delivery and TL866/BDM as bootstrap/recovery.
- **Builds on:** AGENTS.md §4 (crate layout), §5 (distribution;
  firmware custody; three layers of change), §7 (destructive ops and
  sacrificial-unit discipline), §10 (toolchain pin), ADR-003 (F6-10
  policy, revisions, journal), ADR-004 (dependency licensing tiers),
  ADR-007 (clear-tier scope; no CA; no signature check), ADR-009 (same
  binary runs on virtual m68k).
- **Does not decide:** firmware feature-set beyond the first release
  minimum; final splash bitmap format (hardware-constrained; validated
  at first bench).

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- Ship a **homebrew cleanroom reference firmware** by default. DCT2000
  only for now. Authored from datasheets, published patents, and
  air-reverse-engineered protocol knowledge. Never from Motorola source
  or decompiled artefact.
- **License:** GPL-2.0-only. Differs from Oob main's GPL-3.0-only;
  deliberate, to match the kernel/m68k embedded era's licensing. A
  separate artefact with no linking into GPL-3-only Rust code — the
  firmware is cross-compiled m68k, loaded by `oob-cdl` as bytes and
  flashed by TL866/BDM; the two licenses never share an executable
  (ADR-004 tier reasoning).
- **Placement:** in-tree at `firmware/dct2000/` (per Marshal's ruling
  19).
- **Toolchain:** §10 grows an m68k cross-toolchain pin; bundle the
  toolchain in a Podman image for the hobbyist UX.
- **Operator path is primary.** Ship source + build instructions (dev
  path) **and** Oob-compiled custom-themed images (operator path).
- Two tables in `oob-dac`: `firmware_prefs` (design intent) and
  `firmware_revision` (built artefact), with CRUD on both; regen =
  rebuild against a prefs row; portable prefs file export/import.
- Delivery: CDL from the plant (primary for all boxes — real +
  virtual); external flasher via TL866/BDM (bootstrap for blank/dead
  DCT2000s and recovery). `oob-fwbuild` produces **two outputs per
  revision** (CDL image + bootstrap image) plus a generated
  minipro/BDM flasher script.
- Same binary runs on real DCT and `oob-emu-m68k`.
- D0 / F3-3 tightens: first flash on a DCT2000 is the sacrificial-unit
  flash with a verified restore route to factory firmware.
- Theming scope at compile time (hardware-constrained monochrome
  overlay on NTSC): boot splash bitmap, operator-name string, help
  text, 2–3 OSD tones, callsign-slot binding, bundled VueGuide+
  variant. Not a design surface; a themed `config.toml`-ish baked at
  compile.
- **Firmware versioning: semver (v0.1.0, v0.2.0, ...)** (Marshal's
  ruling 18). Not a build-counter+date+hash scheme.
- Label **`sacrificial-unit-verified`** attaches at G4 on any
  firmware-subtree or physical-DCT2000 card (Marshal's ruling 8).

## Context

The committed scope under ADR-007 is clear-tier. Running factory DCT2000
firmware with no CA is not a feasible operating mode (the fleet expects
CA interactions it will not get), and factory firmware is also not
distributable by us. The remedy is to ship a homebrew cleanroom
reference firmware that the plant can operate: boots, hunts, honours
VCM, tunes clear channels, receives CDL, renders VueGuide+ consumer
side, runs the on-screen diagnostic surface, plays MP2/AC-3 audio and
MP@ML 480i video, all without any CA state.

Forces:

- **Legal cleanroom discipline.** Firmware is authored from datasheets,
  published patents, and air-reverse-engineered protocol knowledge.
  Never from Motorola source, never from decompiled artefact. ADR-001
  §4's discovery order applies.
- **Hobbyist UX.** The labber must go from "cloned the repo" to
  "flashed a box" without being a C/asm dev. Pre-built operator-themed
  images are the primary path.
- **Dev path.** An ambitious labber must be able to rebuild and tweak
  the firmware.
- **D0 / F3-3 tightening.** The first flash on a DCT2000 is the
  sacrificial-unit flash with a verified restore route.
- **Unified test surface.** The same binary runs on the real DCT2000
  and `oob-emu-m68k` (ADR-009 D6).
- **Workstream W11 firmware-subtree** (Marshal's ruling 1); WIP cap one
  in flight (ruling 7).

## Decision

1. **Ship a homebrew cleanroom reference firmware by default.** DCT2000
   only for now. **License GPL-2.0-only**, deliberately different from
   Oob main's GPL-3.0-only to match the kernel/m68k embedded era.
   Because the firmware is a separate first-party artefact — a cross-compiled m68k binary that runs on the DCT2000, is delivered as opaque bytes, and is never linked into Oob's Rust executable — it is outside ADR-004's A/B/C tiers, which classify third-party components. Keep the GPL-2.0-only firmware source and license together in `firmware/dct2000/`; apply ADR-004 §2 packaging duties to the separately shipped builder/tool image and include the firmware's corresponding source and license materials with firmware distribution.

2. **Toolchain pin (§10 grows).**

   - `m68k-elf-gcc` cross-toolchain pinned to a specific version
     recorded in `firmware/dct2000/toolchain.txt`, also baked into a
     Podman image `oob/fwbuild:<pinned-sha>` published alongside release
     tags for the hobbyist path.
   - `minipro` for the TL866 route (external flasher); pinned.
   - `bdm-tool` or equivalent for the 68k BDM route; pinned.
   - Labbers who do not want to install the cross-toolchain run
     `oob-fwbuild` in the Podman image.
   - AGENTS.md §10 adds the m68k cross-toolchain pin line in the same
     batch.

3. **Firmware-prefs model: two tables in `oob-dac`.**

   - **`firmware_prefs`** — design intent. Columns:
     `prefs_id`, `brand_slot_ref` (FK to brand-skin slot),
     `operator_name_string`, `help_text_block`,
     `splash_bitmap_ref` (FK to asset), `palette_ref` (FK to theme
     pack, ADR-013), `feature_flags`, `vueguide_variant`,
     `source_sha_pin` (optional; "latest" = HEAD of `firmware/dct2000/`
     at build time), `prevue_callsign_slot_binding` (optional; may be
     empty per ADR-006 D9), `created_at`,
     `revision_of_prefs_id` (nullable; prefs are versioned too).
   - **`firmware_revision`** — built artefact. Columns:
     `revision_id`, `prefs_id` (the prefs row used),
     `source_sha` (the actual firmware subtree SHA built),
     `hash` (SHA-256 of the output binary),
     `semver` (e.g. `v0.1.0`; see decision 7),
     `cdl_image_path`, `bootstrap_image_path`, `flasher_script_path`,
     `target` (= `dct2000` for now), `built_at`, `builder_version`.
   - CRUD on both. Prefs rows are editable. Revisions are append-only;
     "delete" means archive (soft-delete + audit); F6-10 policy applies.
   - **Regenerate** = re-run `oob-fwbuild` against a prefs row → new
     revision. If the source subtree has advanced and the prefs had
     `source_sha_pin = 'latest'`, the new revision picks up the
     advance; if pinned, it rebuilds at the pinned SHA.
   - **Portable prefs file**: prefs rows export to `prefs.toml` and
     import back with validation. Shared between installs.

4. **Delivery paths.**

   - **CDL from the plant (primary).** The CDL image is the artefact
     `oob-cdl`'s campaign uploads to the carousel. All boxes — real
     DCT2000s and `oob-emu-m68k` virtual boxes — receive firmware this
     way in normal operation. ADR-007 makes CDL clear: no signature
     check, no FPK dance.
   - **External flasher (bootstrap).** For blank/dead DCT2000s and
     recovery: TL866 or 68k BDM. `oob-fwbuild` produces a bootstrap
     image and a generated minipro/BDM script per revision; the labber
     runs the script against the pulled EPROM/EEPROM. The script is
     reviewed by the labber before run (it manipulates flash chip
     contents).
   - **Two outputs per revision:** CDL image and bootstrap image. Both
     derive from the same firmware binary; packaging differs (CDL
     carousel wrapper vs raw flashable).

5. **D0 / F3-3 tightening.** The first flash on a DCT2000 is the
   sacrificial-unit flash with a verified restore route to factory
   firmware (the private-storage factory dump; AGENTS.md §5 secrets
   tier). This is a destructive op; AGENTS.md §7 applies (typed
   confirmation from Marshal, sacrificial-unit discipline, two restore
   routes — TL866 + 68k BDM). Once the sacrificial box survives a full
   cycle (flash homebrew → operate on plant → restore factory → operate
   again), the gate opens to flashing other fleet boxes. The
   **`sacrificial-unit-verified` label** attaches at G4 on any
   firmware-subtree or physical-DCT2000 card (Marshal's ruling 8); the
   board rule lives in the board README addendum under ADR-011 or in a
   separate scrum change — not in this ADR.

6. **Clear tier, no CA, no signature check.** The homebrew firmware
   does not implement CA. CDL images for it carry no signature check,
   per ADR-007 D6.

7. **Firmware versioning: semver.** Revisions carry a `semver` string
   (`v0.1.0`, `v0.2.0`, ...) recorded in `firmware_revision.semver`.
   The project maintains the semver on the subtree: a breaking change
   to the DCT2000 I/O harness contract (ADR-009 D6) requires a major
   bump; a backwards-compatible feature add is a minor bump; a bugfix
   is a patch bump. The `source_sha` column still records the exact
   build input (for reproducibility); the `semver` column is the
   human-facing version. No build-counter + date + hash scheme (simpler,
   per ruling 18).

8. **Same binary on real and virtual.** The m68k harness in
   `oob-emu-m68k` (ADR-009 D6) accepts the same `.bin` the TL866 route
   writes. CI builds the firmware and runs it on the virtual box as
   part of every PR touching `firmware/` or `oob-emu-m68k`.

9. **Theming is compile-time baked.** DCT2000 hardware is monochrome
   overlay on NTSC; live theming on the box is not architecturally
   feasible. The firmware-prefs row drives compile-time baking of:
   boot splash bitmap, operator-name string, help text, 2–3 OSD tones
   (bitmap selection), callsign-slot string for the Prevue strip
   (may be empty, per ADR-006 D9 and ADR-011 D5), which VueGuide+
   variant is bundled. The homebrew firmware has **no runtime theming
   engine**. Theming is an operator-controlled compile input, not a
   design surface on the box. This keeps the box's TCB small and
   period-authentic.

10. **`oob-fwbuild` crate.** New `crates/oob-fwbuild/` host for the
    build orchestrator. Takes `prefs_id` + `source_sha_pin`, invokes
    the cross-toolchain (via local binary or the Podman image),
    produces the two artefacts + the flasher script, inserts a
    `firmware_revision` row. Called by `oob-dac` on operator request.
    Subject to F6-10 for destructive sub-steps (e.g., archiving a
    revision).

11. **Custody rule (§5 reaffirmed).** Factory DCT2000 firmware stays in
    private storage outside the public repo per §5. The homebrew
    reference is public GPL-2.0-only. The two never mix: the homebrew
    is built from cleanroom knowledge only, and the restore route uses
    the private-storage dump out-of-repo.

## Consequences

- `firmware/dct2000/` subtree is created with its own `LICENSE`
  (GPL-2.0-only), `README` and `toolchain.txt`; its own CI job builds
  and runs against `oob-emu-m68k` on every PR that touches it. The
  subtree is empty at this ADR's merge — Marshal's ruling (cover
  message, "Do NOT touch the firmware subtree yet") stands; this ADR
  decides the shape and gate the subsystem must pass to grow, not the
  initial content.
- `oob-fwbuild` CI compiles against the pinned Podman image on every
  PR touching firmware or build infrastructure.
- Operator path: open Oob Console → Firmware prefs applet → pick prefs
  → "Regenerate" → "Start CDL campaign" → boxes update.
- Dev path: open repo → edit `firmware/dct2000/` → `oob-fwbuild
  --prefs <id>` → run on `oob-emu-m68k` → commit → PR.
- F3-3 becomes concrete: the first entry in `docs/runbook/` for D0
  names the TL866 and BDM routes and the sacrificial-unit discipline.
- `oob-dac`'s policy layer applies to firmware operations: "archive
  revision" and "start CDL campaign" are destructive and require
  owner-role + confirmation token (F6-10 reaffirmed).
- The AGENTS.md §4 layout grows the `firmware/dct2000/` subtree and
  the `oob-fwbuild` crate; §10 grows the m68k cross-toolchain pin.
- AGENTS.md §5 distribution scope statement updates to name the
  homebrew firmware as a shipped artefact under GPL-2.0-only (a
  deliberate license split from Oob main's GPL-3-only; see ADR-003
  addendum in this batch and ADR-004 tier reasoning).

## Options considered

### Option A — Homebrew cleanroom firmware with CDL primary + TL866/BDM bootstrap (SELECTED)

**Pros:** honest clear-tier reproduction; hobbyist-first UX;
sacrificial-unit discipline preserved; unified test surface with
`oob-emu-m68k`.

**Cons:** nontrivial cross-compile toolchain; new crate; new
sub-tree with its own license; CI matrix grows.

### Option B — Ship no firmware; require labber to bring their own

Rejected: closes the zero-barrier path (ADR-009 context); forecloses
the Operator-path-primary ruling; the plant has no workable default
tenant.

### Option C — Use factory firmware with scrambling scaffolded out

Rejected: factory firmware is not distributable; even if it were,
scaffolding out scrambling inside factory code violates cleanroom
discipline.

## To revisit

- Splash bitmap format once the first real splash is tested on the
  bench (proposed: 1-bit packed with the OSD palette).
- The number of VueGuide+ variants bundled in first release (proposed:
  one).
- First-release firmware feature-set beyond the agreed minimum (boot +
  hunt + lineup tune + CDL receive + MP@ML 480i decode + MP2/AC-3 audio
  + minimal OSD + d 02/d 15 diagnostic).

## Action items

1. [x] Marshal accepted this ADR on 2026-12-11.
2. [ ] oob-architect: ADR-003 addendum names the `firmware_prefs` and
   `firmware_revision` Layer-1 rows; the §4 directory grows
   `firmware/dct2000/`; AGENTS.md §10 grows the m68k cross-toolchain
   pin line (same batch).
3. [ ] oob-po: shape the `oob-fwbuild` crate skeleton issue (W11) under
   the WIP cap (ruling 7).
4. [ ] oob-scrum: the **`sacrificial-unit-verified`** label is created
   and attached at G4 on any firmware-subtree or physical-DCT2000 card
   (ruling 8); board README update outside this ADR.

## Addendum — 2026-12-12 (Marshal, orchestrator session 2026-12-12)

### VueGuide+ Studio → `firmware_prefs` hand-off

Marshal's 2026-12-12 orchestrator-session ruling on D4 records how
**VueGuide+ Studio** (one of the five primary journeys after the
ADR-005 2026-12-12 addendum) hands off to the **Firmware Prefs**
primary journey. The ruling is deliberately light: an explicit
operator action, three named fields, no auto-rebuild.

- **Hand-off shape — "Apply to firmware" button.** VueGuide+ Studio
  gains an explicit **"Apply to firmware"** button that writes the
  named fields below to `firmware_prefs`. **There are no implicit
  writes.** Editing a listing, changing a theme preview, saving a
  Studio draft or publishing guide data does not modify
  `firmware_prefs` on its own.
- **Fields that land in `firmware_prefs`.** Three fields only, all
  drawn from the existing columns in Decision 3:
  - the chosen **theme-pack reference** (writes
    `firmware_prefs.palette_ref`, and `firmware_prefs.splash_bitmap_ref`
    where the theme pack carries an on-box splash);
  - the **boot-time guide-shape** — i.e., the bundled VueGuide+
    variant and its channel-list hint (writes
    `firmware_prefs.vueguide_variant`);
  - the **operator-name string** (writes
    `firmware_prefs.operator_name_string`).
- **Fields that do NOT land in `firmware_prefs`.** **Listings
  themselves are not firmware preferences.** Listings continue to
  flow through the listings consumer path landed by issue #123,
  writing to its own `oob-dac` tables and feeding the carousel at
  runtime. Compile-time baking (Decision 9) still governs the three
  fields above; listings remain runtime-fetched from the carousel by
  the box.
- **Regenerate trigger is operator-explicit.** Prefs changes do
  **not** auto-rebuild firmware. Regeneration is triggered by the
  **operator-explicit `regenerate` verb** on the Firmware Prefs
  applet (issue #148), calling the `oob-fwbuild` orchestrator from
  Decision 10. The full sequence is unchanged:
  Studio "Apply to firmware" → `firmware_prefs` row updated → operator
  opens Firmware Prefs → `regenerate` → new `firmware_revision` →
  CDL campaign.
- **F6-4 (one write path per repo).** `oob-dac` owns `firmware_prefs`;
  Studio's "Apply to firmware" button writes **through the F6-10
  policy layer** (issue #23) like every other Console edit —
  owner-role, confirmation token for destructive operations, dry-run
  default, audit log. Direct writes to `firmware_prefs` from any
  other crate or process remain a drift finding.
- **No schema change.** Decision 3 already carries
  `firmware_prefs.palette_ref`, `firmware_prefs.splash_bitmap_ref`,
  `firmware_prefs.vueguide_variant` and
  `firmware_prefs.operator_name_string`. This hand-off writes to
  existing columns; no migration lands with this addendum.

Rationale: Marshal's 2026-12-12 directive houses VueGuide+ Studio as
one of five primary journeys. Studio authors the guide; Firmware
Prefs projects three of those authored fields into the box firmware
build. Keeping the hand-off explicit (named button, named fields,
named regenerate verb) preserves ADR-010 Decision 9's **operator-
controlled compile input** stance — theming is not a design surface
on the box, and it is not an implicit side effect of a guide edit
either.
