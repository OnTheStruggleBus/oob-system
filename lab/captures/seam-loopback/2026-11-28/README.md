# Seam loopback evidence, 2026-11-28 (#36, r6 F6-2)

Box-free runs of the flowgraph's seam pull block against
`seam_serve --source stub --fill 0.4` (oob-mux, #15). Dev host: Apple M4,
macOS 26.6, GNU Radio 3.10.12.0 (Homebrew). No SDR, no RF: the GR runs use
the software dummy load (throttle → null sink); the GR-free runs use
`flowgraphs/seam_loopback.py`'s clock model. Nothing here is box-visible,
and none of it is the G0.5 24 h RF evidence, which is a bench step.
Write-up: `docs/runbook/2026-11-28-oob-tx-pull-source.md`.

| Files | Run |
| --- | --- |
| `soak-gr-free-loopback.log`, `soak-gr-free-serve.log` | nominal soak, GR-free clock model |
| `soak-flowgraph.log`, `soak-flowgraph-serve.log` | nominal soak, real flowgraph (`run_oob_tx.py --sink null`) |
| `drill-gr-free-*.log` | absence drill: endpoint stopped at 20 s, restarted at 30 s |
| `drill-flowgraph*.log` | the same drill with the real flowgraph |
| `absence-soak-*.log` | 18 min with no endpoint at all (an operator error, kept as an absence soak) |

`absence-soak-serve.log` is the single line `seam_serve` printed before
exiting, re-typed from the terminal: the original file was overwritten
when the nominal soak was restarted. The `buffer_double_mapped` warnings in
the flowgraph logs are GNU Radio's page-alignment notices, not errors.
