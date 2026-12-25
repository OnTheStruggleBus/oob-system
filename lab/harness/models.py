"""Experiment-definition schema for the harness (#190).

One experiment is a TOML file under ``lab/harness/experiments/``. Stdlib
only: dataclasses + ``tomllib``. The minimum fields the scaffold's worked
example needs are:

* ``name`` — directory stem under ``lab/captures/<name>/``
* ``description`` — one short line, written into the verdict JSON
* ``inject`` — which seam to use, the payload-template path, and its args
* ``capture`` — which rig outputs to await, with a timeout
* ``predicate`` — predicate name + args; looked up in the registry
* ``status_label`` — ``documented`` or ``hypothesized`` (never
  ``verified`` from the harness, F6-6/F6-7)

The architect note fixes the inject-seam matrix (#190 comment
#7826281725): the default is the ``oob-dac`` admin API (#27). The
``oob-mux`` pull seam (#15) is lab-mode-only; the runner refuses it
unless ``OOB_HARNESS_LAB_MODE=1`` is set in the environment.
"""

from __future__ import annotations

import json
import math
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

# ``name`` becomes a path segment under the captures root (R192-A1).
# A deliberately strict allowlist keeps ``..``, path separators and
# shell metacharacters out of the run-dir path by construction.
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

SEAM_ADMIN_API = "admin-api"
SEAM_PULL = "pull-seam"
SEAMS = frozenset({SEAM_ADMIN_API, SEAM_PULL})

STATUS_DOCUMENTED = "documented"
STATUS_HYPOTHESIZED = "hypothesized"
# ``verified`` is intentionally absent here — it is written only by a
# separate catalog PR that references a committed capture (F6-7).
STATUS_LABELS = frozenset({STATUS_DOCUMENTED, STATUS_HYPOTHESIZED})


class ExperimentError(ValueError):
    """Experiment file is unreadable, incomplete or has a bad value.

    The CLI maps it to INCOMPLETE (exit 3): a typo is not the predicate
    saying no (R207-2).
    """


def _table(raw: dict, key: str, where: str) -> dict:
    """``raw[key]`` as a table; ``where`` names it in the error."""
    if key not in raw:
        raise ExperimentError(f"missing required field {where!r}")
    value = raw[key]
    if not isinstance(value, dict):
        raise ExperimentError(f"{where} must be a table, got {value!r}")
    return value


def _string(raw: dict, key: str, where: str) -> str:
    if key not in raw:
        raise ExperimentError(f"missing required field {where!r}")
    value = raw[key]
    if not isinstance(value, str) or "\0" in value:
        raise ExperimentError(
            f"{where} must be a string without NUL, got {value!r}"
        )
    return value


def _args(raw: dict, where: str) -> dict[str, object]:
    """The optional ``args`` table; it must survive ``verdict.json``."""
    if "args" not in raw:
        return {}
    args = _table(raw, "args", where)
    try:
        json.dumps(args, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ExperimentError(f"{where} must be JSON values: {exc}") from exc
    return dict(args)


@dataclass(frozen=True)
class Inject:
    seam: str
    template: str  # path (string, relative to the experiment file dir)
    args: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Capture:
    kinds: tuple[str, ...]  # e.g. ("front-panel-ocr", "rs232")
    timeout_s: float
    fixtures: str | None = None  # dir with mock capture, relative to file


@dataclass(frozen=True)
class Predicate:
    name: str
    args: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Experiment:
    name: str
    description: str
    inject: Inject
    capture: Capture
    predicate: Predicate
    status_label: str
    source_path: Path

    @staticmethod
    def from_file(path: str | Path) -> "Experiment":
        p = Path(path)
        try:
            with p.open("rb") as fh:
                raw = tomllib.load(fh)
        except OSError as exc:
            raise ExperimentError(f"experiment not readable: {exc}") from exc
        except ValueError as exc:  # TOMLDecodeError, UnicodeDecodeError
            raise ExperimentError(f"{p}: not valid TOML: {exc}") from exc
        try:
            return Experiment._from_mapping(raw, p)
        except ExperimentError as exc:
            raise ExperimentError(f"{p}: {exc}") from exc

    @staticmethod
    def _from_mapping(raw: dict, source: Path) -> "Experiment":
        name = _string(raw, "name", "name")
        description = _string(raw, "description", "description")
        inject = _table(raw, "inject", "inject")
        capture = _table(raw, "capture", "capture")
        predicate = _table(raw, "predicate", "predicate")
        status_label = STATUS_HYPOTHESIZED
        if "status_label" in raw:
            status_label = _string(raw, "status_label", "status_label")

        if not NAME_RE.fullmatch(name):
            raise ExperimentError(
                f"name={name!r} must match {NAME_RE.pattern}"
                " (R192-A1: name is a path segment under the captures root;"
                " path separators, '..', spaces and shell metacharacters"
                " are rejected)"
            )

        if status_label not in STATUS_LABELS:
            raise ExperimentError(
                f"status_label={status_label!r} must be one of "
                f"{sorted(STATUS_LABELS)}"
                " (the harness never writes 'verified', F6-6/F6-7)"
            )

        seam = _string(inject, "seam", "inject.seam")
        if seam not in SEAMS:
            raise ExperimentError(
                f"inject.seam={seam!r} must be one of {sorted(SEAMS)}"
            )

        inject_obj = Inject(
            seam=seam,
            template=_string(inject, "template", "inject.template"),
            args=_args(inject, "inject.args"),
        )

        # A kind is also a file name in the run directory, so it takes the
        # same allowlist as ``name``.
        kinds = capture.get("kinds")
        if (
            not isinstance(kinds, list)
            or not kinds
            or not all(isinstance(k, str) and NAME_RE.fullmatch(k) for k in kinds)
        ):
            raise ExperimentError(
                "capture.kinds must list at least one rig output, each "
                f"matching {NAME_RE.pattern}; got {kinds!r}"
            )
        timeout_s = capture.get("timeout_s", 30.0)
        if (
            isinstance(timeout_s, bool)
            or not isinstance(timeout_s, (int, float))
            or not math.isfinite(timeout_s)
            or timeout_s <= 0
        ):
            raise ExperimentError(
                "capture.timeout_s must be a finite number of seconds above "
                f"0, got {timeout_s!r}"
            )
        capture_obj = Capture(
            kinds=tuple(kinds),
            timeout_s=float(timeout_s),
            fixtures=(
                _string(capture, "fixtures", "capture.fixtures")
                if "fixtures" in capture
                else None
            ),
        )

        predicate_obj = Predicate(
            name=_string(predicate, "name", "predicate.name"),
            args=_args(predicate, "predicate.args"),
        )

        return Experiment(
            name=name,
            description=description,
            inject=inject_obj,
            capture=capture_obj,
            predicate=predicate_obj,
            status_label=status_label,
            source_path=source,
        )

    def template_path(self) -> Path:
        return (self.source_path.parent / self.inject.template).resolve()

    def fixtures_path(self) -> Path | None:
        if self.capture.fixtures is None:
            return None
        return (self.source_path.parent / self.capture.fixtures).resolve()
