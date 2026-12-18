"""End-to-end runner tests, using the worked example (#190).

Covers:

* Worked example (AUTH / fixtures present) yields PASS, exit 0.
* A predicate that looks for a needle not present yields FAIL, exit 1.
* A missing-capture mode (no fixtures, no real rig) yields INCOMPLETE,
  exit 3.
* Pull-seam experiment without lab mode yields INCOMPLETE (inject
  refusal), exit 3.
* Exit codes match ``flowgraphs/run_verdict.py``.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness import verdict as vd  # noqa: E402
from lab.harness.runner import _main, run  # noqa: E402

HERE = Path(__file__).resolve().parent
AUTH_EXP = HERE.parent / "experiments" / "auth_ocr.toml"


def _write_variant(td: Path, body: str) -> Path:
    p = td / "exp.toml"
    p.write_text(body, encoding="utf-8")
    return p


class WorkedExampleTests(unittest.TestCase):
    def test_pass_against_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            v, vpath, payload = run(
                AUTH_EXP,
                captures_root=Path(td),
                mock_capture=True,
            )
            self.assertEqual(v, vd.PASS)
            self.assertTrue(vpath.exists())
            self.assertEqual(payload["verdict"], "PASS")
            self.assertEqual(payload["status_label"], "hypothesized")
            self.assertEqual(payload["seam"], "admin-api")
            self.assertEqual(
                payload["predicate"]["name"], "ocr_contains"
            )
            # The verdict JSON lives at the documented path shape.
            self.assertEqual(vpath.name, "verdict.json")
            self.assertEqual(vpath.parent.parent.name, "auth-smoke")
            # Template hash is prefixed and hex.
            self.assertTrue(
                payload["template_hash"].startswith("sha256:")
            )

    def test_fail_when_needle_absent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exp = _write_variant(
                Path(td),
                'name = "auth-smoke-fail"\n'
                'description = "flipped needle"\n'
                'status_label = "hypothesized"\n'
                '[inject]\nseam = "admin-api"\n'
                f'template = {json.dumps(str(AUTH_EXP.parent.parent / "templates" / "auth.jsonc"))}\n'
                "args = { serial = \"SIM\" }\n"
                '[capture]\nkinds = ["front-panel-ocr"]\n'
                "timeout_s = 2.0\n"
                f"fixtures = {json.dumps(str(HERE.parent / 'fixtures' / 'auth_ocr'))}\n"
                '[predicate]\nname = "ocr_contains"\n'
                'args = { needle = "DENY" }\n',
            )
            v, _vpath, payload = run(
                exp, captures_root=Path(td) / "cap", mock_capture=True
            )
            self.assertEqual(v, vd.FAIL)
            self.assertEqual(payload["verdict"], "FAIL")
            self.assertIn("DENY", payload["reason"])

    def test_incomplete_when_no_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # Experiment with no fixtures declared, run without mock
            # capture — the reader will time out quickly.
            exp = _write_variant(
                Path(td),
                'name = "auth-smoke-nofix"\n'
                'description = "no fixtures"\n'
                'status_label = "hypothesized"\n'
                '[inject]\nseam = "admin-api"\n'
                f'template = {json.dumps(str(AUTH_EXP.parent.parent / "templates" / "auth.jsonc"))}\n'
                "args = { serial = \"SIM\" }\n"
                '[capture]\nkinds = ["front-panel-ocr"]\n'
                "timeout_s = 0.1\n"
                '[predicate]\nname = "ocr_contains"\n'
                'args = { needle = "AUTH" }\n',
            )
            v, _vpath, payload = run(
                exp, captures_root=Path(td) / "cap", mock_capture=False
            )
            self.assertEqual(v, vd.INCOMPLETE)
            self.assertEqual(payload["verdict"], "INCOMPLETE")
            self.assertIn("front-panel-ocr", payload["reason"])

    def test_pull_seam_without_lab_mode_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exp = _write_variant(
                Path(td),
                'name = "pull-smoke"\n'
                'description = "pull-seam needs lab mode"\n'
                'status_label = "hypothesized"\n'
                '[inject]\nseam = "pull-seam"\n'
                f'template = {json.dumps(str(AUTH_EXP.parent.parent / "templates" / "auth.jsonc"))}\n'
                '[capture]\nkinds = ["rs232"]\n'
                "timeout_s = 0.1\n"
                '[predicate]\nname = "ocr_contains"\n'
                'args = { needle = "x" }\n',
            )
            import os
            os.environ.pop("OOB_HARNESS_LAB_MODE", None)
            v, _vpath, payload = run(exp, captures_root=Path(td) / "cap")
            self.assertEqual(v, vd.INCOMPLETE)
            self.assertIn("OOB_HARNESS_LAB_MODE", payload["reason"])


class CliExitCodesTests(unittest.TestCase):
    def test_cli_pass_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            code = _main(
                [
                    str(AUTH_EXP),
                    "--captures-root",
                    td,
                    "--mock-capture",
                ]
            )
            self.assertEqual(code, 0)

    def test_cli_exit_codes_match_run_verdict(self) -> None:
        self.assertEqual(vd.EXIT[vd.PASS], 0)
        self.assertEqual(vd.EXIT[vd.FAIL], 1)
        self.assertEqual(vd.EXIT[vd.INCOMPLETE], 3)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
