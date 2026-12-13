# Architecture

This is the architecture chapter of ADR-002 action 7. It describes how the
Oob software is put together, and it holds two kinds of page:

- **The decided architecture.** The runtime topology, the PHY pull seam,
  the insertion-budget traffic classes and the ADR-003 configuration
  layers, as ADR-002 and ADR-003 decided them. Such a page may describe
  parts that are decided but not yet built, and says which is which.
- **Crate internals.** Data models and the rules a crate enforces. These
  pages land in the same commit as the code they describe (AGENTS.md §3)
  and track it from then on.

The ADRs remain the decision records; pages here explain the result and
point back to them. Every other file in this directory is picked up as a
sub-chapter automatically.

- [Runtime architecture](runtime-architecture.md): the processes and
  libraries, the one command path, the deployment split, the PHY pull seam,
  the traffic classes, the configuration layers, and what is built so far.
  Start here.
- `oob-dac-store.md`: the oob-dac sqlite store (one file, per-table
  durability classes, the outbox, migrations).
- `oob-dac-command.md`: the oob-dac command layer (the §11 catalog and Define
  Operations, targeting, the status lifecycle, campaign pacing as per-PDU
  release times, the sole path to the scheduler).
- `oob-dac-policy.md`: the oob-dac policy layer (roles, the destructive
  classes, confirmation tokens, the dry-run default, the sacrificial-only CDL
  lock, the audit log).
- `oob-dac-config.md`: the oob-dac configuration store (the five object
  kinds, revisions, rollback, the journal, the validation hook, units, the
  first-run seed).
- `downlink-seam.md`: the on-the-wire shapes for the Downlink seam
  (ADR-006) — the elementary-stream program feed, the three library and
  listings transports (JSON/HTTPS, file-drop/rsync, FTP), the Oob-side
  lineup/VCM/brand-skin read-only mirror, and the R12 local-file
  snapshot cache that keeps VueGuide+ and the Prevue renderer running
  when the feeds are unreachable.
- `console-communication-needs.md`: proposed information, credential,
  freshness and failure-state needs for Oob Console and Downlink Console
  across the accepted seam; field-level wire reconciliation remains open.
