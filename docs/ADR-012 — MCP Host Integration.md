# ADR-012 — MCP Host Integration

- **Status:** Accepted — Marshal, 2026-12-11; see acceptance PR against dev.
- **Date:** 2026-12-09
- **Deciders:** Marshal (decision); oob-architect (author role);
  oob-dev-core (consulted; AGENTS.md §14 step 3)
- **Addresses:** Marshal's MCP-integration ruling of 2026-12-09:
  both Oob and Downlink stand up local MCP servers exposing
  per-install, labber-controlled tool surfaces, with destructive
  tools tied to the F6-10 policy layer (Marshal's ruling 12), as a
  sibling `oob-mcp` crate (ruling 10). The MCP manifest schema is
  oob-po's draft on the Oob side; Downlink picks it up (ruling 15).
- **Builds on:** ADR-003 (F6-10 policy layer; one write path per
  repo), ADR-005 (applet contract; MCP surface and applet shell
  share origin), ADR-006 (seam wires and Downlink parallel), ADR-010
  (firmware prefs/regen are MCP-callable through F6-10), ADR-011
  (operator-layer ops are MCP-callable through F6-10), ADR-013
  (theme pack generation and asset gen tools).
- **Does not decide:** which specific MCP client labbers use; the
  on-screen prompt UX of a chosen client; the Downlink side's own
  `dl-mcp` details beyond "same pattern, same manifest".

## Owner direction on record

Marshal, orchestrator session 2026-12-09:

- Both Oob and Downlink stand up **local** MCP servers. No cloud
  dependency.
- Tools: Oob MCP — list/get/create/publish theme packs,
  `generate_boot_splash`, `generate_channel_logo`,
  `edit_firmware_prefs`, `trigger_firmware_regen`, `start_cdl_campaign`.
  Downlink MCP — generate bumper/prevue strip/promo, list/publish
  library items, schedule primitives.
- **Destructive tools tied to F6-10** (ruling 12).
- **Sibling `oob-mcp` crate** (ruling 10).
- **Manifest schema drafted by oob-po on Oob; Downlink picks it up**
  (ruling 15).
- Tool outputs validate-by-construction against the theme-pack format
  and firmware-prefs schema.

## Context

Hobbyists already use AI tooling. The project stands up local MCP
servers on both Oob and Downlink exposing per-install, labber-
controlled tool surfaces so a chosen client can drive generative and
routine tasks against the local plant and station. No cloud
dependency: the MCP server runs on the labber's machine; the
model/client is the labber's choice.

Forces:

- **Local only.** No cloud credential, no shared-tenant surface, no
  telemetry back to upstream.
- **Per-install scope.** The MCP server reads `oob-dac` / `dl-dac`
  config and respects its policy layer.
- **F6-10 policy.** Destructive tools go through the same owner-role
  + confirmation-token mechanism Console uses.
- **Validate-by-construction.** Tool outputs land as theme-pack or
  firmware-prefs rows; shape is validated at write time.
- **One manifest schema** (ruling 15). Avoids divergence between the
  Oob and Downlink tool surfaces.

## Decision

1. **Both Oob and Downlink stand up local MCP servers.** Each runs
   alongside its own `oob-dac` / `dl-dac`. **Localhost-only** by
   default: the server binds to `127.0.0.1` and refuses external
   binds unless the labber flips a flag in config with a confirmation
   token (ruling 12 extends F6-10 to this surface). Audit records the
   flip.

2. **Oob MCP tool surface (first version).**

   - **Theme packs.** `list_theme_packs`, `get_theme_pack`,
     `create_theme_pack`, `publish_theme_pack`. Create is generative
     (draft row); publish is destructive (F6-10-gated).
   - **Asset generation.** `generate_boot_splash`,
     `generate_channel_logo`, `generate_osd_tone_bitmap`. Generative;
     output validated against the theme-pack asset schema.
   - **Firmware.** `edit_firmware_prefs` (read-modify-write on a
     prefs row; destructive: no, prefs are versioned),
     `trigger_firmware_regen` (destructive: yes, creates a new
     revision and may initiate a build job).
   - **Campaigns.** `start_cdl_campaign` (destructive: yes).
   - **Scenario / operator.** `list_scenarios`, `get_scenario`,
     `create_scenario`, `advance_scenario_time` (destructive: yes),
     `reassign_box_to_subscriber` (destructive: yes).

3. **Downlink MCP tool surface (first version).**

   - **Asset generation.** `generate_bumper`, `generate_prevue_strip`,
     `generate_promo`. Generative; output validated against the
     theme-pack and library-item schemas.
   - **Library.** `list_library_items`, `get_library_item`,
     `publish_library_item`. Create is generative (draft); publish is
     destructive (F6-10 on Downlink side).
   - **Schedule primitives.** `insert_schedule_row`,
     `remove_schedule_row`, `publish_schedule_window`. All
     destructive.

4. **Scope model tied to F6-10 policy.**

   - **Read-only and generative tools** run freely from the MCP
     client. "Generative" means "creates draft rows or asset files the
     operator reviews in Console before publishing" — no live-plant
     effect.
   - **Destructive tools** require owner-role + confirmation token
     same as Console. The MCP server exposes the confirmation-token
     step as a standard tool step: the client requests the destructive
     tool, receives a `confirmation_required` response with a token
     challenge, the labber confirms in Console (or in a localhost
     confirmation prompt), the client re-invokes with the token. The
     server refuses the destructive tool without a valid, unexpired
     token.
   - **Audit.** Every destructive tool invocation lands in the
     `history_event` ledger (ADR-011) with source `mcp`, tool name,
     arguments (redacted where sensitive), and outcome. Oob's audit
     stays in `oob-dac`; Downlink's audit stays in `dl-dac`. Cross-
     repo audit joining is out of scope.

5. **Validate-by-construction.**

   - Every tool that writes a structured row validates against the
     same server-side validators the Console uses (`oob-dac`
     configuration layer; `dl-dac` on Downlink). An invalid tool
     invocation returns the validator's structured error; the client
     can retry with corrections.
   - Every tool that produces an asset (splash, logo, bumper) validates
     against the theme-pack asset schema (ADR-013) before the asset is
     stored.

6. **Shared manifest schema.** The MCP tool manifest is **one schema**
   with two deployments. oob-po drafts the manifest in a shared docs
   location; Downlink picks it up unchanged for its own surface (ruling
   15). Shape (sketch; oob-po finalizes):

   ```jsonc
   {
     "tool_id": "generate_boot_splash",
     "scope": "oob",            // or "downlink"
     "destructive": false,       // F6-10 trigger
     "inputs": { ... json-schema ... },
     "outputs": { ... json-schema ... },
     "writes": [ "firmware_prefs.splash_bitmap_ref" ],
     "requires_confirmation": false,
     "audit_source": "mcp"
   }
   ```

7. **`oob-mcp` is a sibling crate** (ruling 10). Lives at
   `crates/oob-mcp/`, Rust, `tokio`-style async, serves the MCP
   protocol over localhost. Talks to `oob-dac` through the same admin
   API surface Console does; **no privileged backdoor** — the MCP
   server runs with a scoped admin-API credential, same confirmation
   tokens as a human Console user. On Downlink the parallel crate is
   `dl-mcp`.

8. **Agent-guard posture (AGENTS.md §14).** When the MCP server runs
   under a dev session (i.e., a contributor's agent-driven workflow),
   the agent-guard rules still bind the shell processes the session
   spawns. The MCP server itself is a plain daemon in operator use;
   the guard does not apply to end-user runtime.

9. **Credential posture.** The MCP server holds no GitHub credentials;
   it is a runtime component. ADR-003 reaffirmed: the running system
   opens no PRs. No model API keys are stored by the project; the
   labber's MCP client holds whatever credentials it needs.

## Consequences

- `crates/oob-mcp/` and (on Downlink) `crates/dl-mcp/` are new crates.
  CI tests cover the protocol surface and validator round-trips.
- The applet shell (ADR-005) and the MCP surface share origin per
  Marshal's ruling: adding a tool means adding an applet-surface entry
  point too, so the Console and the MCP client see the same
  affordances. The ADR-005 addendum in this batch records this
  coupling.
- F6-10 is reaffirmed by code in a new path: MCP destructive tools are
  not an escape hatch.
- The shared manifest schema lives in docs (owned by oob-po); any
  future divergence between Oob and Downlink tool surfaces is a drift
  finding.
- MCP integration does not change the running-system credential
  posture (ADR-003): no GitHub, no cloud API key stored by the
  project.

## Options considered

### Option A — Sibling `oob-mcp` crate + localhost-only default + F6-10 on destructive (SELECTED)

**Pros:** no cloud dependency; F6-10 reused; applet-shell origin
shared; validators reused; both repos see the same manifest.

**Cons:** small protocol surface area to maintain; the confirmation-
token UX requires Console (or a CLI companion later).

### Option B — Cloud-hosted MCP with per-install provisioning

Rejected: a cloud dependency in a hobbyist project; cross-tenant risk;
contradicts the running-system "no network credentials" posture
(ADR-003).

### Option C — Expose tools as a REST surface only; skip the MCP protocol

Rejected: loses the client-agnostic story (Marshal explicitly named
MCP); forces every tool to be rewritten into REST shape for every
client vendor.

## To revisit

- CLI companion for the confirmation-token flow when a labber runs
  headless (proposed: Console modal is primary; CLI is an enhancement).
- Whether the audit ledger grows a cross-repo correlation ID when both
  Oob and Downlink MCP servers participate in one scenario workflow.
- Whether any read-only tool should also be F6-10-gated (proposed: no;
  that blurs the destructive boundary).

## Action items

1. [x] Marshal accepted this ADR on 2026-12-11.
2. [ ] oob-po: draft the shared MCP manifest schema on the Oob side
   (ruling 15); Downlink picks it up when it stands up.
3. [ ] oob-architect: ADR-005 addendum names the MCP/applet shared-
   origin rule (same batch).
4. [ ] oob-dev-core (follow-up, not in this PR): the `oob-mcp` crate
   skeleton and the first read-only tool (`list_theme_packs`) as the
   smallest useful land.
