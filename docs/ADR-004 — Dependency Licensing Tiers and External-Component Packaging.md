# ADR-004 — Dependency Licensing Tiers and External-Component Packaging

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-11-27
- **Deciders:** Marshal (decision); oob-architect (author role)
- **Addresses:** issue #83 (the registered "Oob open-source component
  survey", `/Users/Shared/Oob open-source component survey.md`, dated
  2026-11-26 — referenced by path, not vendored, per AGENTS.md §5 and the
  #83 no-commit rule). Makes the survey's A/B/C tier screen normative and
  decides the packaging/compliance obligations for components Oob ships or
  deploys that are outside GPL-3.0-only.
- **Builds on:** ADR-002 (runtime topology — the process boundaries this
  ADR relies on already exist: `oob-playout` is a separate supervisor
  process, the GNU Radio flowgraph is a host `systemd` service, lab tooling
  and the Console are API clients only); ADR-003 §4 (distribution — what
  Oob ships and never ships). This ADR decides *which licenses may enter
  the compiled Rust binary, which may only be invoked across a process
  boundary, and what obligations attach to each external tool Oob ships or
  deploys*.

## Context

Oob's own outbound license is **GPL-3.0-only**, settled in-tree and
consistent: the root `LICENSE` file carries the full GNU GPL v3 text (674
lines, the FSF canonical text), and `[workspace.package]
license = "GPL-3.0-only"` in the root `Cargo.toml` is inherited by every
crate via `license.workspace = true`; `README.md` points to the `LICENSE`
file. Because Oob's outbound terms are fully materialized in-tree, the
A/B/C tier obligations below are unblocked on that condition.

