"""The capture/canary harness scaffold (#190).

Pure Python 3.12, stdlib-only (AGENTS.md §10). The harness injects a
template through one declared seam, waits for the capture rig to drop its
outputs under ``lab/captures/<experiment>/<timestamp>/``, runs a predicate
over them and writes a ``verdict.json`` using the PASS/FAIL/INCOMPLETE
vocabulary that already lives in ``flowgraphs/run_verdict.py`` (#36).

The scaffold is box-free: real inject seams and the capture rig (#27, #15,
#45) swap in as they land. The G1 real-box experiment follow-up is #191.

Design-note form only — oob-architect's design note on #190
(comment #7826281725), authorized by Marshal 2026-12-17 ("Authorize all
three"; today's `LibreSDR` readiness scope expansion).
"""

from __future__ import annotations

# Written into every verdict.json; bump it when the verdict's shape or
# meaning changes. 0.2.0 added ``mock`` (R207-1): a 0.1.0 verdict cannot
# show whether its inject was mocked, so it is never box evidence.
HARNESS_VERSION = "0.2.0"

__all__ = ["HARNESS_VERSION"]
