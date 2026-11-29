# Seam loopback evidence, 2026-11-28 (#36, r6 F6-2)

Box-free runs of the flowgraph's seam pull block against
`seam_serve --source stub --fill 0.4` (oob-mux, #15). **Every log here was
made by commit `b4719b4`** (the PR #91 QA-1/QA-2/QA-3 fixes: one request
outstanding, verdicts that check duration and rate). The logs from the
first head (`9a605f6`) were removed. They stay in git history, and the
PR #91 QA review explains why they no longer describe the code.

Dev host: Apple M4, macOS 26.6. GNU Radio 3.10.12.0 (Homebrew, its Python
3.15) for the real flowgraph. Python 3.12 (uv, the AGENTS.md §10 pin) for
the GR-free clock model. No SDR, no RF: the flowgraph runs use the null
sink (throttle → null sink), and the GR-free runs use
`flowgraphs/seam_loopback.py`'s clock model. Nothing here is box-visible,
and none of it is the G0.5 24 h RF evidence, which is a bench step.
Write-up: `docs/runbook/2026-11-28-oob-tx-pull-source.md`.

**The logs are unedited.** Each file is the program's own stdout and
stderr, redirected straight to the file, with nothing filtered. The
driving script appended the `exit=` lines. The `*-events.log` files are
the drill script's own timestamped notes of what it did to the endpoint
and when (UTC).

| Files | Run |
| --- | --- |
| `soak-gr-free.log`, `soak-gr-free-serve.log` | 1 h nominal soak, GR-free clock model |
| `soak-flowgraph.log`, `soak-flowgraph-serve.log` | 1 h nominal soak, real flowgraph (`run_oob_tx.py --sink null`) |
| `smoke-flowgraph*.log` | 30 s real-flowgraph smoke |
| `coded204-flowgraph*.log` | 20 s real flowgraph with the coding slot at 204 bytes (packet rate follows the parameter) |
| `drill-stall-gr-free*.log`, `drill-stall-flowgraph*.log` | stall drill (QA-1 repro): `seam_serve` sent SIGSTOP at 20 s, SIGCONT 5 s later; 50 s run |
| `drill-longstall-gr-free*.log` | stall past the 10 s bound: SIGSTOP at 10 s for 15 s; 40 s run |
| `drill-absence-gr-free*.log`, `drill-absence-flowgraph*.log` | absence drill: endpoint exits at 20 s, restarted at 30 s; 50 s run |
| `absence-soak-gr-free.log` | 10 min with no endpoint at all (`--allow-absent`) |

The earlier 18 min absence soak, whose `seam_serve` line had to be re-typed
from a terminal, is not kept. This 10 min run, made on purpose, replaces it.
