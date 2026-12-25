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
* ``3`` — INCOMPLETE (inject failed, capture timeout, missing fixture
  under the mock path, etc.)
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import capture as cap_mod
from . import inject as inj_mod
from . import predicates as pred_mod
from . import verdict as vd_mod
from .models import SEAM_PULL, Experiment, ExperimentError

CAPTURES_ROOT_ENV = "OOB_HARNESS_CAPTURES_ROOT"
MOCK_CAPTURE_ENV = "OOB_HARNESS_MOCK_CAPTURE"
DEFAULT_CAPTURES_ROOT = "lab/captures"
REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _timestamp_dirname(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H%M%SZ")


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

    if captures_root is None:
        env = os.environ.get(CAPTURES_ROOT_ENV)
        captures_root = Path(env) if env else REPO_ROOT / DEFAULT_CAPTURES_ROOT

    run_dir = captures_root / exp.name / _timestamp_dirname(started)
    run_dir.mkdir(parents=True, exist_ok=True)
    verdict_path = run_dir / "verdict.json"

    commit = vd_mod.commit_sha_at_run_start(REPO_ROOT)
    try:
        thash = vd_mod.template_hash(exp.template_path())
    except OSError as exc:
        return _incomplete(
            exp=exp,
            seam=exp.inject.seam,
            verdict_path=verdict_path,
            commit=commit,
            thash="sha256:<unreadable>",
            started=started,
            finished=_utc_now(),
            captures=[],
            reason=f"template not readable: {exc}",
        )

    # Inject — the architect note is absolute: the harness never dials
    # around the policy layer. A pull-seam experiment must declare the
    # seam AND the environment must say lab mode is on (F6-11).
    try:
        adapter = inj_mod.inject_for(exp.inject.seam)
        serial = str(exp.inject.args.get("serial", "0000-000-0000"))
        adapter.inject(serial, exp.inject.args)
    except inj_mod.InjectError as exc:
        return _incomplete(
            exp=exp,
            seam=exp.inject.seam,
            verdict_path=verdict_path,
            commit=commit,
            thash=thash,
            started=started,
            finished=_utc_now(),
            captures=[],
            reason=f"inject failed: {exc}",
        )

    # Capture.
    use_mock = (
        mock_capture
        if mock_capture is not None
        else os.environ.get(MOCK_CAPTURE_ENV, "") == "1"
    )
    # A pull-seam experiment can never use the mock capture — it must
    # exercise the real rig (G1 follow-up #191). The admin-api scaffold
    # path defaults to mock when fixtures are declared.
    if exp.inject.seam == SEAM_PULL:
        use_mock = False

    if use_mock:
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
        return _incomplete(
            exp=exp,
            seam=exp.inject.seam,
            verdict_path=verdict_path,
            commit=commit,
            thash=thash,
            started=started,
            finished=_utc_now(),
            captures=[],
            reason=str(exc),
        )

    # Predicate.
    try:
        fn = pred_mod.get(exp.predicate.name)
        ok, reason = fn(caps, exp.predicate.args)
    except pred_mod.PredicateError as exc:
        return _incomplete(
            exp=exp,
            seam=exp.inject.seam,
            verdict_path=verdict_path,
            commit=commit,
            thash=thash,
            started=started,
            finished=_utc_now(),
            captures=[
                vd_mod.CaptureRef(
                    path=_repo_relative(c.path), kind=c.kind, sha256=c.sha256
                )
                for c in caps
            ],
            reason=str(exc),
        )

    verdict = vd_mod.PASS if ok else vd_mod.FAIL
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
        status_label=exp.status_label,
        verdict=verdict,
        reason=reason,
    )
    return verdict, verdict_path, payload


def _incomplete(
    *,
    exp: Experiment,
    seam: str,
    verdict_path: Path,
    commit: str,
    thash: str,
    started: datetime,
    finished: datetime,
    captures: list[vd_mod.CaptureRef],
    reason: str,
) -> tuple[str, Path, dict]:
    payload = vd_mod.write_verdict(
        out_path=verdict_path,
        experiment=exp.name,
        commit_sha=commit,
        template_hash_=thash,
        seam=seam,
        started_at=_iso_z(started),
        finished_at=_iso_z(finished),
        predicate_name=exp.predicate.name,
        predicate_args=exp.predicate.args,
        captures=captures,
        status_label=exp.status_label,
        verdict=vd_mod.INCOMPLETE,
        reason=reason,
    )
    return vd_mod.INCOMPLETE, verdict_path, payload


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
        help="use the mock capture reader (admin-api seam only; "
        "pull-seam experiments always use the real rig)",
    )
    args = parser.parse_args(argv)

    try:
        v, vpath, _payload = run(
            args.experiment,
            captures_root=(
                Path(args.captures_root) if args.captures_root else None
            ),
            mock_capture=args.mock_capture or None,
        )
    except ExperimentError as exc:
        print(f"RESULT: INCOMPLETE ({exc})", file=sys.stderr)
        return vd_mod.EXIT[vd_mod.INCOMPLETE]

    print(f"RESULT: {v} verdict={vpath}")
    return vd_mod.EXIT[v]


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_main())
