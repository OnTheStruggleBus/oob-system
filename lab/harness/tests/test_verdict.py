"""Verdict writer: JSON schema + run_verdict.py import (#190)."""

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


class VerdictConstantsTests(unittest.TestCase):
    def test_constants_match_flowgraphs_run_verdict(self) -> None:
        # The architect note §2 fixes that we import, not re-define.
        self.assertEqual(vd.PASS, "PASS")
        self.assertEqual(vd.FAIL, "FAIL")
        self.assertEqual(vd.INCOMPLETE, "INCOMPLETE")
        self.assertEqual(vd.EXIT[vd.PASS], 0)
        self.assertEqual(vd.EXIT[vd.FAIL], 1)
        self.assertEqual(vd.EXIT[vd.INCOMPLETE], 3)


class VerdictJsonTests(unittest.TestCase):
    def test_write_verdict_shape(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "e" / "2026-12-17T000000Z" / "verdict.json"
            payload = vd.write_verdict(
                out_path=out,
                experiment="e",
                commit_sha="abc1234",
                template_hash_="sha256:deadbeef",
                seam="admin-api",
                started_at="2026-12-17T00:00:00Z",
                finished_at="2026-12-17T00:00:01Z",
                predicate_name="ocr_contains",
                predicate_args={"needle": "AUTH"},
                captures=[
                    vd.CaptureRef(
                        path="lab/captures/e/2026-12-17T000000Z/x.txt",
                        kind="front-panel-ocr",
                        sha256="0" * 64,
                    )
                ],
                status_label="hypothesized",
                verdict=vd.PASS,
                reason="",
                mock=False,
            )
            self.assertTrue(out.exists())
            disk = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload, disk)
            for key in (
                "experiment",
                "harness_version",
                "commit_sha",
                "template_hash",
                "seam",
                "started_at",
                "finished_at",
                "predicate",
                "captures",
                "status_label",
                "verdict",
                "reason",
                "mock",
            ):
                self.assertIn(key, disk)
            self.assertEqual(disk["verdict"], "PASS")
            self.assertEqual(disk["status_label"], "hypothesized")
            self.assertEqual(
                disk["predicate"],
                {"name": "ocr_contains", "args": {"needle": "AUTH"}},
            )
            self.assertEqual(len(disk["captures"]), 1)
            self.assertEqual(disk["captures"][0]["kind"], "front-panel-ocr")


class VerdictStatusLabelGuardTests(unittest.TestCase):
    def test_writer_rejects_verified(self) -> None:
        # R192-A2: public-surface defense-in-depth for F6-7. The
        # schema already rejects this at parse time; the writer
        # refuses again in case a caller bypasses the schema.
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "verdict.json"
            with self.assertRaises(ValueError) as ctx:
                vd.write_verdict(
                    out_path=out,
                    experiment="e",
                    commit_sha="abc",
                    template_hash_="sha256:0",
                    seam="admin-api",
                    started_at="2026-12-17T00:00:00Z",
                    finished_at="2026-12-17T00:00:01Z",
                    predicate_name="ocr_contains",
                    predicate_args={"needle": "x"},
                    captures=[],
                    status_label="verified",
                    verdict=vd.PASS,
                    reason="",
                    mock=False,
                )
            self.assertIn("verified", str(ctx.exception))
            self.assertFalse(out.exists())

    def test_writer_rejects_documented_mock(self) -> None:
        # R207-3: the same defense in depth for the mock-run cap.
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "verdict.json"
            with self.assertRaises(ValueError) as ctx:
                vd.write_verdict(
                    out_path=out,
                    experiment="e",
                    commit_sha="abc",
                    template_hash_="sha256:0",
                    seam="admin-api",
                    started_at="2026-12-17T00:00:00Z",
                    finished_at="2026-12-17T00:00:01Z",
                    predicate_name="ocr_contains",
                    predicate_args={"needle": "x"},
                    captures=[],
                    status_label="documented",
                    verdict=vd.PASS,
                    reason="",
                    mock=True,
                )
            self.assertIn("mock", str(ctx.exception))
            self.assertFalse(out.exists())


class TemplateHashTests(unittest.TestCase):
    def test_hash_is_stable_and_prefixed(self) -> None:
        with tempfile.NamedTemporaryFile("wb", delete=False) as f:
            f.write(b"hello\n")
            p = Path(f.name)
        try:
            h1 = vd.template_hash(p)
            h2 = vd.template_hash(p)
            self.assertEqual(h1, h2)
            self.assertTrue(h1.startswith("sha256:"))
            # The hash of "hello\n" is well known; use it as a change
            # detector for the canonicaliser (bytes-as-read for now).
            self.assertEqual(
                h1,
                "sha256:"
                "5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03",
            )
        finally:
            p.unlink()


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
