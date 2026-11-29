# Seam loopback evidence, 2026-11-29 (#36, PR #91 QA3-1 / QA4-1)

A 10 s run of the real flowgraph against
`seam_serve --source stub --fill 0.4`, showing that a healthy run passes
with the runner's stall watchdog (`ProgressTracker`). **Both logs were
made by commit `4d07aae`** (the QA4-1 fix), from a clean tree. An earlier
`qa31-fix-nullsink.log`, committed with `203144e`, did not record how it
was made. This run replaces it (the old one stays in git history).

Dev host: Apple M4, macOS 26.7.3. GNU Radio 3.10.12.0 (Homebrew, its
Python 3.15.2). `seam_serve` built with rustc 1.100.0. No SDR, no RF: the
flowgraph used the null sink (throttle → null sink). **This is box-free
verification, not the G0.5 24 h RF evidence**, which is a bench step, and
nothing here is box-visible.

Commands, both run from one empty directory (hence the relative socket
path), with paths to the repository's files shortened:

```text
cargo build --release --locked -p oob-mux --example seam_serve
seam_serve --socket seam.sock --source stub --fill 0.4 --log-every 5s --duration 20s
python3 flowgraphs/run_oob_tx.py --socket seam.sock --sink null --duration 10 --log-every 5
```

| File | Content | Exit status |
| --- | --- | --- |
| `qa31-fix-nullsink.log` | `run_oob_tx.py`: `RESULT: PASS` | 0 (the `exit=` line) |
| `qa31-fix-nullsink-serve.log` | `seam_serve` | 0 (seen by the driving script, not printed in the log) |

**The logs are unedited.** Each file is the program's own stdout and
stderr, redirected straight to the file, with nothing filtered. The
driving script appended the `exit=` line.

That a stall fails the run is covered by the tests that drive `main()`
(`flowgraphs/tests/test_flowgraph_consistency.py`,
`RunnerMainWatchdog`), not by a log in this folder.
