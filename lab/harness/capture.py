"""Capture adapter: reads rig outputs from the per-run directory (#190).

The real capture rig (#45) drops files into
``lab/captures/<experiment>/<YYYY-MM-DDTHHMMSSZ>/`` as they arrive. The
harness just waits (with a timeout) for the declared ``kinds`` and reads
them. For the scaffold, a :class:`MockCaptureReader` preloads from
``lab/harness/fixtures/<experiment>/`` into that run directory so the
worked AUTH example runs end to end without a box.

Kinds the scaffold recognises:

* ``front-panel-ocr``        — a UTF-8 text file (``front-panel-ocr.txt``)
* ``front-panel-composite``  — a PNG path (``front-panel.png``)
* ``rs232``                  — a UTF-8 log (``dct-console.log``)

Unknown kinds are read as text if a same-named ``.txt`` exists, else as
the raw file bytes under that kind; predicates decide what to do with
them.
"""

from __future__ import annotations

import hashlib
import shutil
import time
from dataclasses import dataclass
from pathlib import Path


KIND_FILENAMES = {
    "front-panel-ocr": "front-panel-ocr.txt",
    "front-panel-composite": "front-panel.png",
    "rs232": "dct-console.log",
}


class CaptureError(RuntimeError):
    """The expected capture outputs did not arrive, or cannot be read."""


@dataclass
class CaptureRead:
    kind: str
    path: Path
    text: str | None  # None for binary captures (e.g. PNG)
    sha256: str


class CaptureReader:
    """Waits for the rig's outputs to appear in the run directory."""

    def __init__(self, run_dir: Path, timeout_s: float) -> None:
        self.run_dir = run_dir
        self.timeout_s = timeout_s

    def read(self, kinds: tuple[str, ...]) -> list[CaptureRead]:
        deadline = time.monotonic() + self.timeout_s
        out: list[CaptureRead] = []
        missing: list[str] = list(kinds)
        while missing and time.monotonic() < deadline:
            remaining: list[str] = []
            for kind in missing:
                p = self._path_for(kind, self.run_dir)
                if p is not None and p.exists():
                    out.append(self._read_one(kind, p))
                else:
                    remaining.append(kind)
            missing = remaining
            if missing:
                time.sleep(0.05)
        if missing:
            raise CaptureError(
                f"capture rig did not produce {missing!r} within "
                f"{self.timeout_s:.1f}s under {self.run_dir}"
            )
        return out

    @staticmethod
    def _path_for(kind: str, root: Path) -> Path | None:
        filename = KIND_FILENAMES.get(kind)
        if filename is None:
            # Unknown kind: look for a .txt with the kind name, else the
            # raw kind name.
            for name in (f"{kind}.txt", kind):
                p = root / name
                if p.exists():
                    return p
            return None
        return root / filename

    @staticmethod
    def _read_one(kind: str, p: Path) -> CaptureRead:
        try:
            data = p.read_bytes()
        except OSError as exc:
            raise CaptureError(f"{kind} capture not readable: {exc}") from exc
        sha = hashlib.sha256(data).hexdigest()
        text: str | None
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        return CaptureRead(kind=kind, path=p, text=text, sha256=sha)


class MockCaptureReader(CaptureReader):
    """Copies pre-canned fixtures into the run directory before reading.

    The scaffold's worked example uses this so a box-free CI run can
    produce a PASS verdict against known-good captures. Every declared
    kind must come from the fixtures: a file the real rig left in the run
    directory never stands in for one (R207-1).
    """

    def __init__(
        self, run_dir: Path, timeout_s: float, fixtures_dir: Path | None
    ) -> None:
        super().__init__(run_dir, timeout_s)
        self.fixtures_dir = fixtures_dir

    def read(self, kinds: tuple[str, ...]) -> list[CaptureRead]:
        if self.fixtures_dir is None or not self.fixtures_dir.is_dir():
            raise CaptureError(
                "mock run has no fixtures directory (capture.fixtures: "
                f"{self.fixtures_dir})"
            )
        names: dict[str, str] = {}
        missing = []
        for kind in kinds:
            p = self._path_for(kind, self.fixtures_dir)
            if p is None or not p.is_file():
                missing.append(kind)
            else:
                names[kind] = p.name
        if missing:
            raise CaptureError(
                f"mock run has no fixture for {missing!r} in "
                f"{self.fixtures_dir}"
            )
        try:
            self.run_dir.mkdir(parents=True, exist_ok=True)
            for item in self.fixtures_dir.iterdir():
                if item.is_file():
                    shutil.copy2(item, self.run_dir / item.name)
        except OSError as exc:
            raise CaptureError(f"fixtures not copied: {exc}") from exc
        # The files just copied, by name. Looking the kind up again in the
        # run directory could find a leftover instead (R211-Q2).
        return [self._read_one(k, self.run_dir / names[k]) for k in kinds]
