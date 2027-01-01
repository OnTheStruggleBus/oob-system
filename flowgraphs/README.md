# flowgraphs/

GNU Radio 3.10 flowgraphs, versioned and reviewed like code (AGENTS.md §4,
§10). Owner: oob-dev-rf. The design record is the mdBook chapter
[The OOB TX flowgraph](../docs/protocol/oob-tx-flowgraph.md); the seam
contract it pulls against is [the pull seam](../docs/protocol/seam.md).

| File | What it is |
| --- | --- |
| `oob_pull_source.py` | The seam pull block (#36). `SeamPuller` is pure stdlib (protocol v1; one request outstanding, timeout/stall/absence behaviour); `oob_pull_source` and `oob_coding_slot` are GR 3.10 Python blocks defined when GNU Radio imports |
| `qpsk_oob_tx.grc` | The OOB TX flowgraph for GRC: pull source → coding slot (O7 placeholder) → QPSK 1.024 Msym/s → RRC → sink. Ships with only the null sink path (throttle → null sink, no RF) enabled; refuses carriers outside 70–130 MHz |
| `run_oob_tx.py` | The same chain as a headless runner with `--sink null\|file\|hackrf\|pluto\|uhd\|osmosdr\|iio` (`--uri ip:<address>` for a LibreSDR on Ethernet); RF sinks need `--closed-plant`. Checks the radio's frequency before it sends anything, where the radio can say (#228). Do not transmit with it by hand, or from the `.grc`, which has no such check: transmit only through [the host service](../docs/runbook/oob-tx-host-service.md), which starts it |
| `seam_loopback.py` | GR-free loopback: `SeamPuller` inside a model of the flowgraph clock (bounded buffer + sink clock); counts underruns and carrier gaps |
| `run_verdict.py` | The PASS / FAIL / INCOMPLETE verdict both harnesses print: full duration, carrier-rate throughput, endpoint connected, threads alive, zero failures |
| `oob_tx_service.py` | The host service's side (#37): config check, radio check (USB, or `iiod` for a LibreSDR), launch, and `probe`, the radio check for the canaries (#29, #215) |
| `stop_signals.py` | HUP, INT and TERM turn the flowgraph off at whatever point they arrive; used by the runner and the host service |
| `host/` | What the Debian 13 host installs: the `oob-tx.service` unit, udev rules, service user, example config, third-party notices. Procedure: [the runbook](../docs/runbook/oob-tx-host-service.md) |
| `grc/*.block.yml` | GRC definitions for the two Oob blocks |
| `tests/` | stdlib `unittest`: protocol, failure paths, harness verdicts, `.grc` ↔ runner consistency, the host service; `test_gnuradio_blocks.py` runs the GR blocks when `gnuradio` imports (CI job `flowgraphs (gnuradio)`) |

New here? The [Setup Guide](../docs/Setup%20Guide.md#test-run-2-the-loopback-no-rf)
has the loopback step by step.

## Run

```text
# tests (no GNU Radio needed; set OOB_SEAM_SERVE to also hit the Rust endpoint)
python3 -m unittest discover -s flowgraphs/tests -v

# endpoint (stub pacer; runs until Ctrl-C), then, in a second terminal, the clock master
cargo run --release -p oob-mux --example seam_serve -- \
    --socket /tmp/oob-seam.sock --fill 0.4 --log-every 60s
python3 flowgraphs/seam_loopback.py --socket /tmp/oob-seam.sock --duration 10m
python3 flowgraphs/run_oob_tx.py   --socket /tmp/oob-seam.sock --duration 600   # needs GR

# GRC: make the Oob blocks visible, then open the flowgraph
GRC_BLOCKS_PATH=flowgraphs/grc gnuradio-companion flowgraphs/qpsk_oob_tx.grc
```

GRC writes `qpsk_oob_tx.py` next to the `.grc`; that output is generated
and git-ignored. `run_oob_tx.py` is the versioned runner.

On macOS, Homebrew's `gnuradio` (3.10.12) works: run the runner with
Homebrew's Python (`/opt/homebrew/bin/python3.15` at the time of writing),
which is the one GNU Radio's bindings are built for. Its build has no
gr-osmosdr or gr-iio. The `.grc` uses the in-tree gr-soapy sinks anyway:
SoapySDR is the project's default RF path, plug and play for whatever radio
the bench has (Marshal, 2026-11-28).

## Closed plant (AGENTS.md §7)

RF sinks are disabled in the `.grc` and refused by `run_oob_tx.py` without
`--closed-plant`. Enable one only with the TX port into a 75 Ω dummy load
or a terminated loopback RX, the level log committed first. The closed,
terminated plant comes only after a logged leakage sweep of that path. OOB
carriers sit in the FM broadcast band.

On a host with the service, transmit only through the service:
`systemctl stop` does not stop a `run_oob_tx.py` started by hand.

The host service adds no way around the refusal: `--closed-plant` reaches the
runner only from `closed_plant = true` in the operator's config, the shipped
config is the null sink, and the unit cannot be enabled at boot.
