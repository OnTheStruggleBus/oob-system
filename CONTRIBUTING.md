# Contributing to Oob

Oob is a faithful software reproduction of a GI/Motorola cable headend, built to bring real DCT2000-class set-top boxes back to life on a closed lab plant.

This file is for people contributing development work, usually with their own AI agent (Claude Code, Codex, Cursor, Gemini CLI, Kimi Code, or similar). It is the quick-start. [`AGENTS.md`](AGENTS.md) is the full operating contract, and where this file and `AGENTS.md` disagree, `AGENTS.md` wins for how work is done.

## 1. Read first

- [`AGENTS.md`](AGENTS.md): the process. Stage gates (§1), evidence and box-as-oracle (§2), same-commit docs (§3), reviews and PRs (§6), the role roster and workflow (§13, §14).
- The role file for the work you are doing, under [`.github/agents/`](.github/agents/README.md). The roster and the project board rules are in [`.github/agents/README.md`](.github/agents/README.md).
- The three documents that AGENTS.md §0 requires before your first task, all in [`docs/`](docs/):
  1. the [project overview](docs/mini-headend%20Project%20Overview%20—%20Faithful%20Lab%20Reproduction.md), for orientation;
  2. the [stage gates](docs/Project%20Milestones%20&%20Stage%20Gates%20—%20mini-headend.md), the operating contract;
  3. the workstream document(s) for your work: the [reproduction plan](docs/Oob%20Reproduction%20Plan%20—%20mini-headend.md) (W1–W8), the [Console spec](docs/Management%20Console%20Specification%20—%20Oob%20Console.md) (C0–C5), or the [interconnect spec](docs/Remote%20Service%20Delivery%20Specification%20—%20Interconnect%20(Stretch%20Goal).md) (R0–R5, post-M6 only).

**Setting up your computer:** the [Setup Guide](docs/Setup%20Guide.md) installs the tools and lists every check. Its first part says what can be run today. If you use an AI agent, do section 2 below before the agent runs anything.

## 2. Set up the agent guard first

Do this before your agent runs a single shell command in this repo.

[`ops/agent-guard.py`](ops/agent-guard.py) is a command guard for agent shells. It blocks commands that merge or approve PRs, change repository settings, read the `gh` token, force-push, push to `main`, or edit the guard itself. Use your own GitHub account for commits and PRs. Your agent uses your own login with only the access needed for its task. Keep Marshal's credentials with Marshal. The guard is the agreed baseline (AGENTS.md §14).

The guard is wired per tool, and the hook files are committed:

| Tool | Hook file |
| --- | --- |
| Claude Code | `.claude/settings.json` |
| Cursor | `.cursor/hooks.json` |
| Gemini CLI | `.gemini/settings.json` |
| Codex | `.codex/hooks.json` |
| GitHub Copilot CLI / cloud agent | `.github/hooks/agent-guard.json` |
| Kimi Code | user-level only (see below) |

Most tools ask you to trust the folder or review its hooks (for example with `/hooks`) before project hooks run. Accept that review. If you decline, you have only the written rules.

Kimi Code reads hooks only from its user-level config, so run this once from the repo root:

```sh
uv run --python 3.12 python3 ops/install-agent-guards.py
```

It adds the entry from `ops/agent-guard.kimi.toml` to `~/.kimi-code/config.toml`. Re-running it updates the entry.

### Other platforms (wire the guard yourself)

These platforms are not yet in the committed hook set (AGENTS.md §14), so they are not enforced by CI's `agent-guard` job. Wire the guard locally anyway. It is still the baseline. A future AGENTS.md update may add them.

For any tool with a pre-command or pre-shell hook, the call is the same, and it is stable:

```sh
python3 ops/agent-guard.py --check "<command>"   # exit 0 allows; exit 2 blocks, reason on stderr
```

The entry point differs by tool. The paths below are where to look, not verified file paths. Consult each tool's hook or config documentation for the exact file. Getting a path wrong is worse than being under-specific.

- **Grok CLI / Grok Code (xAI).** Add the call to the tool's pre-command hook configuration. Consult the tool's hook/config documentation for the exact file.
- **Qwen Code (Alibaba).** Add the call to the tool's pre-command hook configuration. Consult the tool's hook/config documentation for the exact file.
- **Windsurf (Codeium).** Add the call to a workspace or settings-level hook for shell commands, if Windsurf exposes one for your version. Check its documentation.
- **Aider.** Aider has no pre-shell hook that this file can confirm. If your setup routes Aider's shell commands through a wrapper, call the guard from that wrapper. Otherwise, consult Aider's documentation (`aider.conf.yml` and its command options) before assuming any enforcement.
- **Continue (continue.dev).** Add the call to the shell-tool wrapper if Continue provides one. A system-prompt instruction alone is not enforcement, so prefer a tool-level hook where the docs describe one.
- **Zed AI / Zed Agent.** Look for a command or tool hook in Zed's agent settings and documentation. Do not assume a command-palette entry is a hook.

