# 2026-12-17 — lab/harness scaffold (#190)

The capture/canary harness landed as a box-free scaffold today. Marshal
authorized today's scope expansion ("Authorize all three") on the back
of the LibreSDR arrival and chose #190 as the first build. This entry
is the Marshal-style lab notebook — what was attempted, what broke,
lessons learned — written in the same commit as the code
(AGENTS.md §3 same-commit rule).

## Goal

Ship the message-lab runner from the Reproduction Plan: inject → capture
box state → log. One experiment per TOML file under
`lab/harness/experiments/`, one verdict JSON per run under
`lab/captures/<experiment>/<YYYY-MM-DDTHHMMSSZ>/` (a short `-NN` counter
is appended when two runs share a whole second, so neither verdict is
lost — #227). Vocabulary and exit
codes shared with `flowgraphs/run_verdict.py` (#36), not re-invented.

## What was attempted

1. **Inject-seam selection.** The runner declares one seam per
   experiment; the oob-architect design note on #190 (comment
   #7826281725, 2026-12-17) fixed the default as `admin-api` (the
   oob-dac admin API, #27) and left the `pull-seam` (oob-mux AF_UNIX
   pacer, #15) as lab-mode-only. `OOB_HARNESS_LAB_MODE=1` is the
   environment gate; without it, `pull-seam` injects refuse with a clear
   message that mirrors what the real adapter will do once it dials
   oob-dac to confirm `lab_mode=on` (F6-11 / F6-10).
2. **Mock admin API** for AUTH. Three verbs the architect named:
   `POST /units/{serial}/auth`, `GET /units/{serial}/state`, and
   `GET /audit?op=auth&since=…`. The mock returns canned responses
   sufficient to drive the worked example; the real client will read
   `OOB_HARNESS_ADMIN_BASE_URL` once the oob-dac PR lands. If `#27`
   lands without those verbs, that is an oob-dac follow-up — the
   harness never dials around the policy layer.
3. **Mock capture reader.** Copies pre-canned fixtures from
   `lab/harness/fixtures/<experiment>/` into the per-run directory
   before reading. Three capture kinds are first-class:
   `front-panel-ocr`, `front-panel-composite`, `rs232`. The real rig
   (#45) drops the same filenames into the same path shape; the real
   reader re-uses this class without the fixtures copy.
4. **Predicate registry.** Three builtins — `ocr_contains`,
   `rs232_matches`, `composite_hash_in` — kept tiny on purpose. New
   predicates register by `register(name, fn)`.
5. **Verdict writer.** Imports `PASS`/`FAIL`/`INCOMPLETE` and the exit
   map from `flowgraphs/run_verdict.py` via `sys.path` (the flowgraphs
   dir is not a Python package, by design — the GRC tooling writes
   `qpsk_oob_tx.py` next to the versioned runner). The `sys.path` shim
   is the pattern already used by `flowgraphs/tests/`.
6. **Worked example.** `auth_ocr.toml` — AUTH injection via admin-api,
   OCR contains `AUTH`. Fixtures under `lab/harness/fixtures/auth_ocr/`
   are self-authored, labelled `hypothesized`, and documented as
   non-box-derived in their README.

## What broke (and the fix)

- **Relative imports under `unittest discover`.** The first pass used
  `from . import _support`, which worked only when the tests were
  loaded as a package. `python3 -m unittest discover -s
  lab/harness/tests` loads them bare. Dropped the relative shim and
  prepended `sys.path` in each test file — the same pattern
  `flowgraphs/tests/test_oob_pull_source.py` uses. 33 tests pass.
- **`flowgraphs/` import.** Adding `flowgraphs/__init__.py` would turn
  the dir into a package, but the GRC tooling writes
  `qpsk_oob_tx.py` into that directory and the flowgraphs' own tests
  already use a `sys.path` shim. Followed that pattern in
  `lab/harness/verdict.py` — no change to `flowgraphs/`, no risk to
  the `flowgraphs (python)` or `flowgraphs (gnuradio)` CI jobs.

## Lessons

- **The harness never writes `verified`** (F6-6 / F6-7). The
  experiment schema refuses `status_label = "verified"`; the runner
  writes only `documented` or `hypothesized`. Promotion is a separate
  `oob-msg` catalog PR that references a committed capture — a rule
  worth repeating because the scaffold's `hypothesized` status on the
  worked example is otherwise easy to mistake for an endorsement of
  the AUTH payload shape (it is not).
- **The stream-level oracle is a parallel track** (tsduck analyze /
  #18 / F6-15), not this one. Both will complement each other once
  the real rig lands.
- **Fixtures are never box-derived.** `lab/harness/fixtures/` holds
  self-authored canned outputs for the mock path only; real box
  captures live under `lab/captures/` (box-identifying subtrees in
  the git-crypt tier, AGENTS.md §5).

## Correction, 2026-12-25 (harness 0.2.0)

The rollup review on PR #207 found three faults in the scaffold described
above. The log stays as written; where it differs from this section, this
section is current.

- **A run without `--mock-capture` could PASS without injecting
  (R207-1).** The admin API client fell back to its mock when the API was
  unset or unreachable, and the runner did not record it. With capture
  files showing `AUTH` in the run directory, the verdict was PASS for a
  message never sent. Now the mock inject is used only on an explicit mock
  run (`--mock-capture` or `OOB_HARNESS_MOCK_CAPTURE=1`), which mocks
  inject and capture together. Any other run without a live admin API is
  INCOMPLETE.
- **A broken experiment file exited 1, the FAIL code (R207-2).** Invalid
  TOML, a missing `inject.template`, a path that does not exist and an
  invalid regex all escaped as tracebacks. The same class turned up in
  wrong types, unreadable captures, a malformed admin URL, an unwritable
  captures root, and predicates whose capture was absent or not text. All
  are now INCOMPLETE, exit 3, with a reason. Exit 1 means only that the
  predicate looked and said no. Review of the fix found two more routes to
  a wrong code (R211-Q1): a closed console pipe exited 1 or 120 whatever
  the verdict, and a `python3` without `tomllib` exited 1. The verdict's
  code now survives the first, and the second exits 3.
- **A mock run could be labelled `documented` (R207-3).** Mock runs now
  always write `hypothesized`, as the #190 design note §4 requires.

**Verdict format:** `verdict.json` gained `mock` (`true` or `false`), and
`harness_version` went to `0.2.0`. A verdict with `"mock": true` is never
box evidence. A `0.1.0` verdict cannot show whether its inject was mocked,
so it is not box evidence either. No real-box run was made with `0.1.0`.

**Lesson:** a fallback to a mock is a silent change of what the run
proves. Refuse instead, and make the mock something the operator asks for.

## Open items this hands off

- **#191** — G1 real-box experiment, once #45 (capture rig) and #37
  land. Not opened here (the task guardrail pre-existed and this scaffold does not open it).
- **oob-dac `lab_mode` setting** — a one-line add to #23's policy
  surface, same shape as the sacrificial-only CDL lock (QA-7). If the
  real-box follow-up opens before it lands, raise an issue on oob-dac.
- **#27 admin-API verb coverage** — if the merged PR omits the three
  verbs named above, open an oob-dac follow-up. Harness stays mocked
  until real verbs exist.
- **F6-15 stream-level verifier** — distinct track, noted so no one
  thinks this scaffold closes it.
