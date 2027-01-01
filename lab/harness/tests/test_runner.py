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
* R211-Q1: the exit code survives a console that cannot be written and a
  Python that cannot load the runner.
"""

from __future__ import annotations

import contextlib
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness import __main__ as entry  # noqa: E402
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
        # A box that already shows AUTH: rig files sit in a same-second
        # run directory, but nothing was injected. The run must neither
        # reuse that directory nor be fooled into PASS by its files
        # (#227).
        with tempfile.TemporaryDirectory() as td, _clean_env(**env):
            stale = Path(td) / "auth-smoke" / "2026-12-25T120000Z"
            stale.mkdir(parents=True)
            for item in ("front-panel-ocr.txt", "dct-console.log"):
                (stale / item).write_text("AUTH\n", encoding="utf-8")
            v, vpath, payload = run(AUTH_EXP, captures_root=Path(td), now=NOW)
            # A fresh sibling directory; the stale one is left alone.
            self.assertNotEqual(vpath.parent, stale)
            self.assertEqual(vpath.parent.parent, stale.parent)
            self.assertTrue(vpath.parent.name.startswith("2026-12-25T120000Z"))
            self.assertEqual(
                (stale / "front-panel-ocr.txt").read_text("utf-8"), "AUTH\n"
            )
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

    def test_reachable_admin_api_is_still_a_refusal(self) -> None:
        # R211-Q3: something answers, but there is no live client (#27).
        hits: list[str] = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802 — http.server's name
                hits.append(self.path)
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_args: object) -> None:
                pass

        with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                v, payload = self._run_with_captures_present(
                    OOB_HARNESS_ADMIN_BASE_URL=(
                        f"http://127.0.0.1:{server.server_port}"
                    ),
                    no_proxy="127.0.0.1",
                )
            finally:
                server.shutdown()
        self.assertTrue(hits)
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("inject failed", payload["reason"])
        self.assertIs(payload["mock"], False)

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

    def _mock_run_with_leftover(
        self, kinds: list[str], fixture: str, leftover: str
    ) -> tuple[str, dict]:
        """A mock run whose fixture says DENY, over a rig file saying AUTH."""
        with tempfile.TemporaryDirectory() as td, _clean_env():
            fixtures = Path(td) / "fixtures"
            fixtures.mkdir()
            (fixtures / fixture).write_text("DENY", "utf-8")
            run_dir = Path(td) / "x" / "2026-12-25T120000Z"
            run_dir.mkdir(parents=True)
            (run_dir / leftover).write_text("AUTH", "utf-8")
            body = _toml(
                capture=f"kinds = {json.dumps(kinds)}\ntimeout_s = 0.2\n"
                f"fixtures = {json.dumps(str(fixtures))}\n",
                predicate='name = "saw_auth"\n',
            )

            def saw_auth(caps: list, _args: dict) -> tuple[bool, str]:
                return any("AUTH" in c.text for c in caps), "no AUTH"

            with mock.patch.dict(pred._REGISTRY, {"saw_auth": saw_auth}):
                v, _, payload = run(
                    _write_variant(Path(td), body),
                    captures_root=Path(td),
                    mock_capture=True,
                    now=NOW,
                )
        return v, payload

    def test_mock_run_needs_a_fixture_for_every_kind(self) -> None:
        # R211-Q3: one kind has a fixture; the rig left the other.
        v, payload = self._mock_run_with_leftover(
            ["rs232", "front-panel-ocr"], "dct-console.log", "front-panel-ocr.txt"
        )
        self.assertEqual(v, vd.INCOMPLETE)
        self.assertIn("no fixture for ['front-panel-ocr']", payload["reason"])

    def test_mock_run_reads_the_fixture_not_a_same_kind_leftover(self) -> None:
        # R211-Q2: a custom kind resolves to foo.txt before foo.
        v, payload = self._mock_run_with_leftover(["foo"], "foo", "foo.txt")
        self.assertEqual(v, vd.FAIL)
        self.assertEqual(
            [Path(c["path"]).name for c in payload["captures"]], ["foo"]
        )

    def test_adapter_that_does_not_say_is_refused(self) -> None:
        # A live client that forgets the key must not pass for a real inject.
        for mock_capture in (False, True):
            with self.subTest(mock_capture=mock_capture), mock.patch.object(
                inj.AdminApiClient,
                "inject",
                return_value=inj.InjectResult("id", "admin-api", {}),
            ), tempfile.TemporaryDirectory() as td, _clean_env():
                v, _, payload = run(
                    AUTH_EXP,
                    captures_root=Path(td),
                    mock_capture=mock_capture,
                )
                self.assertEqual(v, vd.INCOMPLETE)
                self.assertIn("inject detail", payload["reason"])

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


class ConsoleTests(unittest.TestCase):
    """R211-Q1: the exit code is the verdict's, whatever happens to the
    console. Run as a process: the interpreter's own exit flush counts."""

    DENY = _toml(predicate='name = "ocr_contains"\nargs = { needle = "NO" }\n')
    CASES = (
        ("PASS", _toml(), ["--mock-capture"], 0),
        ("FAIL", DENY, ["--mock-capture"], 1),
        ("INCOMPLETE", _toml(), [], 3),
        ("unusable experiment", "name = \n", [], 3),
    )

    def _spawn(
        self, body: str, flags: list[str], cap: str = "cap", **kw: object
    ) -> "subprocess.CompletedProcess[bytes]":
        env = {k: v for k, v in os.environ.items() if not k.startswith("OOB_HARNESS_")}
        env.update(kw.pop("env", {}))  # type: ignore[call-overload]
        with tempfile.TemporaryDirectory() as td:
            return subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lab.harness",
                    str(_write_variant(Path(td), body)),
                    "--captures-root",
                    str(Path(td) / cap),
                    *flags,
                ],
                cwd=_REPO_ROOT,
                env=env,
                timeout=60,
                **kw,
            )

    def test_closed_pipe_keeps_the_exit_code(self) -> None:
        for unbuffered in ("", "1"):
            for label, body, flags, expect in self.CASES:
                with self.subTest(label, unbuffered=unbuffered):
                    r, w = os.pipe()
                    os.close(r)
                    try:
                        done = self._spawn(
                            body,
                            flags,
                            stdout=w,
                            stderr=w,
                            env={"PYTHONUNBUFFERED": unbuffered},
                        )
                    finally:
                        os.close(w)
                    self.assertEqual(done.returncode, expect)

    def test_unencodable_path_is_escaped(self) -> None:
        done = self._spawn(
            self.DENY,
            ["--mock-capture"],
            cap="caf\u00e9",
            capture_output=True,
            env={"PYTHONIOENCODING": "ascii"},
        )
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn(b"RESULT: FAIL", done.stdout)
        self.assertIn(b"caf\\xe9", done.stdout)

    def test_runner_that_cannot_be_imported_is_incomplete(self) -> None:
        # What a Python older than 3.11 hits: no tomllib.
        done = subprocess.run(
            [
                sys.executable,
                "-c",
                "import runpy, sys; sys.modules['tomllib'] = None;"
                "runpy.run_module('lab.harness', run_name='__main__')",
            ],
            cwd=_REPO_ROOT,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(done.returncode, vd.EXIT[vd.INCOMPLETE], done.stderr)
        self.assertIn(b"RESULT: INCOMPLETE", done.stderr)
        self.assertIn(b"tomllib", done.stderr)

    def test_result_line_marks_only_mock_runs(self) -> None:
        # R211-Q3: the only mock marker on the console.
        mocked = self._spawn(_toml(), ["--mock-capture"], capture_output=True)
        self.assertIn(b"RESULT: PASS", mocked.stdout)
        self.assertIn(b"mock=true", mocked.stdout)
        real = self._spawn(_toml(), [], capture_output=True)
        self.assertIn(b"RESULT: INCOMPLETE", real.stdout)
        self.assertNotIn(b"mock=true", real.stdout)


class UniqueRunDirTests(unittest.TestCase):
    """#227: runs that share a whole-second stamp keep separate
    directories, and no run's verdict is overwritten."""

    def test_same_instant_runs_do_not_collide(self) -> None:
        # One injected clock for both runs: whole-second naming alone
        # would put them in a single directory and lose the first
        # verdict. No sleeping, no reliance on sub-second timing.
        with tempfile.TemporaryDirectory() as td, _clean_env():
            _, p1, pay1 = run(
                AUTH_EXP, captures_root=Path(td), mock_capture=True, now=NOW
            )
            _, p2, pay2 = run(
                AUTH_EXP, captures_root=Path(td), mock_capture=True, now=NOW
            )
            # Two distinct run directories, both surviving on disk.
            self.assertNotEqual(p1.parent, p2.parent)
            self.assertTrue(p1.exists())
            self.assertTrue(p2.exists())
            # Both grow from the same whole-second stamp.
            for p in (p1, p2):
                self.assertTrue(p.parent.name.startswith("2026-12-25T120000Z"))
            # Each verdict on disk is the one its own run returned:
            # neither was clobbered by the other.
            self.assertEqual(json.loads(p1.read_text("utf-8")), pay1)
            self.assertEqual(json.loads(p2.read_text("utf-8")), pay2)
            self.assertEqual(pay1["verdict"], "PASS")
            self.assertEqual(pay2["verdict"], "PASS")
            # One experiment directory holding exactly the two runs.
            runs = sorted(
                p.name for p in (Path(td) / "auth-smoke").iterdir()
            )
            self.assertEqual(len(runs), 2)

    def test_make_run_dir_is_race_safe(self) -> None:
        # The atomic mkdir must hand every caller a distinct directory
        # even under real concurrency on one shared stamp. Cheap: a
        # few worker threads, directory creation only.
        import concurrent.futures

        from lab.harness.runner import _make_run_dir

        with tempfile.TemporaryDirectory() as td:
            exp_root = Path(td) / "exp"
            base = "2026-12-25T120000Z"
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                dirs = list(
                    ex.map(lambda _i: _make_run_dir(exp_root, base), range(32))
                )
            self.assertEqual(len({str(d) for d in dirs}), 32)
            self.assertTrue(all(d.is_dir() for d in dirs))
            self.assertTrue(all(d.name.startswith(base) for d in dirs))


class CliExitCodesTests(unittest.TestCase):
    def test_cli_fail_exits_one(self) -> None:
        # R211-Q3: a genuine "no" keeps its own code.
        with tempfile.TemporaryDirectory() as td, _clean_env():
            exp = _write_variant(Path(td), ConsoleTests.DENY)
            argv = [str(exp), "--captures-root", str(Path(td) / "cap")]
            self.assertEqual(_main([*argv, "--mock-capture"]), 1)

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
        self.assertEqual(entry._INCOMPLETE_EXIT, vd.EXIT[vd.INCOMPLETE])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
