"""Verdict writer — one JSON per harness run (#190).

Imports the PASS / FAIL / INCOMPLETE constants and their exit codes from
``flowgraphs/run_verdict.py`` (#36) rather than re-defining them — the
harness and the flowgraph runners must agree on what "PASS" means (the
architect's #190 note §2). ``flowgraphs/`` is not a Python package, so
the import happens through ``sys.path`` — the same pattern the
flowgraphs' own tests already use (see
``flowgraphs/tests/test_oob_pull_source.py``).

Verdict JSON schema (architect note §2, with field names stable):

.. code-block:: json

    {
      "experiment": "auth-smoke",
      "harness_version": "0.2.0",
      "commit_sha": "<git rev-parse HEAD at run start>",
      "template_hash": "sha256:<hex, canonicalised template bytes>",
      "seam": "admin-api",
      "started_at": "2026-12-17T18:00:00Z",
      "finished_at": "2026-12-17T18:00:12Z",
      "predicate": { "name": "ocr_contains",
                      "args": { "needle": "AUTH" } },
      "captures": [
        { "path": ".../front-panel-ocr.txt",
          "kind": "front-panel-ocr",
          "sha256": "..." }
      ],
      "status_label": "hypothesized",
      "mock": true,
      "verdict": "PASS",
      "reason": ""
    }

``mock`` is ``true`` when the run was an explicit mock run: inject and
capture are mocked together, never one alone (R207-1). Such a verdict
says nothing about a box.

The ``captures`` paths are *relative to the repository root* so the JSON
is portable and never embeds an absolute filesystem path.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import HARNESS_VERSION
from .models import STATUS_HYPOTHESIZED, STATUS_LABELS

# Import PASS/FAIL/INCOMPLETE + EXIT from flowgraphs/run_verdict.py. The
# flowgraphs dir is not a package (keeping its GRC-adjacent layout), so
# we extend sys.path once, matching the pattern used by flowgraphs/tests.
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_FLOWGRAPHS = _REPO_ROOT / "flowgraphs"
if str(_FLOWGRAPHS) not in sys.path:
    sys.path.insert(0, str(_FLOWGRAPHS))

import run_verdict as _rv  # noqa: E402

PASS = _rv.PASS
FAIL = _rv.FAIL
INCOMPLETE = _rv.INCOMPLETE
EXIT = _rv.EXIT


@dataclass
class CaptureRef:
    path: str  # repo-root-relative
    kind: str
    sha256: str


def template_hash(template_path: Path) -> str:
    """SHA-256 over the canonicalised template bytes.

    Canonicalisation is a deliberate no-op for the scaffold's text/JSON
    templates (bytes as read from disk, with no transform) — enough for
    a stable hash across runs and easy to upgrade when wire-format
    templates arrive. The label stays ``sha256:<hex>`` so future
    canonicalisers can be identified by prefix if we ever need to.
    """
    data = template_path.read_bytes()
    return "sha256:" + hashlib.sha256(data).hexdigest()


def commit_sha_at_run_start(repo_root: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"
    return out.decode("ascii", "replace").strip()


def write_verdict(
    *,
    out_path: Path,
    experiment: str,
    commit_sha: str,
    template_hash_: str,
    seam: str,
    started_at: str,
    finished_at: str,
    predicate_name: str,
    predicate_args: dict,
    captures: list[CaptureRef],
    status_label: str,
    verdict: str,
    reason: str,
    mock: bool,
) -> dict:
    """Write and return the verdict JSON.

    Defense-in-depth (R192-A2): the writer refuses a ``status_label``
    outside :data:`~lab.harness.models.STATUS_LABELS`. F6-6/F6-7
    forbid the harness from writing ``verified``; the schema in
    :mod:`lab.harness.models` already enforces this on the input
    side, but ``write_verdict`` is public surface and the check is
    cheap. It likewise refuses a mock verdict labelled above
    ``hypothesized`` (R207-3, design note §4).
    """
    if status_label not in STATUS_LABELS:
        raise ValueError(
            f"status_label={status_label!r} must be one of "
            f"{sorted(STATUS_LABELS)}"
            " (the harness never writes 'verified', F6-6/F6-7)"
        )
    if mock and status_label != STATUS_HYPOTHESIZED:
        raise ValueError(
            f"status_label={status_label!r}: a mock run is "
            f"{STATUS_HYPOTHESIZED!r} at best (#190 design note §4)"
        )
    payload = {
        "experiment": experiment,
        "harness_version": HARNESS_VERSION,
        "commit_sha": commit_sha,
        "template_hash": template_hash_,
        "seam": seam,
        "started_at": started_at,
        "finished_at": finished_at,
        "predicate": {"name": predicate_name, "args": predicate_args},
        "captures": [
            {"path": c.path, "kind": c.kind, "sha256": c.sha256}
            for c in captures
        ],
        "status_label": status_label,
        "mock": mock,
        "verdict": verdict,
        "reason": reason,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return payload


__all__ = [
    "PASS",
    "FAIL",
    "INCOMPLETE",
    "EXIT",
    "CaptureRef",
    "template_hash",
    "commit_sha_at_run_start",
    "write_verdict",
]
