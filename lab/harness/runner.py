"""Harness runner (#190).

Entrypoints:

* ``python3 -m lab.harness <experiment>``
* programmatic: :func:`run`

Reads the experiment TOML, opens the inject adapter for its declared
seam, calls the capture reader (mock or real), evaluates the predicate,
writes ``verdict.json`` to the per-run capture directory, and returns an
exit code that matches ``flowgraphs/run_verdict.py``:

* ``0`` — PASS
* ``1`` — FAIL (predicate said no)
* ``3`` — INCOMPLETE (inject refused, capture timeout, missing fixture
  under the mock path, unusable experiment file, internal error, etc.)

``--mock-capture`` (or ``OOB_HARNESS_MOCK_CAPTURE=1``) makes the whole run
a mock run: inject and capture are mocked together and ``verdict.json``
says ``"mock": true``. Nothing else reaches a mock (R207-1).
"""

from __future__ import annotations

import argparse
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from . import capture as cap_mod
from . import inject as inj_mod
from . import predicates as pred_mod
from . import verdict as vd_mod
from .console import say
from .models import (
    SEAM_PULL,
    STATUS_HYPOTHESIZED,
    Experiment,
    ExperimentError,
)

CAPTURES_ROOT_ENV = "OOB_HARNESS_CAPTURES_ROOT"
MOCK_CAPTURE_ENV = "OOB_HARNESS_MOCK_CAPTURE"
DEFAULT_CAPTURES_ROOT = "lab/captures"
REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _timestamp_dirname(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H%M%SZ")


def _make_run_dir(exp_root: Path, base: str) -> Path:
    """Create and return a fresh run directory under ``exp_root``.

    The name starts from the whole-second UTC stamp ``base``. Two runs
    that share a whole second (or the same injected clock) must not
    share a directory, or the second run's ``verdict.json`` overwrites
    the first's (#227). On a name clash we append a short ``-NN``
    counter and retry. ``mkdir(exist_ok=False)`` is atomic, so the run
    that wins a race keeps the bare stamp and every other run steps to
    the next free name; no run's verdict is lost, and we never lean on
    sub-second timing. Any error other than a name clash (an unwritable
    captures root, say) propagates, as the previous ``mkdir`` did.
    """
    exp_root.mkdir(parents=True, exist_ok=True)
    counter = 0
    while True:
        name = base if counter == 0 else f"{base}-{counter:02d}"
        run_dir = exp_root / name
        try:
            run_dir.mkdir(exist_ok=False)
            return run_dir
        except FileExistsError:
            counter += 1


def _iso_z(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _repo_relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def run(
    experiment_path: str | Path,
    *,
    captures_root: Path | None = None,
    mock_capture: bool | None = None,
    now: datetime | None = None,
) -> tuple[str, Path, dict]:
    """Run one experiment. Returns ``(verdict, verdict_path, payload)``."""
    exp = Experiment.from_file(experiment_path)
    started = now or _utc_now()

    # One switch for both halves, so a mocked inject can never be judged on
    # real captures or the reverse (R207-1). The pull seam has no mock: it
    # must exercise the real rig (G1 follow-up #191).
    mock = (
        mock_capture
        if mock_capture is not None
        else os.environ.get(MOCK_CAPTURE_ENV, "") == "1"
    ) and exp.inject.seam != SEAM_PULL

    if captures_root is None:
        env = os.environ.get(CAPTURES_ROOT_ENV)
        captures_root = Path(env) if env else REPO_ROOT / DEFAULT_CAPTURES_ROOT

    run_dir = _make_run_dir(captures_root / exp.name, _timestamp_dirname(started))
    verdict_path = run_dir / "verdict.json"

    commit = vd_mod.commit_sha_at_run_start(REPO_ROOT)
    thash = "sha256:<unreadable>"
    caps: list[cap_mod.CaptureRead] = []

    def record(verdict: str, reason: str) -> tuple[str, Path, dict]:
        """Write the verdict for the run as it stands."""
        payload = vd_mod.write_verdict(
            out_path=verdict_path,
            experiment=exp.name,
            commit_sha=commit,
            template_hash_=thash,
            seam=exp.inject.seam,
            started_at=_iso_z(started),
            finished_at=_iso_z(_utc_now()),
            predicate_name=exp.predicate.name,
            predicate_args=exp.predicate.args,
            captures=[
                vd_mod.CaptureRef(
                    path=_repo_relative(c.path), kind=c.kind, sha256=c.sha256
                )
                for c in caps
            ],
            # Design note §4: a mock run is hypothesized at best (R207-3).
            status_label=STATUS_HYPOTHESIZED if mock else exp.status_label,
            verdict=verdict,
            reason=reason,
            mock=mock,
        )
        return verdict, verdict_path, payload

    try:
        thash = vd_mod.template_hash(exp.template_path())
    except OSError as exc:
        return record(vd_mod.INCOMPLETE, f"template not readable: {exc}")

    # Inject — the architect note is absolute: the harness never dials
    # around the policy layer. A pull-seam experiment must declare the
    # seam AND the environment must say lab mode is on (F6-11).
    try:
        adapter = inj_mod.inject_for(exp.inject.seam, mock=mock)
        serial = str(exp.inject.args.get("serial", "0000-000-0000"))
        injected = adapter.inject(serial, exp.inject.args)
    except inj_mod.InjectError as exc:
        return record(vd_mod.INCOMPLETE, f"inject failed: {exc}")
    # Check what the adapter did, not only what it was asked for. It must
    # say so either way: a missing key is not a claim of a real inject.
    if injected.detail.get("mock") is not mock:
        return record(
            vd_mod.INCOMPLETE,
            f"inject and capture disagree: mock run is {mock}, but the inject"
            f" detail is {injected.detail!r}",
        )

    # Capture.
    reader: cap_mod.CaptureReader
    if mock:
        reader = cap_mod.MockCaptureReader(
            run_dir=run_dir,
            timeout_s=exp.capture.timeout_s,
            fixtures_dir=exp.fixtures_path(),
        )
    else:
        reader = cap_mod.CaptureReader(
            run_dir=run_dir, timeout_s=exp.capture.timeout_s
        )
    try:
        caps = reader.read(exp.capture.kinds)
    except cap_mod.CaptureError as exc:
        return record(vd_mod.INCOMPLETE, str(exc))

    # Predicate.
    try:
        ok, reason = pred_mod.get(exp.predicate.name)(caps, exp.predicate.args)
    except pred_mod.PredicateError as exc:
        return record(vd_mod.INCOMPLETE, str(exc))
    except Exception as exc:  # noqa: BLE001 — registered code; a crash is not a "no"
        return record(
            vd_mod.INCOMPLETE,
            f"predicate {exp.predicate.name!r} crashed: "
            f"{type(exc).__name__}: {exc}",
        )
    return record(vd_mod.PASS if ok else vd_mod.FAIL, reason)


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m lab.harness",
        description="Run one Oob harness experiment (#190 scaffold).",
    )
    parser.add_argument(
        "experiment",
        help="path to the experiment .toml under lab/harness/experiments/",
    )
    parser.add_argument(
        "--captures-root",
        default=None,
        help="override the captures root (default: lab/captures/)",
    )
    parser.add_argument(
        "--mock-capture",
        action="store_true",
        help="mock run: mock both the inject and the capture, and record "
        "it in verdict.json (admin-api seam only; pull-seam experiments "
        "always use the real rig)",
    )
    args = parser.parse_args(argv)

    try:
        v, vpath, payload = run(
            args.experiment,
            captures_root=(
                Path(args.captures_root) if args.captures_root else None
            ),
            mock_capture=args.mock_capture or None,
        )
    except (ExperimentError, OSError) as exc:
        # OSError: the run directory or verdict.json cannot be written.
        say(f"RESULT: INCOMPLETE ({exc})", err=True)
        return vd_mod.EXIT[vd_mod.INCOMPLETE]
    except Exception as exc:  # noqa: BLE001
        # A harness bug would otherwise exit 1, which means FAIL (R207-2).
        say(
            f"{traceback.format_exc()}"
            f"RESULT: INCOMPLETE (internal error: {type(exc).__name__}: {exc})",
            err=True,
        )
        return vd_mod.EXIT[vd_mod.INCOMPLETE]

    say(f"RESULT: {v} verdict={vpath}" + (" mock=true" if payload["mock"] else ""))
    return vd_mod.EXIT[v]


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_main())
