"""End-to-end runner tests, using the worked example (#190).

Covers:

* Worked example (AUTH / fixtures present) yields PASS, exit 0.
* A predicate that looks for a needle not present yields FAIL, exit 1.
* A missing-capture mode (no fixtures, no real rig) yields INCOMPLETE,
  exit 3.
* Pull-seam experiment without lab mode yields INCOMPLETE (inject
  refusal), exit 3.
* Exit codes match ``flowgraphs/run_verdict.py``.
* R207-1: only an explicit mock run mocks the inject, and the verdict
  records it.
* R207-2: a broken experiment, environment or predicate argument is
  INCOMPLETE (exit 3), never FAIL (exit 1).
* R207-3: a mock run is labelled ``hypothesized`` at best.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness import inject as inj  # noqa: E402
from lab.harness import predicates as pred  # noqa: E402
from lab.harness import verdict as vd  # noqa: E402
from lab.harness.runner import _main, run  # noqa: E402

HERE = Path(__file__).resolve().parent
AUTH_EXP = HERE.parent / "experiments" / "auth_ocr.toml"
FIXTURES = HERE.parent / "fixtures" / "auth_ocr"
TEMPLATE = HERE.parent / "templates" / "auth.jsonc"
NOW = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)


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
            # The inject has to succeed for the run to reach the capture
            # wait, so stand in for the live client #27 will bring.
            sent = inj.InjectResult("live-1", "admin-api", {"mock": False})
            with mock.patch.object(
                inj.AdminApiClient, "inject", return_value=sent
            ):
                v, _vpath, payload = run(
                    exp, captures_root=Path(td) / "cap", mock_capture=False
                )
            self.assertEqual(v, vd.INCOMPLETE)
            self.assertEqual(payload["verdict"], "INCOMPLETE")
            self.assertIn("front-panel-ocr", payload["reason"])
            self.assertIs(payload["mock"], False)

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
            os.environ.pop("OOB_HARNESS_LAB_MODE", None)
            v, _vpath, payload = run(exp, captures_root=Path(td) / "cap")
            self.assertEqual(v, vd.INCOMPLETE)
            self.assertIn("OOB_HARNESS_LAB_MODE", payload["reason"])


def _clean_env(**extra: str):
    """The environment without any harness variable, plus ``extra``."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("OOB_HARNESS_")}
    return mock.patch.dict(os.environ, {**env, **extra}, clear=True)


def _toml(
    *,
    head: str = 'name = "x"\ndescription = "x"\n',
    inject: str | None = None,
    capture: str | None = None,
    predicate: str = 'name = "ocr_contains"\nargs = { needle = "AUTH" }\n',
) -> str:
    """A valid mock-runnable experiment with one part swapped out."""
    if inject is None:
        inject = f'seam = "admin-api"\ntemplate = {json.dumps(str(TEMPLATE))}\n'
    if capture is None:
        capture = (
            'kinds = ["front-panel-ocr", "rs232"]\ntimeout_s = 0.2\n'
            f"fixtures = {json.dumps(str(FIXTURES))}\n"
        )
    return (
        f"{head}[inject]\n{inject}[capture]\n{capture}"
        f"[predicate]\n{predicate}"
    )


