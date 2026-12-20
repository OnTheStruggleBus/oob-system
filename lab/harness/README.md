# lab/harness — capture/canary harness scaffold (#190)

The harness is the message-lab runner: it injects a template through one
declared seam, waits for the capture rig's outputs, evaluates a
predicate, and writes a `verdict.json` next to the captures. The verdict
vocabulary (`PASS` / `FAIL` / `INCOMPLETE`) and exit codes
(`0` / `1` / `3`) are imported from `flowgraphs/run_verdict.py` (#36)
rather than re-defined — the harness and the flowgraph runners must
agree.

Scaffold status: #190 (box-free, G0.5). The G1 real-box experiment
follow-up is #191.

## Run

```sh
python3 -m lab.harness lab/harness/experiments/auth_ocr.toml --mock-capture
```

Writes `lab/captures/auth-smoke/<YYYY-MM-DDTHHMMSSZ>/verdict.json`.
`--mock-capture` copies the pre-canned fixtures under
`lab/harness/fixtures/auth_ocr/` into the run directory; without it, the
runner waits for the real capture rig (#45) to drop files and times out
as INCOMPLETE if none appear.

## Seams

Per the oob-architect design note on #190 (comment #7826281725):

| Experiment kind | Seam | Why |
| --- | --- | --- |
| Operator-visible (lineup, unit, EMM, entitlement, campaign) | **`admin-api`** (oob-dac, #27) | Traverses the policy layer (F6-10) + command layer (F6-11). The harness exercises the operator surface. |
| Bit-level (raw PDU / section bytes, broken-but-interesting frames) | **`pull-seam`** (oob-mux, #15) | AF_UNIX contract-v1 pacer. Lab-mode-only. |

The runner refuses `pull-seam` unless `OOB_HARNESS_LAB_MODE=1` is set
(F6-11 / F6-10). The scaffold ships refusing stubs for both the real
admin API (#27 pending) and the real seam dial-in (#191); mocks drive
the worked example.

## Experiment file (TOML)

See `lab/harness/experiments/auth_ocr.toml`. Required fields: `name`,
`description`, `[inject]` (seam + template + args), `[capture]` (kinds
+ timeout), `[predicate]` (name + args). Optional: `status_label`
(`documented` or `hypothesized`, default `hypothesized`), `fixtures`
under `[capture]` for the mock path.

## Verdict JSON schema

`lab/captures/<experiment>/<YYYY-MM-DDTHHMMSSZ>/verdict.json` carries:

- `experiment`, `description`-free; `harness_version`; `commit_sha`
  (git HEAD at run start); `template_hash` (SHA-256, prefixed).
- `seam`; `started_at` / `finished_at` (UTC ISO-8601).
- `predicate` (`name`, `args`).
- `captures` (list of `{path, kind, sha256}` — repo-relative paths).
- `status_label` — `documented` or `hypothesized`. **Never
  `verified`:** promotion to `verified` happens only in a separate
  `oob-msg` catalog PR referencing a committed capture (AGENTS.md §5,
  F6-6 / F6-7).
- `verdict` — `PASS` / `FAIL` / `INCOMPLETE`.
- `reason` — empty on PASS.

See `docs/runbook/2026-12-17-lab-harness-scaffold.md` for the walk-through.

## Non-goals

- Stream-level verification (tsduck analyze / #18 / F6-15) — a parallel
  box-free oracle, not this one.
- Promotion of catalog entries to `verified` — never the harness's job.
- Any live RF or box operation — closed-plant doctrine binds; the
  scaffold is box-free by construction.
