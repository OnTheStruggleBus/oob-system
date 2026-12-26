"""Predicate registry + builtins (#190)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness.capture import CaptureRead  # noqa: E402
from lab.harness.predicates import (  # noqa: E402
    PredicateError,
    get,
    names,
)


class PredicatesTests(unittest.TestCase):
    def test_builtins_registered(self) -> None:
        self.assertEqual(
            set(names()),
            {"ocr_contains", "rs232_matches", "composite_hash_in"},
        )

    def test_ocr_contains_pass(self) -> None:
        caps = [
            CaptureRead(
                kind="front-panel-ocr",
                path=Path("/dev/null"),
                text="AUTH\n",
                sha256="0" * 64,
            )
        ]
        ok, reason = get("ocr_contains")(caps, {"needle": "AUTH"})
        self.assertTrue(ok)
        self.assertEqual(reason, "")

    def test_ocr_contains_fail(self) -> None:
        caps = [
            CaptureRead(
                kind="front-panel-ocr",
                path=Path("/dev/null"),
                text="DENY\n",
                sha256="0" * 64,
            )
        ]
        ok, reason = get("ocr_contains")(caps, {"needle": "AUTH"})
        self.assertFalse(ok)
        self.assertIn("AUTH", reason)

    def test_ocr_contains_no_capture(self) -> None:
        # R207-2: nothing was looked at, so this is not a "no".
        with self.assertRaises(PredicateError) as ctx:
            get("ocr_contains")([], {"needle": "AUTH"})
        self.assertIn("front-panel-ocr", str(ctx.exception))

    def test_ocr_contains_missing_arg(self) -> None:
        with self.assertRaises(PredicateError):
            get("ocr_contains")([], {})

    def test_rs232_matches_pass(self) -> None:
        caps = [
            CaptureRead(
                kind="rs232",
                path=Path("/dev/null"),
                text="STATE: AUTH\nE 00\n",
                sha256="0" * 64,
            )
        ]
        ok, _ = get("rs232_matches")(caps, {"regex": r"E 00"})
        self.assertTrue(ok)

    def test_composite_hash_in_pass(self) -> None:
        caps = [
            CaptureRead(
                kind="front-panel-composite",
                path=Path("/dev/null"),
                text=None,
                sha256="dead" * 16,
            )
        ]
        ok, _ = get("composite_hash_in")(caps, {"hashes": ["dead" * 16]})
        self.assertTrue(ok)

    def test_unknown_predicate(self) -> None:
        with self.assertRaises(PredicateError):
            get("nope")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
