"""Inject adapters: oob-dac admin API (#27) and oob-mux pull seam (#15).

Both are **stubs** for the #190 scaffold. The architect note
(#190 comment #7826281725) fixes the contract:

* ``AdminApiClient`` targets the three verbs the AUTH worked example
  needs — ``POST /units/{serial}/auth``, ``GET /units/{serial}/state``,
  ``GET /audit?op=auth&since=...``. The real client reads
  ``OOB_HARNESS_ADMIN_BASE_URL`` and talks REST once #27 lands; until
  then it refuses. :class:`MockAdminApi` returns canned responses
  sufficient to drive the fixtures, and is used only when the caller
  asks for a mock run (R207-1) — never as a fallback.
* :class:`SeamClient` for the #15 AF_UNIX pull seam. Lab-mode-only: it
  refuses to open unless ``OOB_HARNESS_LAB_MODE=1`` AND the experiment
  declares the pull seam. The scaffold ships a refusing stub — real seam
  wiring arrives with a real box (G1 follow-up #191).

**Policy-layer boundary (F6-11, F6-10):** every inject goes through
oob-dac's command layer. The harness never dials around it.
"""

from __future__ import annotations

import http.client
import os
import urllib.request
from dataclasses import dataclass


LAB_MODE_ENV = "OOB_HARNESS_LAB_MODE"
ADMIN_BASE_ENV = "OOB_HARNESS_ADMIN_BASE_URL"


class InjectError(RuntimeError):
    """Inject could not be performed; message explains the seam and cause."""


@dataclass
class InjectResult:
    """What an adapter did. ``detail["mock"]`` is required, ``True`` or
    ``False``; the runner refuses a result without it."""

    submission_id: str
    seam: str
    detail: dict[str, object]


class MockAdminApi:
    """Canned responses for the AUTH worked example.

    The verb set matches the architect note:
      - ``POST /units/{serial}/auth`` returns a submission id;
      - ``GET /units/{serial}/state`` returns the last-known OSD/d-screen
        state (secondary cross-check; the capture rig is the oracle);
      - ``GET /audit?op=auth&since=...`` returns the policy-layer audit
        entries the harness correlates against.
    """

    def __init__(self) -> None:
        self._submissions: dict[str, dict[str, object]] = {}
        self._audit: list[dict[str, object]] = []

    def post_auth(
        self, serial: str, args: dict[str, object] | None = None
    ) -> dict[str, object]:
        sid = f"mock-auth-{serial}-{len(self._submissions) + 1:04d}"
        entry = {
            "submission_id": sid,
            "serial": serial,
            "op": "auth",
            "args": dict(args or {}),
        }
        self._submissions[sid] = entry
        self._audit.append(entry)
        return {"submission_id": sid}

    def get_state(self, serial: str) -> dict[str, object]:
        return {
            "serial": serial,
            "osd": "AUTH",  # hypothesized; the capture rig is the oracle
            "d02": "E 00",
        }

    def get_audit(
        self, op: str = "auth", since: str | None = None
    ) -> list[dict[str, object]]:
        return [e for e in self._audit if e.get("op") == op]


