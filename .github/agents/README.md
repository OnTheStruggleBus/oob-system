# Oob Agent Roster & Project Board

Nine role agents serve this repo. Each `.agent.md` file in this directory
defines one role's scope, rules, and handoffs; `AGENTS.md` at the repo
root is the shared operating contract (stage gates, evidence rules,
closed-plant doctrine) that every role inherits.

## Roster

| Agent | Role | Owns |
| --- | --- | --- |
| `oob-architect` | Architect | Crate boundaries, O4 protocol doc as code, design truth vs manuals, gate packs (technical) |
| `oob-pm` | Project manager | Board, gate calendar, dependency map, risk register, buy list, disposition ledger |
| `oob-po` | Product owner | Backlog, stories, acceptance criteria, fidelity targets (census-defined), open items O1–O13 |
| `oob-dev-core` | Core developer (Rust) | `oob-dac`, `oob-mux`, `oob-msg`, `oob-cdl`, `oob-playout`, `oob-starfone`, `oob-guide` |
| `oob-dev-rf` | RF/bench developer | Flowgraphs, SDR roles, F3-7 RF chain, SEM integration, closed-plant discipline |
| `oob-dev-console` | Console developer | Oob Console SPA (Vite/TS/pnpm), API-first, journeys C0–C5 |
| `oob-qa` | QA / verification | Capture rig, canary, evidence rule, verified-status promotion, drills |
| `oob-scrum` | Scrum master | Ceremonies, board flow, blockers, rule protection, gate-review logistics |
| `oob-expert` | Research desk | Manuals, specs, patents, community art, part decodes, surplus watch — cited notes only |

Routing rule: pick the role whose "owns" column matches the task. A task
spanning roles gets handed off explicitly per each file's Handoffs
section — never silently absorbed.

**Roles build, and run as subagents.** Each role has a Claude Code
subagent in `.claude/agents/<role>.md` that loads `AGENTS.md` and this
role file. A parallel Codex launcher set lives in
`.codex/agents/<role>.toml` (all nine roles), each a thin launcher that
mirrors the matching `.claude/agents/` file. The orchestrating session hands each step of the AGENTS.md §14
workflow to its role: PO shapes issues, PM builds the board, architect
designs before `Ready`, scrum confirms the claim, a dev subagent
builds one issue per run, QA and the architect review, and PO accepts
on the issue. Only **oob-qa** (bugs and fixes) and **oob-architect**
(drift) comment on PRs.

## The Oob project board