Where a platform offers no hook at all, the guard does not run for that tool. You are then relying on the written rules in AGENTS.md §11 and §14 alone, and you should say so in your PR description.

Two things to know:

- The guard is best effort, not a sandbox. Pattern matching can be evaded on purpose. It stops mistakes and casual misbehaviour. Do not treat it as a security boundary.
- Do not disable it, edit it, or edit the hook files. CI's `agent-guard` job runs `python3 ops/agent-guard.py --self-test` and `python3 ops/check-agent-hooks.py`, which check that every committed hook is wired, enabled, and blocks a merge. A PR that weakens the guard or its hooks is a drift finding.

If your tool has a pre-command hook but is not in the table, call `python3 ops/agent-guard.py --check "<command>"` from it (exit 2 means blocked). See the header of `ops/agent-guard.py` for details.

## 3. Claim a Ready issue

Work comes from the private [Oob-CHE project board](https://github.com/users/OnTheStruggleBus/projects/3). Marshal can grant your GitHub account read access to the board. The upstream issue records the claim, acceptance criteria, blockers, evidence, and PR links. If your account or tools cannot read the board, ask scrum for a Ready issue and follow it there. Project write access is for coordination roles.

**Marshal sets milestones and feature scope.** Anyone can suggest a feature on an upstream issue. Only Marshal, as repository and project owner, can authorize a milestone, a new feature, or a material change to either. The PO can shape authorized features into issues, and any contributor with a confirmed claim can implement them. Before a feature enters **Ready** or is claimed, its issue must link to Marshal's GitHub issue or comment giving explicit authorization, or carry a record of his explicit direction. There is one exception: a pull request that only adds an OOB transmitter radio to the project's list needs no authorization beforehand, because his merge is the authorization. Software for that radio still needs his authorization first (AGENTS.md §0 and §1). An agent post under Marshal's GitHub login needs that same evidence of owner direction. Routine fixes, docs, and maintenance follow normal intake when they stay within existing scope.

Look for an unclaimed **Ready** issue. Comment on it with your GitHub handle, the dev role if using an agent, and the components or paths you expect to touch. The scrum master checks for dependencies, existing claims and overlapping work, then records the assignee or named claim and moves the card to **In progress**. Start implementation after that confirmation. Record any scope change, blocker, handoff, or release of the claim on the issue.

Each workstream runs one active implementation at a time. For Slices C and D, Marshal ruled on 2026-11-23: "One Slice C (oob-mux/oob-msg) issue and one Slice D (oob-dac) issue may run in parallel; issues touching the same crate still run one at a time." That applies once G1 entry opens; it does not let the work start earlier. Work that shares a crate, files, or an interface is sequenced together. Gate and dependency rules apply before a claim is confirmed. **Backlog** and **Blocked (entry criteria)** work needs its status resolved before anyone starts it. See the [board workflow](.github/agents/README.md).

If the issue touches crate boundaries, wire formats, the PID plan, or the API surface, and it has no architect design note yet, do not just start. Ask the architect role on the issue, or wait for Marshal to route it (AGENTS.md §14, step 3).

Check the gate on every issue. The gate plan in [`docs/Project Milestones & Stage Gates — mini-headend.md`](docs/Project%20Milestones%20&%20Stage%20Gates%20—%20mini-headend.md) is the only sequencing authority (AGENTS.md §1, rule 3).

## 4. The role you act as

You can write changes yourself or work with your own agent. An agent acts as one role for the task (AGENTS.md §13). Contributors use their own GitHub identity in either case.

- Add an `Oob-Role:` trailer to each agent commit. Use the role that did the work, such as `oob-dev-core`, `oob-dev-rf`, or `oob-dev-console`. Use `orchestrator` for the main session that routes work between roles, or `oob-bench` when that session is a bench session (AGENTS.md §14).
- For each non-merge commit written directly by a human and carrying no role trailer, record `<sha> → @<github-login>` under **Review routing**. Missing author attribution is a review finding.
- Reviewers check the trailers and human author mappings against `git log --no-merges`. A reviewer and the reviewing role must be independent of the work (AGENTS.md §6, rule 2).
- If you launch subagents, use the launcher that matches the step in `.claude/agents/<role>.md` or `.codex/agents/<role>.toml`. Each subagent run keeps one role.

## 5. Branch, build, commit

Use a fork by default. Create a separate branch from the current upstream `dev` for each claimed issue. Use a separate checkout or worktree when running parallel tasks. Branches are `<type>/<short-slug>`, where the type is one of `feat/`, `fix/`, `docs/`, `test/`, `chore/`, `ops/`, or `lab/`. Including the issue number makes a branch easy to find.

In a clone of your fork, `origin` is your fork and `upstream` is Oob. Add the upstream remote once, then branch from its current `dev`:

```sh
git remote add upstream https://github.com/OnTheStruggleBus/oob-system.git
git fetch upstream dev
git worktree add -b feat/123-short-slug ../oob-123 upstream/dev
```

If you have unlocked git-crypt, `git worktree add` fails; use a [separate locked copy](docs/Setup%20Guide.md#unlocking). Never add files under `lab/captures/box/`, `lab/keys/` or `lab/firmware/` from a locked copy: git stores them [readable, without an error](docs/Setup%20Guide.md#the-trap-a-locked-copy-does-not-encrypt).

Build and commit in the new worktree. Push the topic branch to your fork with `git push -u origin feat/123-short-slug`. If Marshal has granted you upstream write access, you can push an individual topic branch to upstream and use the same PR flow. Changes to shared `dev` and `main` go through reviewed PRs.

**Commit messages** use a conventional prefix with the project flavour:

```text
feat(oob-mux): DCII CA descriptor on PMT for GI CA_system_id

implements F4-6
Oob-Role: oob-dev-core
Co-Authored-By: <your model's name> <its noreply address>
```

Examples of the prefix: `feat(oob-mux): …`, `fix(oob-msg): …`, `docs: …`, `lab(exp): …`, `ops(lineup): …`. Reference findings and open items by ID, for example `implements F4-6` or `refs O13`.

**Same-commit docs.** A change and its documentation land in the same commit (AGENTS.md §3). "Docs later" is not accepted.

**Evidence.** A claim about box behaviour needs a capture under `lab/captures/`, referenced from the commit or PR. A claim without a capture is not evidence (AGENTS.md §2). Each experiment is a commit.

**Before you push**, run the checks in the [Setup Guide](docs/Setup%20Guide.md#run-the-checks). It has the command for each one, what you should see, and the name of the same check on the pull request. Turning on pre-commit is optional and is [explained there too](docs/Setup%20Guide.md#extra-tools-only-if-you-want-them).

The required CI jobs are the named checks in AGENTS.md §6, rule 6. They run on both feature PRs to `dev` and roll-up PRs to `main`. Contributor PRs use GitHub-hosted runners. If GitHub holds a fork workflow for approval, flag the pending run on the issue for Marshal.

`ops/docs-summary.py --check` fails on a stale `docs/SUMMARY.md`; run `python3 ops/docs-summary.py` to rewrite it. `ops/docs-facts.py` checks prose against [`docs/facts.yaml`](docs/facts.yaml). If it flags a true false positive, allowlist it in `ops/docs-facts.toml` with a reason. Do not silence it by rewording the fact.

## 6. Open the PR

Open a PR with base `OnTheStruggleBus/oob-system:dev` and your topic branch as the head. In the GitHub UI, use **compare across forks** for a fork branch. Put `Refs #123` or the upstream issue link in the description so the issue stays open for the roll-up and gate review. Fill in **all** of [`.github/pull_request_template.md`](.github/pull_request_template.md) (AGENTS.md §6, rule 4). Its sections include:

- **In plain words**: what changes, what to do, whether it is safe and whether it is ready, for someone at the bench (AGENTS.md §6).
- **Summary**: what the PR does, in operator-visible terms.
- **Gate / Workstream**: the gate and workstream served, and the board item.
- **Branch and integration**: the PR type and any shared files, interfaces or dependencies.
- **Findings & open items touched**: `implements F…`, `refs O…`, or `none`.
- **Evidence**: links to captures and the harness log, or `n/a`.
- **Docs (same-commit rule)**: the docs checklist.
- **Test evidence**: nextest, clippy, fmt, cargo-deny, and CI status.
- **Safety declarations**: see section 9.
- **Review routing (required before merge)**: the authoring role or human authorship, the issue, the assigned reviewer and PO accounts, the required review links, and any commits without an `Oob-Role:` trailer.
- **Disputed findings**: finding ID plus reason, or `none`.
- **Merge readiness**: the merge checklist.

**Which branch.** Target `dev`. It is the repository's default branch, and feature PRs merge there. Work reaches `main` later, in a reviewed rollup. Direct-to-`main` maintenance PRs are only for work Marshal explicitly designates. Every feature PR needs a record of Marshal's authorization before merge. Docs-only typo fixes follow the light review path in AGENTS.md §6.

## 7. Reviews

Human-authored and agent-assisted PRs follow the same review rules. Two roles review PRs, each with its own lens (AGENTS.md §6, rule 2):

- **oob-qa** reviews for bugs and fixes: correctness, tests, the evidence rule, safety declarations, regressions.
- **oob-architect** reviews for drift: divergence from the docs, `AGENTS.md`, ADRs, crate boundaries, wire-format status, and naming.

Verify that the linked reviews came from the assigned reviewer accounts and name the reviewed PR head SHA. The reviews must stay current as the base advances. After a new commit, get fresh reviews unless the base-only update exception in AGENTS.md §6, rule 3 applies. Findings are answered by pushing commits that cite each finding, or by disputing one in the PR description's **Disputed findings** section.

Only oob-qa and oob-architect comment on PRs. Other roles and contributors do not. You never approve your own PR, and you never review your own work.

## 8. Integration and gate review

Marshal's merge is the approval. Agents, and contributors working through agents, do not:

- merge a PR, run `gh pr merge`, or call the merge API,
- approve a PR or call the approve endpoints,
- write, edit, move, or remove a `waived by Marshal` line in a PR description,
- create `gate/gN` tags, disposition findings, or move a card to **Done**.

Gate tags, dispositions, and the **Done** column stay with Marshal (AGENTS.md §1, §6, §11).

The assigned PO account posts acceptance on the linked issue. The comment links the feature PR and its exact accepted head SHA, and records the outcome against the acceptance criteria and supporting evidence. Link that comment in the PR and verify its author and revision. New heads require fresh acceptance unless the documented base-only exception in AGENTS.md §6, rule 3 confirms an unchanged diff. Material scope changes also require renewed authorization from Marshal. For a PR with no issue (Marshal's direct request), his merge is the acceptance (AGENTS.md §12, §14 step 8).

When a feature PR has passing checks, current reviews, and PO acceptance, Marshal integrates it into `dev` with a merge commit. Scrum records the integrated PR and commit on the issue and keeps the card in **In review**. The reviewed rollup accounts for every integration in the selected `dev` range. It links the issues, feature PRs, accepted heads, PO decisions, and integration commits, then reconciles accepted scope with the final tree, including any change that was superseded or reverted. Marshal uses a merge commit for the rollup. Scrum moves a card to **Gate review** once its accepted scope is present in `main`. **Done** follows Marshal's gate decision.

## 9. Hard safety rules

Read these every time. They have legal weight (AGENTS.md §7).

- **Closed plant, always.** RF lives in terminated coax. Use a dummy load first on every new transmit path, and run a leakage sweep before connecting the plant. OOB carriers sit in the FM broadcast band (the OOB carriers at 104.2, 107.75 and 107.40 MHz), so shielding and termination are policy. A hub or bench that radiates gets shut down.
- **Destructive box operations default to the sacrificial unit.** That covers code download campaigns, cold initialize, and flash write-back. Each needs typed confirmation from Marshal first. State exactly what will happen, then wait for an explicit yes.
- **Flash recovery before download.** No download enable until a dump and a verified restore work by two routes (TL866 and 68k BDM). The recovery path (D0) is verified before any fleet box is touched.
- **Keep firmware private.** Firmware, flash dumps and copied proprietary source material stay outside the public repository, including encrypted copies. A separate private intake for designated researchers is planned. Public cleanroom research may describe non-sensitive facts in original language. Keep keys and box-identifying captures in the approved encrypted tier or private storage. Reference them by path only (AGENTS.md §5). gitleaks runs in CI.
- **No real broadcaster content.** Playout uses self-authored loops and authored listings only.
- **CPSC 02-227 cord check on every box.** Never power an unchecked box.

## 10. Not permitted, even if asked

- Declaring a gate passed, or dispositioning a review finding.
- Bypassing paywalls or fetching restricted documents such as SCTE 55-1. Flag the need to Marshal as an open item (AGENTS.md §11, open item O7).
- "Improving" period-authentic behaviour: guide redraw lag, carousel freeze on outage, `E 01` on OOB loss. These are fidelity targets (AGENTS.md §8).
- Starting work whose gate entry criteria are unmet (AGENTS.md §1, rule 3).
- Pushing directly to `dev` or `main`. Docs-only typo fixes also go through a PR (AGENTS.md §6).
- Giving surplus-hardware finds any planning weight. They are opportunism only, never a schedule assumption (AGENTS.md §11).
- Editing or removing a `waived by Marshal` line.
- Weakening the agent guard or its hooks, or running anything that does (AGENTS.md §14).
- Touching live cable plant, licensed services, or anyone else's content.

## 11. Where to go when stuck

- **Work questions**: comment on the issue and ping Marshal there. Do not start a card that is not in **Ready** to find out.
- **Agent guard or hook trouble**: `ops/agent-guard.py` and `ops/check-agent-hooks.py` are the authoritative source. Read them rather than guessing. The guard's header describes each tool's payload. CI's `agent-guard` job shows exactly what is checked.
- **Process questions**: [`AGENTS.md`](AGENTS.md), then [`.github/agents/README.md`](.github/agents/README.md).
- **Anything in this file that disagrees with `AGENTS.md`**: `AGENTS.md` wins. Open a docs fix PR.