class AdminApiClient:
    """Thin REST client; injects into ``mock`` only when given one.

    Without a mock it refuses whenever the message cannot really be sent
    (R207-1): a run that injected nothing must not reach the predicate.

    The admin API's shape is pinned to the architect note's three verbs
    only. When #27 lands we swap in codegen from its openapi.json
    without touching callers.
    """

    def __init__(
        self,
        base_url: str | None = None,
        mock: MockAdminApi | None = None,
    ) -> None:
        self.base_url = base_url or os.environ.get(ADMIN_BASE_ENV)
        self._mock = mock

    def _reachable(self) -> bool:
        # R192-A4: restrict the probe to http/https so a misconfigured
        # OOB_HARNESS_ADMIN_BASE_URL (file://, ftp://, …) cannot ask
        # urllib to open something that is not an HTTP endpoint.
        if not self.base_url or not self.base_url.startswith(
            ("http://", "https://")
        ):
            return False
        try:
            with urllib.request.urlopen(  # noqa: S310 — probe, timeout-bound, scheme-restricted above
                self.base_url, timeout=0.25
            ):
                return True
        except (OSError, http.client.HTTPException, ValueError):
            # URLError is an OSError; the other two are a malformed URL
            # (bad port, bad IPv6 literal) or a non-HTTP answer (R207-2).
            return False

    def inject(self, serial: str, args: dict[str, object]) -> InjectResult:
        if self._mock is not None:
            res = self._mock.post_auth(serial, args)
            return InjectResult(
                submission_id=str(res["submission_id"]),
                seam="admin-api",
                detail={"mock": True, "serial": serial},
            )
        if not self.base_url:
            raise InjectError(
                f"no admin API: {ADMIN_BASE_ENV} is not set, so nothing was"
                " injected (--mock-capture runs against the mock)"
            )
        if self._reachable():
            # When #27 lands: POST f"{self.base_url}/units/{serial}/auth"
            # with JSON=args, parse submission_id, return InjectResult.
            raise InjectError(
                "real admin API reachable; the scaffold has no live client"
                " (follow-up when #27 lands)"
            )
        raise InjectError(
            f"admin API not reachable over http(s) at {ADMIN_BASE_ENV}, so"
            " nothing was injected"
        )


class SeamClient:
    """``oob-mux`` pull seam adapter — lab-mode-only (F6-11).

    The scaffold refuses every call unless **both** gates are satisfied
    (R192-A3, from the oob-architect design note on #190 §1):

    1. the local environment declares ``OOB_HARNESS_LAB_MODE=1``, and
    2. the oob-dac admin API confirms ``lab_mode=on`` on the install
       (reusing #23's owner-role + confirmation-token pattern, same
       shape as the sacrificial-only CDL lock).

    The scaffold implements (1) as the env check below and (2) as the
    :meth:`_assert_lab_mode_on_dac` stub, which raises until the real
    admin API (#27) exposes a ``lab_mode`` gate. Real seam dial-in
    arrives with the G1 real-box experiment (#191); this class's
    docstring is the contract the follow-up must satisfy before the
    stub is replaced.
    """

    def __init__(
        self, admin_api: AdminApiClient | None = None
    ) -> None:
        # Held but not used in the scaffold — see _assert_lab_mode_on_dac.
        # #191 wires the real check through this client.
        self._admin_api = admin_api

    def _assert_lab_mode_on_dac(self) -> None:
        """Design-note §1 gate (2): admin-API says ``lab_mode=on``.

        The scaffold cannot confirm this yet (no real admin API). We
        raise rather than silently pass so #191 cannot accidentally
        ship a pull-seam inject that bypasses the policy layer.
        """
        raise InjectError(
            "pull-seam inject requires admin-API lab_mode=on; the "
            "scaffold cannot confirm this (oob-dac admin API #27 "
            "pending). The G1 real-box experiment (#191) wires the "
            "real check."
        )

    def inject(self, _serial: str, _args: dict[str, object]) -> InjectResult:
        if os.environ.get(LAB_MODE_ENV) != "1":
            raise InjectError(
                "pull-seam inject requires OOB_HARNESS_LAB_MODE=1 "
                "(F6-11 / #190 architect-note §1 gate 1)"
            )
        # Gate (2): the admin-API dial. Scaffold stub raises
        # unconditionally; #191 replaces this with a real call.
        self._assert_lab_mode_on_dac()
        raise InjectError(  # pragma: no cover — unreachable while gate 2 raises
            "pull-seam inject is a scaffold stub; real wiring lands with "
            "the capture rig (#45) and the G1 real-box experiment (#191)"
        )


def inject_for(
    experiment_seam: str, *, mock: bool = False
) -> AdminApiClient | SeamClient:
    """Pick the adapter for an experiment's declared seam.

    ``mock`` is the runner's explicit mock run; the pull seam has none.
    """
    if experiment_seam == "admin-api":
        return AdminApiClient(mock=MockAdminApi() if mock else None)
    if experiment_seam == "pull-seam":
        return SeamClient()
    raise InjectError(f"unknown seam {experiment_seam!r}")
