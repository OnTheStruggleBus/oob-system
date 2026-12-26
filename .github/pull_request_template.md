<!--
Oob pull request — every declared feature requires the oob-qa (bugs) and
oob-architect (drift) reviews, current per AGENTS.md §6 rule 3, then
Marshal merges; his merge is the human approval (AGENTS.md §6). Fill
every section; an incomplete PR is not reviewable. Delete nothing from
this template.
-->

## In plain words

<!-- For someone at the bench (AGENTS.md §6). Short sentences, everyday words. -->

- **What changes for you:**
- **What you need to do:** <!-- or "nothing" -->
- **Is it safe:** <!-- RF, boxes, data. Say plainly if nothing transmits. -->
- **Is it ready:** <!-- yes, or what is still missing -->

## Summary

<!-- What this PR does, in operator-visible terms. One paragraph. -->

## Gate / Workstream

<!-- e.g., Gate: G1 · Workstream: W3 · Track: E1 · Board item: #NN -->

- Gate:
- Workstream / track / phase:
- Board item link:

## Branch and integration

<!-- Feature work targets dev. Rollups target main.
For feature and rollup PRs, use Refs #N for each canonical issue. -->

- PR type: <!-- feature → dev / rollup → main / main → dev sync / direct → main -->
- Source issue or authorized exception:
- Feature scope authorization: <!-- link Marshal's issue, comment, or
     explicitly attributed instruction, including material scope changes.
     A rollup may link the authorization through each feature PR.
     Write n/a for routine bug fixes, chores, or syncs outside feature scope. -->
- Shared files, interfaces and dependencies: <!-- or none -->
- Rollup records: <!-- n/a outside rollups. Record the prior promoted or
     initial verified dev baseline, frozen snapshot SHA, and target main SHA.
     Verify the rollup branch has only the snapshot and base-only merges
     and its resulting tree matches the clean automatic merge. Account for
     the complete dev first-parent range, including non-feature entries.
     List issues, feature PRs, accepted heads, merge SHAs, PO acceptance
     links, ancestry, and evidence for retained, replaced, or withdrawn
     scopes in the proposed final main tree. Link owner authorization and
     the fresh PO decision for any changed scope. -->
- Sync records: <!-- n/a outside syncs. Verify the upstream main source and
     dev base SHAs and their ancestry. Record expected and actual trees for
     a clean merge or the reviewed resolutions and deviations for a
     conflicted merge. Verify accepted dev scope survives and cite owner
     authorization and the fresh PO decision for any changed scope. -->

## Findings & open items touched

<!-- e.g., "implements F4-6", "refs O13", "partially unblocks G1 entry (E1)".
Write "none" if none. Undispositioned findings must be named if the PR
implements their delta. -->

## Evidence

<!-- Box-visible claims: link capture files under lab/captures/ and the
harness commit log. No capture = not evidence = do not claim it.
Write "n/a — no box-visible claims" if none. -->

## Docs (same-commit rule)

- [ ] Documentation updated in this PR (mdBook links valid)
- [ ] `cargo doc` builds with warnings denied for touched crates
- [ ] `openapi.json` regenerated if the admin API surface moved
- [ ] Runbook entry included if this PR closes a gate-relevant chapter

## Test evidence

- [ ] `cargo nextest` green (new/changed code has tests)
- [ ] clippy / fmt / cargo-deny green
- [ ] Schema + lineup-consistency CI green (if `ops/` touched)
- [ ] Canary impact assessed (post-M1): no expected regression

## Safety declarations

- [ ] No secrets, dumps, or key material in plaintext (git-crypt tier respected)
- [ ] No destructive box operation in this PR — **or** typed confirmation
      from Marshal is linked and the run targets the sacrificial box
- [ ] RF plant untouched — **or** dummy-load-first + leakage sweep log attached
- [ ] No live-plant, licensed-service, or third-party content involved

## Review routing (required before merge)

<!-- AGENTS.md §6 rule 2: only oob-qa (bugs + fixes) and oob-architect
     (drift) review and comment on PRs. Reviewers and their human
     operators must be independent of the changes under review.
     For rollups, check authorship in the cumulative diff. -->

- Contributor GitHub login:
- Authoring role (if using an agent): <!-- oob-dev-core / oob-dev-rf / oob-dev-console / oob-architect / … -->
- Issue: <!-- Refs #NN -->
- Assigned reviewer logins: <!-- QA and architect, or the assigned combined reviewer -->
- Assigned PO GitHub login: <!-- or n/a with basis -->
- Verified review links and exact reviewed head: <!-- verify assigned comment authors -->
- [ ] oob-qa — bug review at head SHA, no findings standing (or the architect's combined review, if oob-qa authored this PR)
- [ ] oob-architect — drift review at head SHA, no findings standing (or QA's combined review, if oob-architect authored this PR)
- Commits without an `Oob-Role:` trailer, excluding merge commits (`<sha> → <role or human login>`): <!-- "none" -->

## Disputed findings

<!-- AGENTS.md §6 rule 2: the authoring role contests a review finding
here (finding ID + reason), never as a PR comment. The reviewer withdraws
or holds it at its next review (editing this section triggers that
re-review). Only Marshal can waive a held finding, by writing
"waived by Marshal" against it here before merging. Agents never write or
edit a waiver line, except the orchestrator recording Marshal's waiver
quoted verbatim with the date (AGENTS.md §6 rule 2, §11). Write "none" if
none. -->

## Merge readiness

- [ ] Required reviews (AGENTS.md §6 rules 2–3) **completed and current** with no findings standing unless waived by Marshal
- Base-only merges since the last review (orchestrator, §6 rule 3): <!-- "none", or target branch and merge SHAs with byte-identical PR diff confirmed -->
- [ ] Linked PO acceptance from assigned account names the feature PR and accepted head SHA (or all feature acceptances for a rollup), or n/a for a sync without scope changes or Marshal's direct request with no issue
- [ ] Required hosted checks passed and the PR is up to date with its target branch
- [ ] Ready for Marshal to merge
- [ ] Definition of done (AGENTS.md §12) met

<!-- Agents do not approve, merge, or self-review. Marshal merges. -->
