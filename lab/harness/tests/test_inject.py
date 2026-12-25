"""Inject adapters: mock admin API, pull-seam refusal (#190)."""

from __future__ import annotations

import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from lab.harness.inject import (  # noqa: E402
    AdminApiClient,
    InjectError,
    MockAdminApi,
    SeamClient,
    inject_for,
)


class MockAdminApiTests(unittest.TestCase):
    def test_post_auth_returns_submission_id_and_records_audit(self) -> None:
        m = MockAdminApi()
        res = m.post_auth("SIM-0", {"serial": "SIM-0"})
        self.assertIn("submission_id", res)
        audit = m.get_audit("auth")
        self.assertEqual(len(audit), 1)
        self.assertEqual(audit[0]["op"], "auth")
        self.assertEqual(audit[0]["serial"], "SIM-0")

    def test_get_state_returns_osd_and_d02(self) -> None:
        m = MockAdminApi()
        state = m.get_state("SIM-0")
        self.assertEqual(state["osd"], "AUTH")
        self.assertEqual(state["d02"], "E 00")


class AdminApiClientTests(unittest.TestCase):
    def test_refuses_without_env(self) -> None:
        # R207-1: no admin API and no mock asked for is a refusal.
        os.environ.pop("OOB_HARNESS_ADMIN_BASE_URL", None)
        with self.assertRaises(InjectError) as ctx:
            AdminApiClient().inject("SIM-1", {"serial": "SIM-1"})
        self.assertIn("OOB_HARNESS_ADMIN_BASE_URL", str(ctx.exception))

    def test_explicit_mock_injects(self) -> None:
        client = AdminApiClient(mock=MockAdminApi())
        res = client.inject("SIM-1", {"serial": "SIM-1"})
        self.assertEqual(res.seam, "admin-api")
        self.assertTrue(res.detail["mock"])
        self.assertTrue(res.submission_id.startswith("mock-auth-"))

    def test_reachable_rejects_non_http_scheme(self) -> None:
        # R192-A4: a misconfigured base URL (file://, ftp://, …) must
        # not be probed by urllib. The client refuses (R207-1).
        for bad in (
            "file:///etc/passwd",
            "ftp://example/",
            "",
        ):
            with self.subTest(base_url=bad):
                client = AdminApiClient(base_url=bad)
                self.assertFalse(client._reachable())
                with self.assertRaises(InjectError):
                    client.inject("SIM", {})


class SeamClientTests(unittest.TestCase):
    def test_refuses_without_lab_mode(self) -> None:
        os.environ.pop("OOB_HARNESS_LAB_MODE", None)
        with self.assertRaises(InjectError) as ctx:
            SeamClient().inject("SIM", {})
        self.assertIn("OOB_HARNESS_LAB_MODE", str(ctx.exception))

    def test_refuses_with_lab_mode_env_but_no_dac_gate(self) -> None:
        # R192-A3: even with the env gate set, the scaffold refuses
        # because the admin-API lab_mode=on dial (design-note §1 gate
        # 2) is not wired yet (#27 pending; #191 wires it).
        os.environ["OOB_HARNESS_LAB_MODE"] = "1"
        try:
            with self.assertRaises(InjectError) as ctx:
                SeamClient().inject("SIM", {})
            self.assertIn("lab_mode=on", str(ctx.exception))
        finally:
            os.environ.pop("OOB_HARNESS_LAB_MODE", None)


class InjectForTests(unittest.TestCase):
    def test_admin_api(self) -> None:
        self.assertIsInstance(inject_for("admin-api"), AdminApiClient)

    def test_mock_is_opt_in(self) -> None:
        os.environ.pop("OOB_HARNESS_ADMIN_BASE_URL", None)
        with self.assertRaises(InjectError):
            inject_for("admin-api").inject("SIM", {})
        res = inject_for("admin-api", mock=True).inject("SIM", {})
        self.assertTrue(res.detail["mock"])

    def test_pull_seam(self) -> None:
        self.assertIsInstance(inject_for("pull-seam"), SeamClient)

    def test_unknown(self) -> None:
        with self.assertRaises(InjectError):
            inject_for("ftp")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
