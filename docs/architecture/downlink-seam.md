# Downlink seam — on-the-wire design note

Same-commit companion to [ADR-006](../ADR-006%20—%20Downlink%20Seam%20and%20Station%20Headend%20Split.md).
ADR-006 fixes *that* the seam is at the modulator adapter with three
sideband wires and a lineup/VCM mirror; this note fixes *what each wire
looks like on the wire*, so `oob-playout`, `oob-guide` and `oob-dac`
can begin their consumer-side work before Downlink exists.

Nothing here is guesswork: the shapes below are the first consumer-
facing contract the seam has. Downlink's own architecture will elaborate
them. The Oob side depends only on this document and on ADR-006.

## 1. Program-feed wire (primary)

- **Direction:** Downlink → Oob (`oob-playout`).
- **Transport:** UDP/GigE; one PID set per virtual channel.
- **Payload: MPEG-2 Transport Stream (188-byte TS packets) carrying
  PAT and the elementary-stream PIDs for one virtual channel** —
  video (PES-encapsulated in TS), one or more audio PES streams
  (PES-encapsulated in TS), and the PCR carried in TS adaptation fields
  of the PCR-bearing PID named in the binding. **PMT, CAT and SI are
  omitted on the wire;** `oob-mux` assembles PAT/PMT/CAT/SI into the
  TS Oob emits to the modulator adapter (ADR-006 D6). "PES" alone is
  not a wire shape — PIDs and PCR are MPEG-TS concepts; Downlink emits
  TS whose elementary PIDs carry PES, not raw PES.
- **PCR.** Driven by Downlink and carried in the TS adaptation field
  of the configured PCR PID. The SEM reclocks on its downstream path
  (ADR-008); software QAM honours Downlink's PCR directly.
- **Codec pins (§8, enforced at ingest, ADR-006 D5).** MPEG-2 MP@ML
  480i video; AC-3 192–384 kbps or MP2 audio. Off-pin ingest is
  rejected with an audit entry in `history_event` (ADR-011).
- **Binding row.** In `oob-dac`:
  - `virtual_channel_id`
  - `multicast_group`, `multicast_port`
  - `video_pid`, `audio_pids` (ordered), `pcr_pid`
  - `transport_shape` — pinned to `ts_pat_plus_elementary_pids`
    (no PMT/CAT/SI; Oob inserts them)
  - `codec_profile` (pin: `mpeg2_mp_ml_480i`)
  - `audio_codec_profile` (pin: `ac3_192_384` or `mp2`)
  - `scte35_pid` (optional; splice markers for the Trafficking overlay,
    C6, to inspect — never to author)
- **Audit.** Every stream start/stop and every pin rejection lands in
  `history_event` with source `program_feed`.

## 2. Library/metadata wire

