"""Capture reader: fixture copy + timeout (#190)."""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness.capture import (  # noqa: E402
    CaptureError,
    CaptureReader,
    MockCaptureReader,
)


FIXTURES = (
    Path(__file__).resolve().parent.parent / "fixtures" / "auth_ocr"
)


class MockCaptureReaderTests(unittest.TestCase):
    def test_copies_fixtures_and_reads(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            run_dir = Path(td) / "run"
            reader = MockCaptureReader(
                run_dir=run_dir, timeout_s=2.0, fixtures_dir=FIXTURES
            )
            caps = reader.read(("front-panel-ocr", "rs232"))
            self.assertEqual({c.kind for c in caps}, {"front-panel-ocr", "rs232"})
            ocr = next(c for c in caps if c.kind == "front-panel-ocr")
            self.assertEqual(ocr.text.strip(), "AUTH")
            # The file ended up in the run dir with the canonical name.
            self.assertTrue((run_dir / "front-panel-ocr.txt").exists())
            # SHA-256 is stable and hex.
            self.assertEqual(len(ocr.sha256), 64)
            int(ocr.sha256, 16)

    def test_timeout_when_no_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            run_dir = Path(td) / "run"
            run_dir.mkdir()
            reader = CaptureReader(run_dir=run_dir, timeout_s=0.2)
            t0 = time.monotonic()
            with self.assertRaises(CaptureError) as ctx:
                reader.read(("front-panel-ocr",))
            self.assertLess(time.monotonic() - t0, 2.0)
            self.assertIn("front-panel-ocr", str(ctx.exception))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