class MockOnlyWhenAskedTests(unittest.TestCase):
    """R207-1: no mock inject, and no PASS, outside an explicit mock run."""

    def _run_with_captures_present(self, **env: str) -> tuple[str, dict]:
        # A box that already shows AUTH: the rig's files are there, but
        # nothing was injected.
        with tempfile.TemporaryDirectory() as td, _clean_env(**env):
            run_dir = Path(td) / "auth-smoke" / "2026-12-25T120000Z"
            run_dir.mkdir(parents=True)
            for item in ("front-panel-ocr.txt", "dct-console.log"):
                (run_dir / item).write_text("AUTH\n", encoding="utf-8")
            v, vpath, payload = run(AUTH_EXP, captures_root=Path(td), now=NOW)
            self.assertEqual(vpath.parent, run_dir)
            self.assertEqual(json.loads(vpath.read_text("utf-8")), payload)
            return v, payload

    def test_captures_present_but_admin_api_unset(self) -> None:
        v, payload = self._run_with_captures_present()
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("OOB_HARNESS_ADMIN_BASE_URL", payload["reason"])
        self.assertIs(payload["mock"], False)

    def test_captures_present_but_admin_api_unreachable(self) -> None:
        v, payload = self._run_with_captures_present(
            OOB_HARNESS_ADMIN_BASE_URL="http://127.0.0.1:1"
        )
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("not reachable", payload["reason"])
        self.assertIs(payload["mock"], False)

    def test_malformed_admin_url_is_incomplete(self) -> None:
        for url in ("http://127.0.0.1:notaport", "http://[::1", "file:///x"):
            with self.subTest(url=url):
                v, _ = self._run_with_captures_present(
                    OOB_HARNESS_ADMIN_BASE_URL=url
                )
                self.assertEqual(v, vd.INCOMPLETE)

    def test_mock_run_is_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as td, _clean_env():
            _, vpath, _ = run(AUTH_EXP, captures_root=Path(td), mock_capture=True)
            disk = json.loads(vpath.read_text("utf-8"))
        self.assertEqual(disk["verdict"], "PASS")
        self.assertIs(disk["mock"], True)

    def test_mock_env_var_mocks_both_halves(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with _clean_env(OOB_HARNESS_MOCK_CAPTURE="1"):
                v, _, payload = run(AUTH_EXP, captures_root=Path(td))
        self.assertEqual(v, vd.PASS)
        self.assertIs(payload["mock"], True)

    def test_mock_run_never_reads_captures_it_did_not_copy(self) -> None:
        # No fixtures declared: files the real rig left in the run
        # directory must not stand in for them.
        body = _toml(capture='kinds = ["front-panel-ocr"]\ntimeout_s = 0.2\n')
        with tempfile.TemporaryDirectory() as td, _clean_env():
            run_dir = Path(td) / "x" / "2026-12-25T120000Z"
            run_dir.mkdir(parents=True)
            (run_dir / "front-panel-ocr.txt").write_text("AUTH", "utf-8")
            v, _, payload = run(
                _write_variant(Path(td), body),
                captures_root=Path(td),
                mock_capture=True,
                now=NOW,
            )
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("fixture", payload["reason"])

    def test_adapter_that_mocks_a_real_run_is_refused(self) -> None:
        # The runner checks what the adapter did, not only what it asked for.
        mocked = inj.AdminApiClient(mock=inj.MockAdminApi())
        with mock.patch.object(inj, "inject_for", return_value=mocked):
            v, payload = self._run_with_captures_present()
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("mock", payload["reason"])

    def test_pull_seam_is_never_a_mock_run(self) -> None:
        body = _toml(
            inject=f'seam = "pull-seam"\ntemplate = {json.dumps(str(TEMPLATE))}\n'
        )
        with tempfile.TemporaryDirectory() as td, _clean_env():
            v, _, payload = run(
                _write_variant(Path(td), body),
                captures_root=Path(td) / "cap",
                mock_capture=True,
            )
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("OOB_HARNESS_LAB_MODE", payload["reason"])
        self.assertIs(payload["mock"], False)


class MockLabelCapTests(unittest.TestCase):
    """R207-3: design note §4, a mock run is ``hypothesized`` at best."""

    BODY = _toml(
        head='name = "x"\ndescription = "x"\nstatus_label = "documented"\n'
    )

    def _label(self, mock_capture: bool) -> tuple[str, str]:
        with tempfile.TemporaryDirectory() as td, _clean_env():
            v, _, payload = run(
                _write_variant(Path(td), self.BODY),
                captures_root=Path(td) / "cap",
                mock_capture=mock_capture,
            )
        return v, payload["status_label"]

    def test_mock_run_is_capped(self) -> None:
        self.assertEqual(self._label(True), (vd.PASS, "hypothesized"))

    def test_real_run_keeps_the_experiment_label(self) -> None:
        self.assertEqual(self._label(False), (vd.INCOMPLETE, "documented"))


class BrokenInputIsIncompleteTests(unittest.TestCase):
    """R207-2: exit 1 means the predicate said no, and nothing else."""

    def _cli(self, *argv: str) -> str:
        err, out = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            code = _main([*argv, "--mock-capture"])
        text = out.getvalue() + err.getvalue()
        self.assertEqual(code, 3, text)
        self.assertIn("RESULT: INCOMPLETE", text)
        self.assertNotIn("Traceback", text)
        return text

    def _cli_body(self, body: str | bytes) -> tuple[str, list[dict]]:
        with tempfile.TemporaryDirectory() as td, _clean_env():
            exp = Path(td) / "exp.toml"
            exp.write_bytes(body if isinstance(body, bytes) else body.encode())
            text = self._cli(str(exp), "--captures-root", str(Path(td) / "cap"))
            verdicts = [
                json.loads(p.read_text("utf-8"))
                for p in Path(td).glob("cap/*/*/verdict.json")
            ]
        return text, verdicts

    def test_baseline_body_passes(self) -> None:
        # Guards the cases below: each fails for its own reason.
        with tempfile.TemporaryDirectory() as td, _clean_env():
            v, _, _ = run(
                _write_variant(Path(td), _toml()),
                captures_root=Path(td) / "cap",
                mock_capture=True,
            )
        self.assertEqual(v, vd.PASS)

    def test_unusable_experiment_files(self) -> None:
        tpl = f"template = {json.dumps(str(TEMPLATE))}\n"
        cases: dict[str, tuple[str | bytes, str]] = {
            "invalid TOML": ("name = \n", "TOML"),
            "not UTF-8": (b'name = "\xff"\n', "TOML"),
            "missing template": (
                _toml(inject='seam = "admin-api"\n'), "inject.template"),
            "missing predicate name": (
                _toml(predicate="args = {}\n"), "predicate.name"),
            "inject not a table": (
                'name = "x"\ndescription = "x"\ninject = "a"\ncapture = 1\n'
                "predicate = 1\n", "inject"),
            "inject.args not a table": (
                _toml(inject=f'seam = "admin-api"\n{tpl}args = "a"\n'),
                "inject.args"),
            "predicate.args not a table": (
                _toml(predicate='name = "ocr_contains"\nargs = 1\n'),
                "predicate.args"),
            "args not JSON": (
                _toml(predicate='name = "ocr_contains"\n'
                      'args = { needle = "AUTH", since = 2026-12-25 }\n'),
                "predicate.args"),
            "args not finite": (
                _toml(predicate='name = "ocr_contains"\n'
                      'args = { needle = "AUTH", x = nan }\n'),
                "predicate.args"),
            "template not a string": (
                _toml(inject='seam = "admin-api"\ntemplate = 5\n'),
                "inject.template"),
            "NUL in template": (
                _toml(inject='seam = "admin-api"\ntemplate = "a\\u0000"\n'),
                "inject.template"),
            "kinds is a string": (
                _toml(capture='kinds = "rs232"\n'), "capture.kinds"),
            "kind leaves the run dir": (
                _toml(capture='kinds = ["../x"]\n'), "capture.kinds"),
            "timeout not a number": (
                _toml(capture='kinds = ["rs232"]\ntimeout_s = "a"\n'),
                "capture.timeout_s"),
            "timeout never ends": (
                _toml(capture='kinds = ["rs232"]\ntimeout_s = inf\n'),
                "capture.timeout_s"),
            "timeout not positive": (
                _toml(capture='kinds = ["rs232"]\ntimeout_s = 0\n'),
                "capture.timeout_s"),
        }
        for label, (body, expect) in cases.items():
            with self.subTest(label):
                text, _ = self._cli_body(body)
                self.assertIn(expect, text)

    def test_nonexistent_and_unreadable_experiment(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            self.assertIn("nope.toml", self._cli(str(Path(td) / "nope.toml")))
            self._cli(td)  # a directory

    def test_unwritable_captures_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            blocker = Path(td) / "file"
            blocker.write_text("", "utf-8")
            self._cli(str(AUTH_EXP), "--captures-root", str(blocker))

    def test_bad_predicate_args_still_write_a_verdict(self) -> None:
        cases = {
            "invalid regex": 'name = "rs232_matches"\nargs = { regex = "(" }\n',
            "regex overflow":
                'name = "rs232_matches"\n'
                'args = { regex = "a{99999999999999999999}" }\n',
            "regex not a string":
                'name = "rs232_matches"\nargs = { regex = 5 }\n',
            "needle not a string":
                'name = "ocr_contains"\nargs = { needle = 5 }\n',
            # An empty needle is in every text: a PASS that checks nothing.
            "needle empty":
                'name = "ocr_contains"\nargs = { needle = "" }\n',
            "hashes not a list":
                'name = "composite_hash_in"\nargs = { hashes = 5 }\n',
            "hash malformed":
                'name = "composite_hash_in"\nargs = { hashes = ["dead"] }\n',
            # Never captured: the predicate did not say no, it never looked.
            "kind not captured":
                'name = "composite_hash_in"\n'
                f'args = {{ hashes = ["{"0" * 64}"] }}\n',
        }
        for label, predicate in cases.items():
            with self.subTest(label):
                _, verdicts = self._cli_body(_toml(predicate=predicate))
                self.assertEqual(len(verdicts), 1)
                self.assertEqual(verdicts[0]["verdict"], "INCOMPLETE")
                self.assertTrue(verdicts[0]["reason"])

    def test_crashing_predicate_writes_a_verdict(self) -> None:
        def boom(_caps: list, _args: dict) -> tuple[bool, str]:
            raise RuntimeError("boom")

        with mock.patch.dict(pred._REGISTRY, {"boom": boom}):
            _, verdicts = self._cli_body(_toml(predicate='name = "boom"\n'))
        self.assertEqual(verdicts[0]["verdict"], "INCOMPLETE")
        self.assertIn("boom", verdicts[0]["reason"])

    def test_undecodable_capture_is_not_a_fail(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "front-panel-ocr.txt").write_bytes(b"\xff\xfe")
            _, verdicts = self._cli_body(
                _toml(
                    capture='kinds = ["front-panel-ocr"]\ntimeout_s = 0.2\n'
                    f"fixtures = {json.dumps(td)}\n"
                )
            )
        self.assertEqual(verdicts[0]["verdict"], "INCOMPLETE")

    def test_unreadable_capture_is_incomplete(self) -> None:
        with mock.patch.object(
            Path, "read_bytes", side_effect=PermissionError("denied")
        ), mock.patch.object(vd, "template_hash", return_value="sha256:0"):
            with tempfile.TemporaryDirectory() as td, _clean_env():
                v, _, payload = run(
                    AUTH_EXP, captures_root=Path(td), mock_capture=True
                )
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("denied", payload["reason"])

    def test_unexpected_error_is_not_exit_one(self) -> None:
        err = io.StringIO()
        with mock.patch(
            "lab.harness.runner.run", side_effect=RuntimeError("bug")
        ), contextlib.redirect_stderr(err):
            self.assertEqual(_main([str(AUTH_EXP)]), 3)
        self.assertIn("RuntimeError: bug", err.getvalue())


class CliExitCodesTests(unittest.TestCase):
    def test_cli_without_a_rig_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as td, _clean_env():
            self.assertEqual(_main([str(AUTH_EXP), "--captures-root", td]), 3)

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
