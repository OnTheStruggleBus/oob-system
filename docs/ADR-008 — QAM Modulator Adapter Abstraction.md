# ADR-008 — QAM Modulator Adapter Abstraction

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role);
  oob-dev-rf (consulted, per AGENTS.md §14 step 3 — PR review is oob-qa
  and oob-architect only)
- **Addresses:** Marshal's modulator-plurality ruling of 2026-12-09:
  make the QAM modulator a first-class abstraction with two first-class
  Oob-shipped backends (SEM and GNU Radio software QAM) and a
  second-class community/contrib pattern for the rest.
- **Builds on:** ADR-002 (clock master, deployment split), ADR-006
  (program feed from Downlink; D5 codec-pin enforcement); AGENTS.md §4
  (crate layout), §7 (closed plant), §8 (J.83 Annex B, lineup ≤860 MHz,
  STD vs HRC), §10 (SDR TX supported set; r4 F4-1 supersession recorded
  in §0); r4 F4-7 (host-net/macvlan for playout multicast — see
  decision 5 for its scope).
- **Does not decide:** which specific SEM firmware the lab bench targets
  first; which SDR from the §10 supported set is the primary
  software-QAM transmitter (that is the G0.5 bench call per §10 / the
  F4-1 supersession).

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- **First-class, Oob-shipped, CI-tested:** SEM (GI/Motorola) and GNU
  Radio software QAM via the §10 SDR TX supported set (ADALM-Pluto,
  HackRF One clone, LibreSDR).
- **Second-class, community/contrib pattern:** ZeeVee, Blonder-Tongue,
  Pico Digital, VeCOAX, Thor, Harmonic.
- The trait expresses `input_kind: TsOverIp | Hdmi`, a capability set
  (Annex B mode, CA support, frequency range, ...), and
  backend-specific config.
- HDMI-input adapters re-encode internally; the codec pin is enforced
  **upstream** at `oob-playout`'s emitter, not inside the HDMI-input
  modulator.
- `oob-playout` is the adapter host. r4 F4-7's host-net/macvlan stays
  for SEM-style IP-TS adapters.

## Context

The original scope assumed one modulator path: GI/Motorola SEM over
GigE. Real labber kits are more varied. Marshal has made the modulator a
first-class abstraction: ship two backends, present a trait for
community backends, and let each labber pick what sits in the plant.

Forces:

- **Different physical layers.** IP-TS inputs (SEM, Harmonic, Thor,
  some VeCOAX) vs HDMI inputs (ZeeVee, Blonder-Tongue, Pico Digital,
  other VeCOAX).
- **Different QAM capabilities.** Some backends do Annex B directly;
  some do Annex A and need a flag; some HDMI-input modulators do their
  own MPEG-2 encode internally.
- **Period fidelity.** SEM is the authentic choice. Software QAM via
  GNU Radio + an SDR TX (§10 supported set) is the second first-class
  path because it is self-contained and reproducible without a SEM on
  hand.
- **Codec pinning (§8).** HDMI-input modulators re-encode internally;
  the pin cannot be enforced inside the modulator. The pin is enforced
  upstream at `oob-playout`'s output before the modulator takes input
  (ADR-006 D5).

## Decision

1. **`oob-mod` crate hosts the trait.** The trait expresses, at minimum:

   - `input_kind: TsOverIp | Hdmi`
   - `capability { annex: AnnexA | AnnexB, annex_b_modes: {Mode1, Mode2},
     frequency_range_mhz: RangeInclusive<f64>, ca_support: bool,
     max_bitrate_mbps: f64, std_vs_hrc: {Std, Hrc, Both}, ... }`
   - Lifecycle: `configure(&Config) -> Result<Handle>`,
     `start(handle)`, `stop(handle)`, `status(handle) -> HealthReport`.
   - Backend-specific config lives under a backend-identified struct
     serialized by `oob-dac` and stored in a `modulator_backend_config`
     table (ADR-003 addendum).

2. **Two first-class backends ship in-tree, CI-tested.**

   - **`oob-mod-sem`** — GigE TS input to a GI/Motorola SEM. CI runs the
     configuration serializer round-trip, a trait-shape test, and a
     fake-handle lifecycle exercise. The real integration test requires
     a bench SEM; captures live in `lab/captures/mod-sem/` per
     AGENTS.md §2.
   - **`oob-mod-swqam`** — GNU Radio software QAM driving an SDR TX from
     the §10 supported set. The flowgraph is a sibling of
     `flowgraphs/qpsk_oob_tx.grc` named `flowgraphs/qam_annex_b.grc`.
     CI runs the Python lint and the flowgraph compile check
     (`flowgraphs (python)` and `flowgraphs (gnuradio)` jobs, both in
     the required-check baseline); no radio transmission in CI. Captures
     from the bench live in `lab/captures/mod-swqam/`. Annex B Mode 1
     and Mode 2 are both expressed as capability flags from day one;
     the flowgraph implements Mode 1 at first release and Mode 2 as a
     configuration variant (both small; the second lands with its first
     bench evidence).

3. **Second-class backends live in-tree as a community pattern.** Thin
   crates `oob-mod-zeevee`, `oob-mod-bt`, `oob-mod-pico`,
   `oob-mod-vecoax`, `oob-mod-thor`, `oob-mod-harmonic` implement the
   trait and compile under the workspace. They are feature-gated off by
   default so a fresh clone builds without needing their SDKs. Each
   ships with a per-backend README under `crates/oob-mod-<vendor>/`
   stating:

   - What hardware the adapter was last known to work with (model,
     firmware revision).
   - What the backend owner (community contributor) committed to
     (none, by default).
   - Where captures of successful operation live
     (`lab/captures/mod-<vendor>/`), or that no capture exists yet.

   Adding a new vendor crate in this pattern follows the ordinary
   AGENTS.md §6 PR process; adding a new modulator **type** (e.g., a
   non-QAM downstream) still requires an ADR.

