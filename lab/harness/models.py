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
    """Experiment file is missing a required field or has a bad value."""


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
        with p.open("rb") as fh:
            raw = tomllib.load(fh)
        return Experiment._from_mapping(raw, p)

    @staticmethod
    def _from_mapping(raw: dict, source: Path) -> "Experiment":
        try:
            name = str(raw["name"])
            description = str(raw["description"])
            inject = raw["inject"]
            capture = raw["capture"]
            predicate = raw["predicate"]
            status_label = str(raw.get("status_label", STATUS_HYPOTHESIZED))
        except KeyError as exc:
            raise ExperimentError(
                f"{source}: missing required field {exc.args[0]!r}"
            ) from exc

        if not NAME_RE.fullmatch(name):
            raise ExperimentError(
                f"{source}: name={name!r} must match {NAME_RE.pattern}"
                " (R192-A1: name is a path segment under the captures root;"
                " path separators, '..', spaces and shell metacharacters"
                " are rejected)"
            )

        if status_label not in STATUS_LABELS:
            raise ExperimentError(
                f"{source}: status_label={status_label!r} must be one of "
                f"{sorted(STATUS_LABELS)}"
                " (the harness never writes 'verified', F6-6/F6-7)"
            )

        seam = str(inject.get("seam", ""))
        if seam not in SEAMS:
            raise ExperimentError(
                f"{source}: inject.seam={seam!r} must be one of "
                f"{sorted(SEAMS)}"
            )

        inject_obj = Inject(
            seam=seam,
            template=str(inject["template"]),
            args=dict(inject.get("args", {})),
        )

        kinds = tuple(str(k) for k in capture.get("kinds", ()))
        if not kinds:
            raise ExperimentError(
                f"{source}: capture.kinds must list at least one rig output"
            )
        capture_obj = Capture(
            kinds=kinds,
            timeout_s=float(capture.get("timeout_s", 30.0)),
            fixtures=(
                str(capture["fixtures"]) if "fixtures" in capture else None
            ),
        )

        predicate_obj = Predicate(
            name=str(predicate["name"]),
            args=dict(predicate.get("args", {})),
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
