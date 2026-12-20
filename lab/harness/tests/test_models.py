"""Experiment-file parsing (#190)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

# lab/harness/tests -> lab/harness -> lab -> <repo root>
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness.models import (  # noqa: E402
    SEAM_ADMIN_API,
    SEAM_PULL,
    STATUS_HYPOTHESIZED,
    Experiment,
    ExperimentError,
)


AUTH_EXP = Path(__file__).resolve().parent.parent / "experiments" / "auth_ocr.toml"


class ExperimentFileTests(unittest.TestCase):
    def test_worked_example_parses(self) -> None:
        exp = Experiment.from_file(AUTH_EXP)
        self.assertEqual(exp.name, "auth-smoke")
        self.assertEqual(exp.inject.seam, SEAM_ADMIN_API)
        self.assertEqual(exp.status_label, STATUS_HYPOTHESIZED)
        self.assertEqual(exp.predicate.name, "ocr_contains")
        self.assertEqual(exp.predicate.args["needle"], "AUTH")
        self.assertIn("front-panel-ocr", exp.capture.kinds)
        self.assertTrue(exp.template_path().exists())
        self.assertTrue(exp.fixtures_path().is_dir())

    def test_missing_name_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.toml"
            p.write_text(
                'description = "no name"\n'
                '[inject]\nseam = "admin-api"\ntemplate = "t"\n'
                '[capture]\nkinds = ["rs232"]\n'
                '[predicate]\nname = "ocr_contains"\n',
                encoding="utf-8",
            )
            with self.assertRaises(ExperimentError):
                Experiment.from_file(p)

    def test_unknown_seam_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.toml"
            p.write_text(
                'name = "x"\n'
                'description = "x"\n'
                '[inject]\nseam = "ssh"\ntemplate = "t"\n'
                '[capture]\nkinds = ["rs232"]\n'
                '[predicate]\nname = "ocr_contains"\n',
                encoding="utf-8",
            )
            with self.assertRaises(ExperimentError):
                Experiment.from_file(p)

    def test_verified_status_rejected_from_experiment(self) -> None:
        # F6-7: the harness never writes 'verified'. The experiment
        # schema will not accept it either.
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.toml"
            p.write_text(
                'name = "x"\n'
                'description = "x"\n'
                'status_label = "verified"\n'
                '[inject]\nseam = "admin-api"\ntemplate = "t"\n'
                '[capture]\nkinds = ["rs232"]\n'
                '[predicate]\nname = "ocr_contains"\n',
                encoding="utf-8",
            )
            with self.assertRaises(ExperimentError):
                Experiment.from_file(p)

    def test_empty_capture_kinds_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.toml"
            p.write_text(
                'name = "x"\n'
                'description = "x"\n'
                '[inject]\nseam = "admin-api"\ntemplate = "t"\n'
                "[capture]\nkinds = []\n"
                '[predicate]\nname = "ocr_contains"\n',
                encoding="utf-8",
            )
            with self.assertRaises(ExperimentError):
                Experiment.from_file(p)

    def test_path_traversal_name_rejected(self) -> None:
        # R192-A1: name is a path segment under the captures root;
        # '..' and separators must be rejected before the runner can
        # use it to build a path.
        for bad in ("../pwned", "../../etc", "a/b", "a\\b", ".hidden", ""):
            with self.subTest(name=bad):
                with tempfile.TemporaryDirectory() as td:
                    p = Path(td) / "bad.toml"
                    p.write_text(
                        f'name = {bad!r}\n'
                        'description = "x"\n'
                        '[inject]\nseam = "admin-api"\ntemplate = "t"\n'
                        '[capture]\nkinds = ["rs232"]\n'
                        '[predicate]\nname = "ocr_contains"\n',
                        encoding="utf-8",
                    )
                    with self.assertRaises(ExperimentError) as ctx:
                        Experiment.from_file(p)
                    self.assertIn("name=", str(ctx.exception))

    def test_simple_name_accepted(self) -> None:
        for good in ("auth", "auth-smoke", "auth_smoke", "auth.v2", "a1"):
            with self.subTest(name=good):
                with tempfile.TemporaryDirectory() as td:
                    p = Path(td) / "ok.toml"
                    p.write_text(
                        f'name = {good!r}\n'
                        'description = "x"\n'
                        '[inject]\nseam = "admin-api"\ntemplate = "t"\n'
                        '[capture]\nkinds = ["rs232"]\n'
                        '[predicate]\nname = "ocr_contains"\n',
                        encoding="utf-8",
                    )
                    exp = Experiment.from_file(p)
                    self.assertEqual(exp.name, good)

    def test_pull_seam_parses(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ok.toml"
            p.write_text(
                'name = "pull"\n'
                'description = "pull-seam"\n'
                '[inject]\nseam = "pull-seam"\ntemplate = "t"\n'
                '[capture]\nkinds = ["rs232"]\n'
                '[predicate]\nname = "ocr_contains"\n',
                encoding="utf-8",
            )
            exp = Experiment.from_file(p)
            self.assertEqual(exp.inject.seam, SEAM_PULL)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