4. **HDMI-input modulators source their input from `oob-playout`'s
   emitter.** `oob-playout` produces a §8-pinned program feed:

   - For `TsOverIp` adapters: UDP/GigE TS carrying elementary streams
     assembled by `oob-mux` into PAT/PMT/SI (ADR-006 D6).
   - For `Hdmi` adapters: HDMI output from a playout host running the
     same `oob-playout` pipeline that renders decoded essence to HDMI.

   Pin enforcement is upstream of the adapter boundary (ADR-006 D5).
   HDMI-input modulators re-encode internally; the trait does not
   constrain that re-encode beyond its output being Annex B QAM in the
   §7/§8 band plan and within the lineup's STD-vs-HRC choice.

5. **`oob-playout` is the adapter host.** It owns the adapter lifecycle,
   the configuration pull from `oob-dac`, the readiness check, and the
   health/status aggregation. It exposes a stable admin-API surface the
   Console drives. **r4 F4-7's host-net/macvlan requirement is scoped to
   SEM-style IP-TS adapters** (the ones with multicast ingress on the
   SEM side). HDMI adapters do not need it; `oob-dac` records
   per-backend networking requirements and `oob-playout` uses the right
   container profile.

6. **Clock master per ADR-002 and ADR-006.**

   - OOB-stream clock master stays `oob-mux` + the QPSK flowgraph
     (unchanged from ADR-002 D2).
   - Program-feed PCR comes from Downlink (ADR-006 PCR note).
     - The SEM reclocks on its downstream path.
     - `oob-mod-swqam` honours Downlink PCR directly.
     - HDMI-input adapters see §8-pinned essence from `oob-playout` and
       reclock as their hardware does.

7. **Lineup consistency (§8, r4 F4-8).** STD vs HRC stays decided once
   per install and enforced across SEM config, `lineup.yaml` and the
   VCM. For the software-QAM path, `lineup.yaml` carries the carrier
   frequency table used to drive the flowgraph. `oob-dac` validators
   refuse a lineup above 860 MHz on any backend; a backend's
   `capability.frequency_range_mhz` must fully contain the lineup.

   > **Note (2026-12-25), Marshal's ruling.** "Decided once per install" now
   > reads **one plan at a time, chosen per install and changeable later**. In
   > the orchestrator session he said "STD is fine but make sure its
   > selectable, some home labs might have both or add both". He then chose
   > this option: "One plan at a time, switchable whenever you like. Each lab
   > picks STD or HRC and can change later. The headend works out the new
   > frequencies, shows a preview, and can undo the switch."
   >
   > - **Unchanged:** the SEM, the lineup and the VCM must always agree, and a
   >   save that breaks that is refused.
   > - **STD** is the default (Reproduction Plan §8), and it is the plan of
   >   Marshal's own plant.
   > - **Both plans on one cable at the same time** is not part of this. It
   >   stays possible later, and would need its own decision.
   > - **Not built yet.** The design is §2c of the
   >   [design note on #26](https://github.com/OnTheStruggleBus/oob-system/issues/26#issuecomment-7117577452).

## Consequences

- `oob-mux` does not change; its TS-shape output is identical for both
  SEM and software QAM.
- `oob-playout` grows the adapter host; `oob-dac` gains the
  `modulator_backend_config` table and its save-path validators.
- CI gains: `oob-mod-swqam` flowgraph gets a `tsduck analyze` check on
  a captured output and a Python lint on the flowgraph; the SEM path
  gets a config-shape test only.
- Community backends can land without an architect gate if they follow
  the pattern. New backend **types** still require an ADR.
- The W1 (PHY + carrier) workstream absorbs `oob-mod-swqam`'s
  flowgraph; the `oob-mod` crate itself falls under W2 (core + mux).
  This is a scope note, not a workstream change.

## Options considered

### Option A — Trait plus two first-class backends plus community pattern (SELECTED)

**Pros:** matches the hardware reality of hobbyist labs; software-QAM
makes the project reproducible without a SEM; community crates do not
block merge on absent SDKs.

**Cons:** two paths to test; small trait-design surface to maintain.

### Option B — SEM-only; defer software QAM

Rejected: fails the self-contained reproducibility requirement; forces
every labber to acquire a SEM before testing anything at the modulator
boundary.

### Option C — Software QAM only; drop SEM as first-class

Rejected: the project's design basis (ADR-001) specifically cites the
SEM as the authoritative path to Annex B QAM in a period-authentic
plant. Keeping it first-class is part of the reproduction.

## To revisit

- Whether a non-Linux host profile is needed for software QAM (the SDR
  stack currently assumes Linux; a macOS/Windows parity pass is
  possible but out of scope here).
- Whether a push-based status wire from the adapter to `oob-playout`
  is needed (for now, polling through the trait's `status()` is enough).

## Action items

1. [x] Marshal accepted this ADR on 2026-12-11.
2. [ ] oob-architect: add the `modulator_backend_config` row kind to
   ADR-003's Layer-1 object list (addendum in this batch).
3. [ ] oob-po: shape the `oob-mod` trait issue plus the
   `oob-mod-sem` and `oob-mod-swqam` first-release issues.
4. [ ] oob-dev-rf (follow-up, not in this PR): the Annex B Mode 1
   flowgraph `flowgraphs/qam_annex_b.grc`; the required `flowgraphs`
   CI jobs cover it.