Development work flows through [Oob-CHE](https://github.com/users/OnTheStruggleBus/projects/3),
the private upstream GitHub Projects board. Track each feature on one
canonical issue card and link its feature and rollup PRs on that issue.
If you cannot see the project, ask scrum to confirm **Ready** on the
public upstream issue before claiming it.

**Custom fields**

| Field | Type | Values |
| --- | --- | --- |
| Gate | single select | `G0.5`, `G1`, `G2`, `G3`, `G4`, `G5`, `G6`, `post-G6` |
| Workstream | single select | `W1`–`W8`, `E1`–`E4`, `C0`–`C5`, `R0`–`R5`, `ops` |
| Item type | single select | `experiment`, `feature`, `docs`, `finding`, `research`, `chore` |
| Evidence | single select | `n/a`, `needed`, `captured`, `verified` |

**Columns**

1. **Backlog** — refined, acceptance criteria present (PO's bar).
2. **Blocked (entry criteria)** — first-class state; the blocker is named
   in the issue (e.g., "needs D0 verified restore", "needs O7").
3. **Ready** — gate entry criteria and applicable design sign-off met.
   PM verifies that each feature has Marshal's authorization for the
   scope described on the issue. Contributors request claims here.
4. **In progress** — scrum confirmed the issue claim and the contributor
   is building or addressing findings.
5. **In review** — feature PR and evidence are ready for review. After
   Marshal merges the feature PR, scrum links its merged PR and SHA on
   the issue and keeps the card here until the rollup reaches `main`.
6. **Gate review** — the work is on `main` and queued for Marshal's
   PASS / PASS-WITH-DELTAS / HOLD. Pending dispositions can start here.
7. **Done** — gate-passed only. Only Marshal moves cards here.

### Claim and handoff

1. Request a claim on an unassigned **Ready** issue. Give your GitHub
   login, role if using an agent, expected files or crates, shared
   interfaces or bench needs, and dependency issues. This is also the
   claim path for contributors without Projects write access.
2. Scrum checks eligibility and overlap, verifies the feature's
   owner authorization and scope on the issue, then confirms a single
   named human owner and moves the card to **In progress**. A
   contributor starts after that confirmation. If an older feature
   has no authorization on record, obtain it before confirming a new
   claim. If two claims overlap, scrum sequences them or asks the PO
   and architect to split the work before confirming both.
3. Keep one active issue per workstream. Independent workstreams may
   run in parallel. Within ADR-002's exception, one Slice C issue
   (oob-mux/oob-msg) and one Slice D issue (oob-dac) may run in
   parallel. Work that touches the same crate, overlaps changes to
   shared files or interfaces, or needs the same bench runs in
   sequence. Each concurrent issue has its own branch and checkout.
   Open feature reviews count against WIP until integration on `dev`;
   integrated items awaiting rollup remain visible in **In review**.
4. Keep branch, PR, evidence and blocker updates on the issue so scrum
   can mirror them on the board. If the scope changes or you need to
   hand off the issue, record the current branch, progress and next
   step there so scrum can confirm the new claim or release the card.
   Obtain Marshal's authorization before making a material change to
   feature scope. Routine fixes within that scope proceed normally.

**Labels (repo)**

- `gate:g0.5` … `gate:g6` — the gate an item serves.
- `ws:w1` … `ws:w8`, `track:e1` … `track:e4` — workstream/track.
- `finding:F3-1` … `finding:F4-8` — implements or is blocked by a review
  finding.
- `open-item:O1` … `open-item:O13` — tracks an ADR-001 open item.
- `evidence-needed`, `canary-red`, `blocked-entry`, `stretch`.

**Standing board rules**

1. Every issue names its gate. The gate plan (Milestones & Stage Gates
   §3) controls sequencing. Marshal alone authorizes creating or
   changing milestones, dispositions gates, and authorizes features
   and material feature scope changes. The PO can turn an authorized
   feature into a story. Suggestions can be filed on upstream issues.
   Link the owner-authored issue or comment, or record Marshal's
   explicit instruction with attribution. A post by an agent using
   Marshal's account is insufficient on its own.
2. A finding-implementing PR cites the finding ID in commit and PR text
   (e.g., `implements F4-6`).
3. Pending dispositions (today: ADR-001 approval (rev 8); r3–r6 were
   all accepted 2026-11-22) live as board items in **Gate review** until
   Marshal rules.
4. Canary red >3 nights: scrum master files the reopen item against the
   highest affected milestone the same day.
5. Stretch columns (`post-G6`) hold Interconnect/S3 items with no
   schedule weight; they never enter `Ready` early.
6. Marshal merges each feature PR to `dev` after required CI, current
   role reviews and PO acceptance on the issue. A PO rejection returns
   the card to **In progress**. Scrum moves it to **Gate review** after
   Marshal merges its rollup to `main`, or its direct-to-`main` PR
   under the cutover or maintenance rules. See
   [AGENTS.md §6](../../AGENTS.md#6-reviews-findings-pull-requests-and-commit-conventions)
   for rollup review and acceptance rules.
7. Use `Refs #N` on feature and rollup PRs to keep issue closure
   separate from integration. Keep merges and issue closures from
   triggering board status changes. Marshal sets **Done** after the
   issue's gate passes.

### Maintainer rollout

1. Merge the workflow policy into `main`. Compare the existing `dev`
   against `main` before opening the initial sync PR. Keep the two
   historical `dev` commits and synchronize using a merge commit.
   For the old Dependabot add/add conflict, retain the current
   `main` version and confirm the sync PR's tree matches `main`.
2. Verify hosted CI on a draft PR from a fork targeting `dev`. Apply
   the AGENTS.md §6 required CI baseline to `dev` once all checks report.
   Require up-to-date PRs and Marshal-only merges. Block force pushes
   and branch deletion. Allow merge commits only for PRs into `dev`.
   Keep merge commits enabled on `main` for rollups. Marshal
   configures protection and approves fork CI where
   GitHub requires it.
3. Grant named contributors read access to the private project.
   If changing project visibility, review the existing board contents
   before making it public. Keep public upstream issues as the fallback
   for contributors without board access. Disable project automations
   that move closed issues or merged PRs to **Done** if enabled.
   Disable any PR auto-add that duplicates canonical issue cards.
   Open feature claims on `dev` once
   [the cutover steps](../../AGENTS.md#branches-and-rollups) are complete.