- **Direction:** Downlink → Oob (`oob-guide` consumer).
- **Transport (three, selectable per binding in
  `remote_library_binding`):**
  - `json_https_pull` — default. Versioned API; OpenAPI-pinned on
    Downlink.
  - `file_drop_rsync` — a fixed on-disk layout the labber or a cron job
    rsyncs; the consumer reads from the target directory.
  - `ftp` — **passive default; active opt-in per binding; anonymous
    allowed per binding** (Marshal's rulings 16, 17). Layout is
    Tribune TMS-shaped (see `tms_layout` in §4 below).
- **Record shape (consumer-facing; same across transports):**
  ```jsonc
  {
    "item_id": "string",            // Downlink-scoped
    "title": "string",
    "duration_s": 0,
    "parental": "string",           // pins: "G" | "PG" | "PG-13" | ...
    "content_type": "string",       // "movie" | "series_episode" |
                                    // "promo" | "bumper" | ...
    "artwork_refs": [ "blob-ref" ], // resolved on demand
    "library_etag": "string"
  }
  ```
- **Blob resolution.** Artwork blob refs resolve through the same
  transport as the manifest. For FTP/rsync transports a blob is a file
  path; for JSON/HTTPS it is a GET with its own ETag.
- **TTL and cache.** Oob keeps a local-file **R12 snapshot cache**
  of library records with a TTL per binding (Marshal's ruling 16). The
  cache is read-only and derived; it is never a write path (F6-4). If
  the cache is stale the consumer surfaces a warning in the Operator
  Wall (ADR-011).

## 3. Listings-feed wire

- **Direction:** Downlink → Oob (`oob-guide` consumer; same abstraction
  as §2).
- **Transport:** same three as §2; chosen per-binding in
  `remote_schedule_binding`.
- **Record shape:**
  ```jsonc
  {
    "channel_id": "string",        // maps to Oob virtual_channel_id
                                    // via the lineup mirror (§4)
    "start_utc": "ISO-8601",
    "duration_s": 0,
    "program_id": "string",
    "episode_id": "string",         // optional
    "title": "string",
    "parental": "string",
    "listings_etag": "string"
  }
  ```
- **R12 fallback.** Same local-file cache as §2; VueGuide+ and the
  Prevue renderer read from the cache when the live feed is unreachable
  (r3 F3-4). Period-authentic degradation modes (§8) still apply to the
  box-facing path; the cache's job is to keep the data plane continuous.

## 4. Lineup / VCM / brand-skin read-only mirror (Oob → Downlink)

- **Direction:** Oob → Downlink.
- **Transport:** JSON/HTTPS only (not the three-transport abstraction
  of §2 and §3; Downlink pulls on-demand and does not cache offline).
- **Surfaces:**
  - `GET /lineup` — the carrier map, virtual channel numbers, STD vs
    HRC choice (§8, r4 F4-8).
  - `GET /vcm` — the current VCM revision and payload.
  - `GET /brand-skin/slot` — the brand-skin asset slot metadata (name
    + current asset ref). The asset itself is supplied by the Downlink
    deployment (ADR-003 brand-skin paragraph).
- **Write path.** None. Downlink never writes any of these; F6-4
  reaffirmed.

## 5. Upstream-report wire (Oob → Downlink; outbound-only)

Added by the ADR-006 2026-12-12 amendment (Marshal's orchestrator
session, 2026-12-12). This is the **only** Oob → Downlink *write*
direction in the seam. §4 above is read-only; §5 writes outbound
only, carries no operational state, and Downlink cannot mutate Oob
state through it (F6-4 preserved).

- **Direction:** Oob → Downlink.
- **Transport:** file drop or rsync — the default/offline-friendly
  pair from §2 and §3 (JSON/HTTPS is not required; adding another
  transport later is a separate ADR, per the ADR-006 amendment).
- **Cadence:** monthly rollup default. Out-of-cycle emission requires
  owner-role + a short-lived confirmation token (F6-10).
- **Shape (file drop):** two companion files per rollup under a
  Downlink-agreed root:
  - `upstream-report-YYYY-MM.csv` — one row per report line (PPV
    license fee, per-package carriage count, churn total); columns
    pinned with the first capture.
  - `upstream-report-YYYY-MM.xml` — **NCTA-style per-event detail
    attachment**; schema pinned with the first capture.
- **Coverage.** PPV license fees (from `invoice_line` rows with
  `kind=ppv`), per-package carriage counts (from `subscription`
  rows), and subscriber churn totals (from `subscriber` state
  transitions) — all computed off the ADR-011 2026-12-12 amendment's
  entity set, which places these tables in `oob-dac` sqlite at
  durability `critical`.
- **F6-4.** Oob writes outbound; Downlink stores receipt metadata
  append-only. There is **no write-back path from Downlink**;
  Downlink cannot update, reject or acknowledge the report in a way
  that mutates Oob state.
- **Oracle.** First Downlink stand-up produces
  `lab/captures/downlink-upstream-report/` — a one-cycle CSV+XML
  companion pair against a seeded fictional account set, with the
  exact field/schema pinned at that capture (§2 box-as-oracle rule
  extended to wire-as-oracle).

## FTP layout note

Tribune TMS-shaped (Marshal's ruling 17): the labber's FTP root holds
`library/` and `schedule/` subtrees with one manifest file per
`library_etag` or `listings_etag` increment. Exact file naming lands
with the first FTP integration capture under `lab/captures/downlink-ftp/`.

## Elementary-stream contract: captures as oracles

Per AGENTS.md §2, box-visible claims are made only with captures. The
first Downlink stand-up will produce:

- `lab/captures/downlink-program-feed/` — a short MPEG-2 TS dump
  (PAT + elementary PIDs; PES inside TS; PCR in adaptation; no
  PMT/CAT/SI) with metadata (PCR observed, pin compliance, PID map).
- `lab/captures/downlink-json/` — a JSON/HTTPS pull transcript for one
  library ETag and one listings ETag.
- `lab/captures/downlink-ftp/` — one FTP session transcript (passive
  anonymous) with the Tribune-shaped layout.
- `lab/captures/downlink-rsync/` — one rsync transcript against the
  fixed on-disk layout.

These captures become the acceptance evidence for the three-transport
consumer abstraction in `oob-guide`. No capture = not evidence (§2).

## Theme-pack interchange (proposed Oob↔Downlink extension)

ADR-013 (accepted by Marshal on 2026-12-11) defines Oob's own `theme.json`
manifest and `assets/` and `slides/` layout. Its proposed Downlink Art
Director workflow does **not** make that Oob format a binding Downlink
contract. Downlink's current accepted seam remains the four flows above;
theme-pack import/export is a candidate extension requiring a joint,
versioned schema review before either project claims cross-repo compatibility.

The candidate common layer identifies the pack kind and schema version,
metadata/provenance, named asset roles, and asset references. The joint
review must pin media-readiness fields for station graphics (dimensions,
frame or still duration, pixel aspect, interlace/raster profile, alpha,
audio if present), stable asset identity and digest, validator behavior,
and how an Oob-generated pack roundtrips through a Downlink editor. Oob
firmware prefs, box OSD, Console-shell settings, and Prevue backend hints
are Oob-specific optional sections, not Downlink station requirements.
`pack_kind` values for scenario, brand-skin, box-type and message-template
packs are Oob community-pack types; they are not all Downlink inputs.

No Downlink editor writes Oob's `firmware_prefs`, lineup, VCM, or plant
state. A proposed designer exports a pack; an Oob-authorized import and
validation path applies any Oob-owned fields. The transport, atomic
import/export sequence, pack versioning, and authorization policy need a
separate cross-repo decision. This section creates no new wire verdict or
Console implementation authorization.

## What this note does not decide

- The specific FTP file naming beyond "Tribune TMS-shaped" (fixed when
  the first bench run captures a working binding).
- Blob-ref URI shapes (JSON/HTTPS resolves by GET; rsync/FTP resolves
  by file path; detailed shape in the first consumer dev issue).
- Downlink's internal ingest pipeline (that is Downlink's own ADR-002
  equivalent).

The three-transport consumer abstraction in `oob-guide` is driven by
this note; the first dev issue under W4 (narrowed) is the consumer
skeleton with the JSON/HTTPS transport working against a canned fixture,
with the rsync and FTP paths stubbed behind the same trait.
