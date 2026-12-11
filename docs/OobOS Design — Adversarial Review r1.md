# OobOS Design — Adversarial Review r1

**Date:** 2026-12-04. **Scope:** owner-requested design/specification audit, separate from the Reproduction Plan r-series and gate reviews. **Status:** **dispositioned 2026-12-10 by Marshal (orchestrator session walk-through, PR #168).** The §2.0 disposition table below records each F-DES decision; the matching specification edits land on PR #168 (Console Interface Design Specification v0.5, ADR-006 Action 5, ADR-011 D2 reopen, Management Console Specification §1 scope strip). Prototype corrections and conformance evidence remain outstanding under the owner's deltas. No gate, implementation or visual design is declared passed.

Marshal asked: “Do another review of the entire design spec. Make sure it matches the requests, aligns with older apps from the era. Make it adversarial review as well with all the design specs are written and open a branch against dev for these changes.” This is direct authorization for this documentation/review branch. Earlier session requests authorize OobOS, Fleet Manager, Programming Director, Master Control, Graphics Services, VueGuide+ Studio, Protocol Manager, Customer Manager and subscriber Move/Add/Change mockups, original era style without vendor branding, asset upload/scripted cards/music/export, movable overlapping applets, individual screen pages and consistent typography. They do not admit later-phase backend implementation.

## 1. Evidence and limits

The review compares the original uncommitted v0.3 Interface Design draft, current `dev` Console/Billing/Programming/Encoding/VueGuide+ specifications, the supplied draft specifications, and live Penpot native objects and exports reported by the independent oob-qa reviewer in this session. Penpot file `8f3d0aa5-d4b1-80b5-8009-0b186cc9c0c6` has 25 numbered review pages plus Flow. The token-bearing MCP connection is deliberately not recorded. The manual coverage is mapped through the repository's DAC Operations Reference; this review does not claim a new page-by-page validation of the attached PDF.

Native object inspection supports text, geometry, component inventory and interaction-target findings. It does not establish browser runtime behavior, arbitrary drag/window management, backend persistence, hardware acceptance or pixel-level accessibility. Live design files can change after this review. A pinned editable export and hash manifest remain required before design acceptance. The following [Interface Design Specification](Console%20Interface%20Design%20Specification%20—%20Oob%20Console.md) v0.4 writes the target contracts; unresolved prototype defects stay explicit below.

## 2. Findings

### 2.0 Dispositions (Marshal, 2026-12-10, PR #168 walk-through)

Authoritative record of Marshal's rulings for each F-DES finding below. Where a delta was dispositioned "Accept Delta", the specification edit lands on PR #168 as part of the same commit that flipped this review's status. "Shrunk scope" means the delta applies only to the remaining Oob apps after ADR-006 (Fleet Manager, Protocol Manager, Lineup & Plant, VueGuide+ Studio, Ops & Monitoring, Trafficking overlay, Theme pack generator overlay, Emulator overlay, Operator Wall, Customer Manager future-state, Terminal, Settings, Dashboard, Discovery Lab); audits of Master Control, Programming Director and Graphics Services move to Downlink with those apps.

| ID | Decision | Where applied |
| --- | --- | --- |
| F-DES-1 | **Resolved via design-conflict 6.** ADR-011 D2 is reopened (persistence owner Open — pending Billing spec); IDS §5 Customer Manager language stands. | ADR-011 D2 (reopen + amendment block), IDS §5 app registry (Kind column marks Customer Manager as future-state S5 with persistence owner unresolved), IDS §1, §10. |
| F-DES-2 | **Partial.** IDS §12 keeps 14 px body / 12 px dense as baseline **and** adds an explicit **10 px `density=legacy-dense` variant** for review tables/grids only; WCAG 2.2 AA contrast required on every variant. Mockups below AA remain nonconforming. | IDS §12 type-scale table (new legacy-dense row), §16 handoff checklist. |
| F-DES-3 | **Already dispositioned** by current IDS §4 + Console Spec §1 text (SGI-era palette supersedes terminal-heavy baseline). No new edit. Recorded here for completeness. | IDS §4; Management Console Specification §1 (updated in this commit to strip the Master Control reference per design-conflict 5). |
| F-DES-4 | **Accept Delta.** IDS §14 — one deterministic fixture per MAC scenario, immutable review snapshot, full equality, stale-revision handling. Current mockup reviews must be rebuilt before acceptance. | IDS §14 (unchanged — already contains the delta); prototype work remains outstanding. |
| F-DES-5 | **Accept Delta.** IDS §§14–15 — named draft/request IDs, new account appears on its correct destination, distinct persisted/queued/provisioned/observed states, conflict and partial-failure variants, honest navigation-only labeling. | IDS §§14–15 (unchanged — already contain the delta); prototype work remains outstanding. |
| F-DES-6 | **Accept Delta.** IDS §15 — full close/min/max/restore semantics + sibling preservation + focus + dirty-state guards + modal behavior; interaction manifest covering every window control; visual-only review pages explicitly labeled. | IDS §15 (unchanged — already contains the delta); prototype work remains outstanding. |
| F-DES-7 | **Accept Delta, shrunk scope.** IDS §12 — common role scale + font-family manifest (pick one family, drop the other) + button frame + alignment + padding + states. **Audit applies only to remaining Oob apps.** Master Control / Programming Director / Graphics Services audits move to Downlink with those apps. | IDS §12, §16 handoff checklist (shrunk-scope note added in this commit). |
| F-DES-8 | **Accept Delta.** IDS §§4.1/13/16 — individual review pages + reference/foundation/component pages + source-frame mapping + explicit CSS viewports + enumerated required components (window/button/form/table/job states) + pinned archive export with hash + gap inventory. | IDS §§4.1, 13, 16 (component list updated in §4.1 for the remaining Oob apps; §13 screen inventory rewritten to Oob-only scope in this commit). |
| F-DES-9 | **Leave to Downlink.** Graphics Services and Master Control leave Oob per ADR-006; strip the Generator / Media Catalog / rundown mockups from Oob IDS. **Theme pack generator UX stays with ADR-013 D3 as the sole owner.** | IDS §§5, 6.1, 13, 17 rewritten in this commit; ADR-013 D3 unchanged. |
| F-DES-10 | **Resolved via design-conflict 4.** VueGuide+ Publish stays in VueGuide+ Studio; Publish writes through oob-dac's guide API; user lands on Studio's own publish-history / revision view with explicit success / conflict / pending states. No cross-app navigation. Matches ADR-005's publish-as-store-save model. | IDS §13.1 (VueGuide+ ownership) and §17 (Oob-side publish contract) rewritten in this commit. |
| F-DES-11 | **Resolved via design-conflict 5.** Master Control leaves Oob; no fixture correction in Oob IDS. ADR-006 Action 5 records that **Downlink inherits the Master Control mockups and redoes the RF fixture against a valid in-band J.83 Annex B channel.** | ADR-006 Action items (new item 5 added in this commit); IDS §17 "OOB versus program RF" paragraph records the Downlink hand-off. |
| F-DES-12 | **Accept Delta, shrunk scope.** IDS §§2/4.1/15–16 — visible synthetic/prototype state + per-control implementation status + unknown/stale/offline views **on remaining Oob apps**; unsupported live/drag/autosave claims removed or labeled. Same shrunk-scope pattern as F-DES-7. | IDS §§2, 4.1 (prototype flows rewritten to Oob-side journeys), §16 handoff checklist (shrunk-scope note added in this commit). |

Prototype corrections, pinned handoff manifests and conformance evidence remain outstanding after this disposition; writing the owner's deltas into the specification is not the same as fixing the Penpot file or passing a gate.

### F-DES-1 — High: Customer Manager denied by the written app registry

**Attack:** follow the owner's request to add subscriber operations, then use v0.3 §1/§5/§10 to reject every Customer Manager surface. The mockup and governing prose disagree.

**Why it matters:** contributors cannot distinguish design authorization from backend/gate admission; billing persistence could accidentally be implemented inside the SPA or DAC.

**Delta:** include Customer Manager and MAC design scope; retain S5 implementation scheduling and unresolved billing backend ownership as separate decisions. Parent Console non-goal now excludes runtime in current phases, not the already authorized mockups. Interface §§5/14 provides contracts; no new billing service, crate or frontend ledger is approved.

### F-DES-2 — High: typography and viewport claims fail the current visual evidence

**Attack:** view the 1440×900 forms at 100% and attempt to read 9–11 px operational text while the spec requires 14 px body/12 px dense text. Use the current 1024 baseline without a scaling rule.

**Evidence:** Move Field label0 is 10 px, #626C70 on #E8E7E1 (approximately 4.35:1). Left panel footer is 9 px, #73797A on #E2E1DB (approximately 3.38:1). The light title gradient endpoint also requires glyph-specific contrast checking. These calculations concern the observed solid pairs; they do not certify the whole screen.

**Delta:** Interface §12 declares one design unit = one CSS pixel, semantic sizes, alignment, font files, density/reflow and 200% zoom acceptance. Existing small-font boards are explicitly nonconforming. Add measured contrast and actual narrow/zoom variants; do not silently lower the specification to match the mockup.

### F-DES-3 — Medium: the baseline overweights the initial terminal reference

**Attack:** build every app with black/phosphor surfaces and monospace labels, following v0.3, despite later owner requests for graphical SGI/Xwindows/Solaris and broadcast editing style.

**Delta:** Interface §§4/12 supersede the initial aesthetic, separate SGI smooth restrained depth from CDE/Motif inspiration, and adopt graphical device fronts/bins/inspectors/rundowns with original iconography. Historical support and OobOS adaptation are distinguished in §4 of this review. Parent Console aesthetic updated.

### F-DES-4 — High: review screens change the subscriber request

**Attack/evidence:** Add form shows DEMO-00129 / Sample Subscriber129 / 77 West Station Road / Basic Digital $39, while review shows Household000219 / 88 West Alder / December install. Change form shows Premium+IPPV $63 → Premium+Sports +$8, Jun18 and two receivers, while review says Basic→Premium, Dec05 and one receiver. Move review omits destination Unit4.

**Why it matters:** a plausible confirmation approves the wrong account, service, date or equipment.

**Delta:** Interface §14 defines one deterministic fixture and immutable review snapshot, full-address/device equality and stale revision handling. Prototype reviews must be rebuilt from the same fixture, including all fields and rates. No current review result is trustworthy until this is corrected and rechecked.

### F-DES-5 — High: navigation impersonates successful save/submission

**Attack/evidence:** Save Draft and review Submit return to the preexisting Customer Manager board. Add does not show the new account; no saved/pending/failure result distinguishes the operation.

**Delta:** Interface §§14–15 require named draft/request IDs, correct account destination, persisted versus queued versus provisioned/observed states, conflict and partial-failure variants, and honest navigation-only labeling. Prototype corrections remain open; backend behavior is unimplemented.

### F-DES-6 — High: the claim that all X controls work is unsupported

**Attack/evidence:** open page20 in viewer: X has zero interactions because numbered pages are static copies. Flow VueGuide+ Guide Control and Protocol Message Workbench have no × text control. Minimize/maximize links often return home rather than represent their distinct states.

**Delta:** Interface §15 defines close/minimize/maximize/restore, sibling preservation, focus, dirty-state guards and distinct modal behavior. Add an interaction manifest covering every window control and label visual-only review pages. Do not interpret a navigation link as a working window manager. Correct absent controls and exercise all variants before acceptance.

### F-DES-7 — Medium: typography fixes cover only part of the file

**Attack/evidence:** live action labels remain uncentered in Master Control (Take/Failover/Stop), Programming (Add event/Publish), Graphics (Upload/Preview music), Media Catalog, VueGuide+ and Protocol. Summaries and forms also vary between IBM Plex and Source Sans families without semantic aliases. MAC buttons and field alignment are consistent within their three source forms, but that does not establish whole-file consistency.

**Delta:** Interface §12 defines a common role scale, font/weight manifest, button frame and paragraph alignment, padding and states. Audit every window and its review copy. Preserve monospace for appropriate data; do not shrink all text into one size or claim unrelated windows fixed by a MAC-only edit.

### F-DES-8 — Medium: editable shapes are mistaken for a reusable handoff

**Attack/evidence:** the live library contains one component (“State variants”), five colors and two typographies despite the required reusable windows/buttons/forms/tables/job states. No narrow-view boards were found; observed desktop is 1600×1000, app boards 1440×900 and some overlays 720×450. The old page schema contradicts the requested one-screen-per-page organization.

**Delta:** Interface §§4.1/13/16 retain individual review pages, add reference/foundation/component pages and a source mapping, define explicit CSS viewports and enumerate required components/variants. A pinned archive/export/hash and gap inventory are required. Existing shapes remain useful visual exploration, not a completed design system.

### F-DES-9 — High: the requested graphics-to-playout workflow stops before rendering

**Dispositioned 2026-12-10; see §2.0. The IDS section numbers below are pre-rewrite and no longer resolve.**

**Attack/evidence:** Generator has upload/title fields/preview/music, but no Render or Export-to-Master-Control control or result; Upload is unlinked. Media Catalog upload is also unlinked; Add to rundown navigates without a selected asset state.

**Delta:** Interface §§6.1/13/17 specify upload validation, immutable bin media, script/form parity, title/action-safe preview, audio duration/fades, reproducible render records, export failure/retry and library identity. Add the full prototype flow and its failure states. Only an explicit later broadcast action puts media on air.

### F-DES-10 — High: guide publishing routes into broadcast control

**Dispositioned 2026-12-10; see §2.0. The IDS section numbers below are pre-rewrite and no longer resolve.**

**Attack/evidence:** VueGuide+ Publish guide rectangle navigates to Master Control Broadcast Center; its label is unlinked. This falsely equates publishing guide metadata with broadcast switching.

**Delta:** Interface §§13.2/17 require a guide validation/job/version/history result. Distinguish resident-guide assets and capability limits from rendered video-guide media. Link label and control consistently and provide pending/failed/unsupported variants.

### F-DES-11 — High: broadcast fixtures conflate OOB and in-band output

**Attack/evidence:** Master Control RF OUT is 104.20 MHz in the program SOURCE→ENCODER→MUX→RF chain; that is the cited OOB hunt carrier, not an evidenced in-band program QAM assignment. Take to air navigates to CH02 On Air even while CH04 is displayed on the program bus; monitor selection has no interactions.

**Delta:** Interface §17 requires explicit preview-source/channel/output binding and fixture-consistent Take results; visualize OOB/control signaling separately. Display unconfigured program RF rather than inventing an assignment. Add validation and failure variants; no hardware acceptance is claimed.

### F-DES-12 — Medium: live-looking claims lack simulation labels

**Attack/evidence:** Generator/Media/Guide/Rundown/Master Control show “VALIDATION PASSED,” “DAC LINK UP” and streaming7/8 without a visible demo marker. Rundown promises “DRAG ASSETS” and “AUTOSAVE ON” while only navigation links are demonstrated.

**Delta:** Interface §§2/4.1/15–16 require visible synthetic/prototype state and per-control implementation status. Add unknown/stale/offline views; remove or label unsupported live/drag/autosave claims. A screenshot cannot stand in for observed telemetry or autosave behavior.

## 3. What survived

OobOS and the owner-selected app names are retained. Master Control is visibly a broadcast app separate from desktop navigation, with monitors, signal path and transport controls. Media Catalog already has useful saved-search/project, thumbnail, metadata and check-in conventions. Generator shows the requested PPV/service/info fields and music fade/level ideas. VueGuide+ exposes channel metadata and promotion/ad placement. Numbered pages make review easier. MAC source forms have consistent within-family alignment; On Air, Failover and Stopped boards exist. These are native-design observations only.

## 4. Era evidence and adaptations

| Reference | Supported observation | OobOS design consequence |
| --- | --- | --- |
| [SGI IRIX desktop guidelines (2001), ch3](https://aresluna.org/ui-style-guides/SGI/IRIX%20Interactive%20Desktop%20User%20Inteface%20Guidelines%20(2001)/ch03.html) | Neutral gray/Helvetica, shading, locate highlight, grips; cautions against gratuitous stacked 3D | Restrained gray depth and sans UI, not universal terminal text; original OobOS icons |
| [Solaris CDE Front Panel](https://docs.oracle.com/cd/E19455-01/806-1360/6jalch31b/index.html) and [window frames](https://docs.oracle.com/cd/E19455-01/806-1360/basicskills-52/index.html) | Workspace/front-panel/drop-zone model; separate minimize/maximize/close frame controls | Independent shell launcher/workspaces and app windows; distinct control semantics |
| [Avid broadcast history](https://www.avid.com/resource-center/avid-history-in-broadcast) plus user-supplied Unity image | Media management, proxy/metadata, multiple newsroom windows and rundown workflows | Bins, source preview, inspectors, draft timelines and explicit playout boundary; no Avid branding |

Reviewed 2026-12-04. Sources inform visual/workflow choices; exact OobOS pixel tokens and browser keyboard/accessibility behavior are proposed adaptations. Historical resemblance does not establish API behavior, accessibility or box fidelity.

## 5. Owner-request traceability

| Request | Written contract | Remaining evidence |
| --- | --- | --- |
| Browser OS with movable/overlapping applets | Interface §§3/12/15 | Drag/resize/z-order/workspace/focus demonstration |
| OobOS and named apps, Master Control broadcast only | Interface §§1/5/13; parent Console aesthetic | Whole-file naming/control audit |
| SGI/Xwindows/Solaris + broadcast workstation, no logos | Interface §12; this review §4 | Original asset/font provenance; screen-by-screen visual pass |
| Media management, uploads, bins, drag/drop | Handed to Downlink per ADR-006 D2 (seam → Downlink); Oob no longer owns this surface. See Downlink's own design spec when it lands. | Full valid/invalid ingest and draft rundown flow (Downlink-side) |
| Scripted PPV/outage/info cards, music, export | Handed to Downlink per ADR-006 D2 (Graphics Services); only the Theme pack generator overlay content stays in Oob per ADR-013 D3 and IDS §6.1. | Script/schema fixture, render/export success and failure (Downlink-side); Theme pack generator overlay evidence stays Oob-side |
| VueGuide+ guide assets, ads, channel metadata | Interface §13.1; governing VueGuide+ spec | Guide-specific validation/publish job and capability evidence |
| Customer Manager linked to boxes, MAC | Interface §14 | Consistent fixture reviews, stateful outcomes and cross-links |
| Individual review pages and rich Penpot features | Interface §§4.1/16 | Component/variant library, manifest and versioned editable export |
| All X controls work | Interface §15 | Every control/context/dirty variant in interaction manifest |
| Center buttons, left-align inputs, consistent sizes | Interface §12.2 | Global alignment/size/contrast/reflow evidence, not MAC-only |

## 6. Disposition and handoff

All findings were **dispositioned by Marshal on 2026-12-10** (orchestrator session walk-through, PR #168). The §2.0 table above is the authoritative record. Writing the owner's deltas into the specification is not proof that the prototype now conforms; prototype corrections and conformance evidence remain outstanding under the dispositioned deltas.

| Findings | Specification delta | Prototype/implementation status | Next evidence |
| --- | --- | --- | --- |
| F-DES-1,3 | Included in v0.4 and parent Console | Design authority reconciled; implementation gates unchanged | Independent docs review |
| F-DES-2,7 | Typography, density, alignment and accessibility contract | Existing small text/global misalignment remain | All-window rendered audit and contrast/reflow records |
| F-DES-4,5 | MAC fixture/snapshot and result state contracts | Mismatches and return-only navigation remain | Corrected source/review fixtures, state matrix |
| F-DES-6,8 | Window semantics, pages/components/export manifest | Missing controls/variants/artifact remain | Whole-file interaction and handoff inventory |
| F-DES-9,10,11,12 | Media/graphics/guide/broadcast binding and simulation contract | Broken/missing flows and misleading fixtures remain | Full path/failure demonstrations and honest labels |

This PR is documentation and review preparation. The architect authored the design changes and cannot independently approve them. Route the exact PR head to oob-qa for the combined bugs-and-drift review under AGENTS.md §6. Marshal alone merges and dispositions findings. PO/PM may shape the named prototype deltas and future implementation work without treating this review as a gate pass or scheduling exception.