The 2026-11-26 component survey screened the open-source components Oob's
workstreams touch (TS mux, MPEG-2 video/audio, playout, DSM-CC/carousels,
SDR/RF, admin/scheduling, EAS, DOCSIS, CPU32/68K emulation, MoCA) and
sorted each into three tiers. Many of the most useful components —
FFmpeg (LGPL-2.1-or-later), ffplayout and gr-dtv (GPL-3.0-or-later),
OpenCaster, HackRF tooling, `mptsd`, `docsis`, `libdvbcsa`
(GPL-2.0 family) — are **not** licensed GPL-3.0-only. Marshal's direction
(issue #83): "make sure we are doing the proper packaging options for items
that need to be included but are outside GPL 3."

The licensing question is not abstract. Combining GPL and non-GPL code in
one program is governed by whether the result is a single *combined /
derivative* work or a *mere aggregation* of separate works:

- A library linked into the GPL-3.0-only binary — static link, dynamic
  link, C FFI, a Rust `-sys` binding, or loading the library into the Rust
  process — forms **one combined work**, which must then be distributable
  under GPL-3.0-only. An incompatible license (notably **GPL-2.0-only**,
  which has no "or later" clause) makes that combination **undistributable**.
- An independent executable that Oob merely *invokes* across a process,
  CLI, pipe, or socket boundary, with its own license, data, and address
  space, is **mere aggregation**: each program keeps its own license, and
  Oob's GPL-3.0-only terms do not reach into the external tool (nor the
  tool's terms into Oob).

Forces at play:

- **Faithful reproduction needs these tools.** FFmpeg does the MPEG-2
  encode; gr-dtv + HackRF tooling drive the J.83B bench path; OpenCaster
  and TSDuck author and inspect carousels. Excluding every copyleft tool
  would gut the pipeline.
- **Oob must stay cleanly GPL-3.0-only and redistributable.** The
  compiled binary cannot absorb a license it cannot satisfy.
- **A subprocess boundary is necessary but not sufficient.** The survey is
  explicit: aggregation keeps the licenses separate, but it does **not**
  discharge *redistribution* obligations — a GPL/LGPL executable Oob
  bundles or ships still carries notice and corresponding-source duties.
- **ADR-003 already decided what Oob ships.** Oob ships code, docs, and
  self-authored sample content; it never ships firmware, keys, or
  broadcaster content. External tools are the operator's own install. This
  ADR must reconcile the packaging rules with that boundary, not reopen it.
- **cargo-deny already enforces the in-process half.** `deny.toml`'s
  license allow-list admits only permissive licenses plus Oob's own
  GPL-3.0 family, so a copyleft Rust crate entering the dependency graph
  already fails CI. The decision is whether to state that as policy and
  whether to tighten it further.

## Decision

### 1. Three license tiers, made normative

The survey's A/B/C screen is adopted as binding project policy. Every
third-party component Oob depends on, ships, or deploys is classified:

| Tier | Licenses | Integration rule |
| --- | --- | --- |
| **A — permissive** | MIT, Apache-2.0, BSD-2/3-Clause, ISC, Zlib, MPL-2.0, Unicode-3.0, CC0-1.0 | **In-process allowed.** May be a compiled Rust dependency, adapted, or statically linked into the GPL-3.0-only binary. Capture the notice/attribution the license requires. |
| **B — copyleft / LGPL / GPL** | LGPL-2.1/3.0, GPL-2.0, GPL-3.0 (third-party), and their `-or-later` forms | **External process / executable ONLY.** Never static-linked, dynamic-linked, FFI-bound, `-sys`-wrapped, or loaded into the GPL-3.0-only Rust binary. Invoked across a process/CLI/socket boundary as a separate program (mere aggregation). Packaging obligations in §2 apply. |
| **C — reference-only / AVOID** | AGPL (9eye, LibreTime, OBServer, SDR-CMTS); otherwise-permissive-but-unlisted licenses (SoapySDR, BSL-1.0, was listed here: see the amendment below); unverified/incompatible (`tstools` MPL-1.1, `dsmcc-mhp-tools`); and the barred ecosystems below | **Excluded from the product.** May be read as reference where the survey allows, never adopted as code or shipped. **Card-sharing, subscriber-authorization-injection, and payware-bypass ecosystems are barred entirely — not even as references** (survey; AGENTS.md §11). |

**Amendment — SoapySDR (Marshal, 2026-11-28, PR #91).** "Let's keep
SoapySDR to keep things plug and play, it's a 'bring what you have' kind
of project." SoapySDR (BSL-1.0) and its device modules leave Tier C. They
take **Tier B's integration rule**: used only inside the GNU Radio
flowgraph process (gr-soapy, in-tree in GNU Radio 3.10), a host service
separate from the GPL-3.0-only Rust binary, which never links, binds or
loads them. Oob does not ship them; a bench installs them as host
packages, and §2's obligations apply to any install step Oob later
documents or deploys.

Tier assignment follows the survey's verdicts. `verified`/`watch`/`adopt`
status in the survey is an adoption-readiness note, not a tier change; a
"watch" Tier-B tool is still Tier-B for integration purposes.

**The aggregation vs derivative line (the rule the tiers encode):** Oob
(GPL-3.0-only) invoking an external tool over a process/CLI/socket boundary
is **mere aggregation** — each program keeps its own license. In-process
linking of a non-GPL-3-compatible library would create a **combined work**
and is **forbidden**. This is why Tier B is "external process only": it is
the boundary that keeps the aggregation clean. ADR-002's topology already
puts every heavyweight media/RF tool on the far side of such a boundary
(`oob-playout` supervisor process; the flowgraph `systemd` service), so
this rule confirms the existing architecture rather than reshaping it.

**First-party artifacts with a separate license.** The A/B/C tiers classify third-party components, not Oob-authored firmware. A first-party artifact under a separate license is not labelled Tier B or C. Keep it separate from Oob executables where the licenses are incompatible, distribute the corresponding source and license material required by its own license, and apply the packaging duties in this section to any external builder/tool image shipped with it.

### 2. Packaging and compliance for shipped/deployed non-GPL-3 components

This is the core of the ADR. For **every** Tier-B external tool that Oob
**ships, bundles, or deploys** (a pinned Podman image, a documented install
step, a container Oob orchestrates), the following obligations are
concrete and mandatory:

1. **Separate executable across a process boundary.** The tool runs as its
   own process/container — FFmpeg behind `ffmpeg`/`ffprobe`; gr-dtv in the
   flowgraph `systemd` service; OpenCaster, `docsis`, dvbsnoop, `mptsd`,
   MAME, etc. as standalone CLIs. **No** in-process linkage of any kind
   (static, dynamic, FFI, `-sys`, library load). This keeps the
   combination a mere aggregation.

2. **Pin the exact build by digest.** Per AGENTS.md §10 (Podman images
   pinned by digest) and ADR-002's deployment split, every shipped/deployed
   external tool is referenced by an immutable digest, not a floating tag.
   The pinned digest identifies precisely which build's obligations are
   being discharged.

3. **Capture license text + NOTICE.** For each shipped/deployed external
   tool, store its license text and any upstream NOTICE/attribution file
   alongside the deployment manifest (a `licenses/` or `third-party/`
   directory in the deploy artifact, referenced from the install docs). The
   survey's per-file caveats are honored: where a project mixes licenses
   (MJPEG Tools' GPLv2 `COPYING` plus the MPEG Software Simulation Group
   notice; Aften's Xiph BSD files; MAME's many BSD-3-Clause files), the
   notice of the **build actually shipped** is captured, not a generic
   top-level label.

4. **Provide the corresponding-source offer where the license requires it.**
   GPL-2.0/3.0 and LGPL carry a corresponding-source obligation to anyone
   who receives the binary. Because Oob **does not ship these binaries**
   (§3 below — the operator installs them from upstream under the tool's
   own license), Oob's duty is to **name the exact upstream source and
   pinned build** (repository URL + version/commit/digest) in the deploy
   documentation, so the corresponding source is unambiguously locatable.
   **If a future deployment artifact ever does bundle a Tier-B binary**
   (e.g. a convenience image), that artifact must carry the written
   corresponding-source offer (or the source itself) for the exact build —
   this is a release-engineering gate on any such artifact, flagged to
   Marshal as an open question (Consequences).

5. **LGPL tools preserve the user's relink right.** For LGPL components
   (FFmpeg's default build, TwoLAME, GStreamer core, MLT), either keep them
   as **external executables** (the default — FFmpeg is invoked as a CLI,
   never bound as `libav*`), or, if a shared library is ever used, keep it
   **dynamically linked and replaceable** so the user can substitute their
   own build (LGPL §6). **Never static-link an LGPL library into the
   GPL-3.0-only binary** in a way that defeats the relink right. In
   practice Oob's rule is the stronger one: LGPL media libraries are
   reached only through their CLI front-ends, so no linkage question
   arises.

6. **GPL-2.0-only is incompatible even across a link — external process is
   the only lawful integration.** `mptsd` (GPL-2.0-only in its inspected
   entry point) and `libdvbcsa` (GPL-2.0-or-later in release source) sit in
   the GPL-2 family. **GPL-2.0-only cannot be combined with Oob's
   GPL-3.0-only by any linking**, because neither license permits
   relicensing to the other. The external-process boundary is therefore not
   a convenience but the **only** lawful way to use them at all:
   - `mptsd` — Tier B, external comparison mux only; never linked.
   - **`libdvbcsa` — Tier C, reference-only: no link, no vendor, no port,
     no copy of code, tables, or fixtures** (survey; AGENTS.md §2 discovery
     order and §5 secrets tier reinforce that DCII CA work is
     capture-and-spec-driven, not borrowed). This bars even the "external
     process" use that other Tier-B tools get. Card-sharing and
     payware-bypass ecosystems around it are barred entirely (§1 Tier C).

### 3. Reconciliation with ADR-003 §4 distribution

ADR-003 §4, as amended by the 2026-12-09 ADR-003 addendum, governs distribution: Oob ships its first-party homebrew DCT2000 firmware under GPL-2.0-only (ADR-010) and does not ship third-party firmware or third-party executables:

- **Oob ships** code, docs, self-authored sample content, and the first-party homebrew DCT2000 reference firmware under GPL-2.0-only (ADR-010), as well as firmware import tooling for users' own boxes. **It does not ship third-party executables or firmware, key material, factory firmware, or broadcaster content.**
- **External Tier-B tools are the operator's own install**, obtained by the
  operator from upstream under each tool's own license. Oob provides the
  **pinned reference** (digest, upstream URL, version) and the deploy
  manifest that wires them in; it does not redistribute their binaries by
  default. This is what keeps Oob's own distribution cleanly GPL-3.0-only
  and free of other projects' redistribution obligations.
- **Community packs** carry only self-authored config/templates/themes
  (message templates, lineups, guide themes, brand skins), per ADR-003 §4.
  **A pack never contains a third-party executable, firmware, key material,
  or box-identifying data** — the exporter already strips/refuses those.
  This ADR adds no exception: packs are content, not tooling.
- The result: Oob's GPL-3.0-only application remains distinct from the first-party GPL-2.0-only DCT2000 firmware artifact. The firmware is not assigned an A/B/C tier (those classify third-party components), is never linked into Oob, and is distributed with its own source and license terms. Tier-B third-party tools remain operator-sourced upstream installs across the aggregation boundary.

### 4. cargo-deny alignment (policy stated; implementation deferred)

`deny.toml`'s current `[licenses].allow` set is:
`Apache-2.0, BSD-2-Clause, BSD-3-Clause, CC0-1.0, GPL-3.0-only,
GPL-3.0-or-later, ISC, MIT, MPL-2.0, Unicode-3.0, Zlib`.

- **Already aligned.** The in-process Rust dependency graph that cargo-deny
  governs permits only permissive licenses plus Oob's own GPL-3.0 family.
  LGPL, GPL-2.0-only/or-later, and AGPL are **not** admitted, so Tier B's
  "never linked into the Rust process" is **already enforced for Rust
  crates** — a copyleft crate entering the graph fails the `cargo-deny` CI
  job today.
- **Scope limit.** cargo-deny governs only the compiled Rust dependency
  graph. Tier-B *external executables* (FFmpeg, ffplayout, gr-dtv,
  OpenCaster, HackRF tooling) live outside that graph; their obligations
  are the §2 packaging/distribution concern, not a cargo-deny concern.
- **Decision — keep GPL-3.0 in the crate allow-list, bar third-party
  copyleft (unchanged today; a follow-up PR documents it).** Oob's own
  crates are GPL-3.0-only and must remain admissible, so `GPL-3.0-only`
  (and `GPL-3.0-or-later`, harmless and compatible) stay in the allow-list.
  The allow-list already bars third-party copyleft by omission of LGPL/
  GPL-2/AGPL. A later cargo-deny PR (oob-dev-core / ops) should **(a)**
  record the A/B/C → `deny.toml` mapping as a commented policy block, and
  **(b)** may optionally add a `[licenses.exceptions]`-style guard so that
  only Oob's **own** crates may carry the GPL-3.0 licenses while any
  *external* crate is held to permissive-only — closing the theoretical gap
  where a third-party `GPL-3.0-or-later` crate would currently pass. The
  option is retained for a future decision; Marshal dispositioned
  question 1 on 2026-12-12 as **no additional tightening past the A/B/C
  tiers** ("No strict licensing but follow the rules"), so the clause is
  not elected today.
- **CI-check rule.** If that cargo-deny PR introduces a **new** CI check
  (e.g. a dedicated license-policy job distinct from the existing
  `cargo-deny`), it is added to the AGENTS.md §6 rule-6 required-checks
  list **in the same PR that introduces it** — never before (a required
  check that never reports blocks every merge).

## Options Considered

### Option A — Normative A/B/C tiers + external-process packaging for Tier B (SELECTED)

**Pros:** keeps Oob cleanly GPL-3.0-only and redistributable; lets the
pipeline use the best-in-class tools (FFmpeg, gr-dtv, OpenCaster) lawfully;
rides the process boundaries ADR-002 already drew; the in-process half is
already enforced by cargo-deny. Each obligation (digest pin, notice
capture, source reference) is concrete and auditable.

**Cons:** per-tool notice/source capture is ongoing release-engineering
work; the "operator installs it themselves" model asks more of the user
than a bundled image would; a future convenience image that bundles Tier-B
binaries would reopen the corresponding-source duty.

### Option B — Bundle Tier-B tools as pinned images Oob ships

**Pros:** one-command install; the operator gets a working plant without
sourcing FFmpeg/gr-dtv/OpenCaster themselves.

**Cons:** Oob would then **redistribute** GPL/LGPL binaries and inherit
their full corresponding-source and notice obligations for every shipped
build; it also cuts against ADR-003 §4 ("Oob never ships third-party
executables"). Rejected as the default; may return as an **optional,
fully-compliant** convenience artifact only if Marshal wants it, with the
source offer attached (Consequences open question).

### Option C — Permissive-only; exclude all copyleft tools

**Pros:** no copyleft obligations anywhere; the simplest compliance story.

**Cons:** removes FFmpeg, gr-dtv, ffplayout, OpenCaster, HackRF tooling —
the survey found no permissive replacements of comparable maturity for the
MPEG-2 encode, the J.83B transmit path, or carousel authoring. Guts the
reproduction. Rejected.

## Consequences

**Easier:**

- A single, auditable rule for every dependency: Tier A links, Tier B is a
  separate process, Tier C is reference-only or barred.
- Compliance obligations are explicit and per-tool, not folklore.
- The in-process half is machine-enforced (cargo-deny), so the risk
  concentrates on external-tool packaging, which §2 makes a checklist.

**Harder:**

- Release engineering must maintain the license-text/NOTICE capture and the
  pinned-source references for each shipped/deployed external tool, and keep
  them current with each digest bump.

**Dispositioned open questions (Marshal, 2026-12-11; question 1 amended 2026-12-12):**

1. **cargo-deny tightening — no additional tightening past the A/B/C
   tiers (Marshal, 2026-12-12).** Marshal's answer, verbatim: "No strict
   licensing but follow the rules." The A/B/C tiers made normative in §1
   and the existing `deny.toml` allow-list stand. No own-crates-only
   `GPL-3.0-only` guard is elected; no third-party permissive-only
   restriction past the allow-list is added. `GPL-3.0-or-later` stays in
   the plain allow-list for any crate, as the ADR text already records.
   The optional `[licenses.exceptions]`-style guard remains available for
   a future decision (see the decision bullet in §1), but is not part of
   the follow-up cargo-deny policy PR. oob-po shapes that PR's issue as
   the A/B/C mapping block only.
2. **Optional bundled convenience image — stay operator-sourced.** Oob
   continues to ship no bundled Tier-B convenience images by default. The §2
   release-engineering gate for any future bundled artifact stays as
   written. (Note: the Chromium-bundled-Podman image in ADR-013 ruling 20 is
   a specific Prevue-backend component carve-out; see ADR-013's Chromium
   compliance section.)

(Oob's own outbound license is already settled in-tree — root `LICENSE`
GPL-3.0 text + workspace `Cargo.toml` — so no license-text gap blocks the
§2 obligations.)

## Action Items

1. [x] Marshal accepted this ADR on 2026-12-11.
2. [ ] oob-dev-core / ops: cargo-deny policy PR — record the A/B/C →
   `deny.toml` mapping as a commented policy block (per dispositioned
   question 1 as amended 2026-12-12: no additional own-crates-only or
   third-party-permissive-only tightening). The stated `GPL-3.0-or-later`
   policy is retained. Any new CI check joins AGENTS.md §6 rule 6's
   required list in the same PR.
3. [ ] ops: for each shipped/deployed Tier-B tool, the deploy manifest
   captures license text + NOTICE and the pinned upstream source reference
   (URL + version/digest), per §2, when that tool is first wired in.
4. [ ] oob-po: adoption stories for the per-tool license-capture checklist
   and the cargo-deny policy block.
