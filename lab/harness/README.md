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

Writes `lab/captures/auth-smoke/<YYYY-MM-DDTHHMMSSZ>/verdict.json`. For a
try-out, add `--captures-root /tmp/oob-mock` so that no files are left in the
repository.
`--mock-capture` (or `OOB_HARNESS_MOCK_CAPTURE=1`) makes the whole run a
**mock run**. The inject goes to the mock admin API, the captures are the
pre-canned fixtures under `lab/harness/fixtures/auth_ocr/`, and
`verdict.json` records `"mock": true`. The two halves are never mocked
separately, and nothing falls back to a mock.

Without the flag, the runner needs a real inject. Today that always ends
as INCOMPLETE, because the admin API client (#27) does not exist yet. Any
capture files already in the run directory are not judged, since nothing
was injected.

### Exit codes

| Exit | Verdict | Meaning |
| --- | --- | --- |
| 0 | `PASS` | The predicate looked at the captures and said yes. |
| 1 | `FAIL` | The predicate looked at the captures and said no. |
| 3 | `INCOMPLETE` | Everything else: refused inject, missing or unreadable capture, unusable experiment file, bad predicate argument, internal error. The reason is on the `RESULT:` line or in `verdict.json`. |

If the experiment file itself is unusable, or the run directory cannot be
written, the reason is printed and there is no `verdict.json`.

The code is the verdict's even when the console is gone, such as a log
pipe that closed. `python3 -m lab.harness` on a Python that cannot load
the harness (older than 3.11, no `tomllib`) also exits 3. A usage error on
the command line exits 2.

## Seams

Per the oob-architect design note on #190 (comment #7826281725):

| Experiment kind | Seam | Why |
| --- | --- | --- |
| Operator-visible (lineup, unit, EMM, entitlement, campaign) | **`admin-api`** (oob-dac, #27) | Traverses the policy layer (F6-10) + command layer (F6-11). The harness exercises the operator surface. |
| Bit-level (raw PDU / section bytes, broken-but-interesting frames) | **`pull-seam`** (oob-mux, #15) | AF_UNIX contract-v1 pacer. Lab-mode-only. |

The runner refuses `pull-seam` unless `OOB_HARNESS_LAB_MODE=1` is set
(F6-11 / F6-10). The scaffold ships refusing stubs for both the real
admin API (#27 pending) and the real seam dial-in (#191). The mock admin
API drives the worked example, on an explicit mock run only. `pull-seam`
has no mock, so `--mock-capture` does not change its refusal.

## Experiment file (TOML)

See `lab/harness/experiments/auth_ocr.toml`. Required fields: `name`,
`description`, `[inject]` (seam + template + args), `[capture]` (kinds
+ timeout), `[predicate]` (name + args). Optional: `status_label`
(`documented` or `hypothesized`, default `hypothesized`), `fixtures`
under `[capture]`, which a mock run needs and which must hold a file for
every kind listed.

Types are checked, not converted: `kinds` is a list of names, `timeout_s`
a finite number above 0, and `args` tables hold JSON values. A predicate's
`needle` or `regex` must be a non-empty string, and `hashes` a list of
lowercase hex SHA-256 digests.

## Verdict JSON schema

`lab/captures/<experiment>/<YYYY-MM-DDTHHMMSSZ>/verdict.json` carries:

Each run gets its own directory. The name is the whole-second UTC
stamp above; if two runs share that second (or the same injected
clock), the later ones get a short `-NN` counter appended
(`<YYYY-MM-DDTHHMMSSZ>-01`, `-02`, …) so no run's `verdict.json`
overwrites another's (#227).

- `experiment`, `description`-free; `harness_version`; `commit_sha`
  (git HEAD at run start); `template_hash` (SHA-256, prefixed).
- `seam`; `started_at` / `finished_at` (UTC ISO-8601).
- `predicate` (`name`, `args`).
- `captures` (list of `{path, kind, sha256}` — repo-relative paths).
- `status_label` — `documented` or `hypothesized`. **Never
  `verified`:** promotion to `verified` happens only in a separate
  `oob-msg` catalog PR referencing a committed capture (AGENTS.md §5,
  F6-6 / F6-7). A mock run always writes `hypothesized`, whatever the
  experiment declares (#190 design note §4).
- `mock` — `true` for a mock run, else `false`. **A verdict with
  `"mock": true` is never box evidence.**
- `verdict` — `PASS` / `FAIL` / `INCOMPLETE`.
- `reason` — empty on PASS.

`harness_version` goes up when the shape or meaning of this file changes.
`0.2.0` added `mock`. A `0.1.0` verdict has no such field, and that
version could mock the inject without saying so, so do not use one as box
evidence.

See `docs/runbook/2026-12-17-lab-harness-scaffold.md` for the walk-through.

## Non-goals

- Stream-level verification (tsduck analyze / #18 / F6-15) — a parallel
  box-free oracle, not this one.
- Promotion of catalog entries to `verified` — never the harness's job.
- Any live RF or box operation — closed-plant doctrine binds; the
  scaffold is box-free by construction.
