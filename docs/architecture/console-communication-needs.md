# Oob Console and Downlink Console communication needs

**Status:** Proposed cross-repo design note. Marshal asked in the
2026-12-12 orchestrator session that both apps recognize their respective
communication needs. This note records those needs for bilateral review;
it does not add a seam wire, change an accepted wire schema, authorize a
Downlink Console implementation, or claim an interoperability result.
The Oob-side authority remains [ADR-006](../ADR-006%20—%20Downlink%20Seam%20and%20Station%20Headend%20Split.md)
and its [seam note](downlink-seam.md). The Oob Console read-only widget
and outbound report are proposed in Oob [PR #181](https://github.com/OnTheStruggleBus/oob-system/pull/181).
The theme-pack boundary in [PR #179](https://github.com/OnTheStruggleBus/oob-system/pull/179)
and both Oob PRs' integration remain pending. Downlink's reciprocal
communication-needs note landed in [Downlink PR #45](https://github.com/OnTheStruggleBus/downlink-project/pull/45);
the field-level extension below is a **proposed bilateral v1**, not an
accepted change to either project's seam.

## App needs and authority

| App | Information it needs from the other system | Local actions and owner | Existing seam candidate |
| --- | --- | --- | --- |
| Oob Console, Customer Manager | Downlink station catalogue and PPV event identity for a selected listing | Show a read-only Downlink view; an operator's purchase-on-behalf records an Oob `invoice_line` with a Downlink event reference through `oob-dac`. Downlink is never edited by this action. | Station catalogue and PPV event references need a negotiated projection in the **listings-feed** wire. |
| Oob Console, VueGuide+ Studio | Downlink graphics packages and Prevue assets, with identity, version, provenance and retrievable content | Show a read-only catalogue; an operator's graphics-package grab imports a selected package through `oob-dac` into Oob's theme-pack store after validation. Downlink's source package stays unchanged. | Catalogue and content references need a negotiated projection in the **library/metadata** wire. The accepted ADR-013 theme-pack format governs pack contents, not transport. |
| Downlink Console, station and plant views | Oob carrier lineup, VCM revision/payload, and brand-skin slot metadata | Present Oob-owned plant facts as read-only input to station planning. Downlink writes only its own station state. | Existing Oob → Downlink **lineup/VCM/brand-skin mirror**. |
| Downlink Console, reporting view | Oob's monthly PPV fee, carriage-count and churn report; receipt identity and processing state | Downlink stores receipt metadata append-only and presents it without mutating Oob billing rows. | Proposed **`upstream-report`** outbound file/rsync wire in PR #181. |

These are information requirements, not new endpoint names. The first
three rows use ADR-006's existing contracts. Exact field names, schema
versions, manifest locations and transport paths remain **pending
bilateral reconciliation** with Downlink, including the decisions in
PRs #179 and #181. In particular:

- A station catalogue needs a stable station or channel identifier,
  operator-facing name, lineup mapping, and source revision. A PPV
  selection needs a stable Downlink event ID tied to a schedule entry
  and enough timing/availability context to avoid recording a purchase
  against the wrong event. Existing `channel_id` and `program_id` alone
  do not establish either identity contract.
- A graphics or Prevue selection needs a stable package or asset ID,
  content type, version, provenance, manifest reference, and retrievable
  blob references. Existing `artwork_refs` alone do not identify a
  complete package or its accepted theme-pack format.
- The Oob mirror needs a source revision and observation time alongside
  lineup, VCM and brand-slot values so Downlink can distinguish a
  current view from a stale one. The report needs a period and stable
  receipt identity; its exact CSV/XML fields remain pending the first
  captured cycle.

No app may treat a field or transport as implemented solely because it
is listed here. The wire-as-oracle captures in the [seam note](downlink-seam.md)
remain the evidence required to promote these shapes from proposed to
observed behavior.

## Proposed bilateral v1 record contract

This section pins a **candidate field-level shape for joint review**. It
extends records inside the existing listings, library and mirror contracts;
it creates no sixth wire or new transport. Names, types and identity rules
must match Downlink's companion proposal before either side implements them.
All timestamps are UTC RFC 3339 strings; `string|null` means an explicit
nullable field, not an omitted identity. SHA-256 values are lowercase
64-character hexadecimal digests of the transferred bytes.

| Scope | Required fields and types | Identity and consistency |
| --- | --- | --- |
| Each listings or library snapshot envelope | `schema_version: string` (`console-comms/1` for this proposal), `source_revision: string`, `generated_at_utc: RFC3339 string`, `complete: bool` | `source_revision` is opaque and equals that wire's existing `listings_etag` or `library_etag`. A consumer never combines records from different revisions of one wire. `complete=false` is not a current catalogue. The two wires may advance independently. |
| Listings `Station` | `station_id: string`, `channel_id: string`, `display_name: string`, `callsign: string|null` | Downlink assigns an immutable `station_id`; `channel_id` remains the existing string-valued lineup key. A channel reassignment does not recycle a station ID. |
| Listings `Listing` addition | `station_id: string`, `ppv_event_id: string|null` alongside the existing listing fields | `station_id` resolves in the same complete listings snapshot. `ppv_event_id=null` means this occurrence has no PPV purchase target; a non-null value resolves to exactly one `PpvEvent` in that snapshot. |
| Listings `PpvEvent` | `ppv_event_id: string`, `station_id: string`, `channel_id: string`, `program_id: string`, `start_utc: RFC3339 string`, `end_utc: RFC3339 string`, `purchase_open_utc: RFC3339 string`, `purchase_close_utc: RFC3339 string`, `status: scheduled|open|closed|cancelled` | The Downlink-assigned ID names an immutable event **occurrence**, not a reusable program. A reschedule or cancellation changes its source revision and event state; Oob must revalidate ID, revision, timing and status before writing a local `invoice_line`. |
| Library `Asset` | `item_id: string`, `asset_kind: theme_pack|prevue_asset`, `version: string`, `provenance: string`, `license_ref: nonempty string`, `manifest_ref: string`, `manifest_sha256: hex`, `blobs: [{role: string, ref: string, sha256: hex, size_bytes: u64 (nonnegative integer), media_type: string}]` (one or more) | `item_id` is stable; `(item_id, version)` identifies the selected package. Each retrieved manifest and blob must match its digest. The accepted ADR-013 theme-pack format governs `theme_pack` contents; a `prevue_asset` descriptor here does not adopt that format for Prevue. |
| Oob mirror responses | `plant_revision: string`, `observed_at_utc: RFC3339 string` in each of the existing lineup, VCM and brand-slot reads | One coherent plant snapshot has the same pair on all three responses. Downlink discards a mixed-revision or incomplete set and retries; an offline value is not current plant evidence. |
| Conditional `upstream-report` transfer envelope | `report_id: string`, `period: YYYY-MM string`, `schema_version: string`, `generated_at_utc: RFC3339 string`, `csv_sha256: hex`, `xml_sha256: hex` | These logical metadata bind the existing CSV/XML pair proposed in PR #181. Serialization and row-level CSV/NCTA-style XML fields remain open. The same ID and period with different digests is a conflict, not a duplicate. |
| Downlink-local report receipt | `report_id: string`, `received_at_utc: RFC3339 string`, `parse_state: received|parsed|duplicate|failed|conflict` | Receipt metadata is append-only in Downlink and never acknowledges by mutating an Oob report or billing row. |

For listings and library, JSON/HTTPS pull, file-drop/rsync and FTP must
yield the **same normalized records and digests for a given
`source_revision`**. A producer stages a full snapshot and makes it
visible atomically; Oob accepts only a complete snapshot, including
resolvable references and verified blob bytes. This preserves the three
transport choices in ADR-006. The exact HTTPS routes, file/FTP paths,
manifest packaging and compatibility policy for a later schema version
remain bilateral decisions; this note does not invent an endpoint.

## Authentication and data flow

The Oob Console remains a client of **`oob-dac` only**, as the
[Console specification](../Management%20Console%20Specification%20—%20Oob%20Console.md#1-what-this-is)
requires. For the proposed Downlink widget, `oob-guide`'s existing
three-transport listings/library consumer supplies the normalized
records to an `oob-dac` restricted read model. A per-binding Downlink
credential or transport secret stays server-side by reference in Oob's
secrets tier. The browser never
receives the Downlink credential, a raw authenticated Downlink URL, or
permission to call a Downlink write endpoint. Oob Console roles and
policy govern its local actions; the Downlink credential authorizes
only the downstream read. The two auth domains are distinct. There is
no separate browser or HTTPS-only Downlink read path that bypasses
rsync/FTP parity.

Downlink's pull of the Oob mirror likewise needs a read-only binding
credential and Oob-side access control. The credential format,
provisioning, rotation, and any concrete API routes beyond those already
named by the seam note require bilateral design. The outbound report is
a file exchange with no reverse mutation or acknowledgement that
changes Oob state, preserving F6-4's one-write-path rule.

## Freshness and failure states each app must show

| App and input | Required visible state |
| --- | --- |
| Oob Console Downlink widget | Show source revision or observation time and distinguish current, stale cached, unreachable, unauthorized/expired credential, and incomplete catalogue data. Permit retry. A cached station list is labelled read-only and stale; a PPV purchase or graphics import must revalidate the selected event/package against current source identity before a local write. If validation cannot complete, the action is unavailable and no local write occurs. |
| Downlink Console Oob mirror | Show the Oob revision/observation time and distinguish current, stale, unreachable and unauthorized. A stale mirror must not silently justify station decisions that depend on current lineup, VCM or brand-slot data. The owning Downlink design decides which station actions are blocked and how operators recover. |
| Downlink Console upstream report | Show period, received file identity and whether receipt/parse is complete, duplicate or failed. A displayed acknowledgement is Downlink-local receipt metadata; it cannot mutate an Oob report or billing row. Missing months and incomplete CSV/XML pairs remain visible. |

The Oob-side UI behavior is a design requirement for the proposed widget,
not an assertion that the widget or its API exists. Downlink Console
screen behavior belongs to Downlink's own design and must be reviewed
there before implementation.

## Reconciliation and evidence

Before either app implements these surfaces, the two architects should
reconcile this proposed table, binding auth model, freshness thresholds,
retry semantics, and fixture IDs in both repositories. In particular,
the station-to-channel mapping cardinality, purchase-window authority,
asset reference layout, credential provisioning/rotation, station actions
blocked by a stale mirror, report row format and later-version
compatibility policy remain open. The Oob-side design must then flow into the
`oob-dac` OpenAPI contract and generated Console types in the same
implementation PR. Downlink's side must document its read models and
receipt handling under its own gate process. Capture each direction
with seeded, self-authored records and redacted credentials: ordinary and
PPV listings; reschedule and cancellation; theme-pack and Prevue assets;
each of the three authorized transports; stale, incomplete and
unauthorized reads; digest mismatch; and missing, duplicate or
conflicting report halves. Neither a mockup nor a passing unit test
demonstrates wire interoperability.
