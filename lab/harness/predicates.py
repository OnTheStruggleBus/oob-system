"""Predicate registry: the harness's verdict is one predicate (#190).

Three builtins — kept tiny on purpose. Experiments name a predicate by
string key; the registry returns a callable that takes the list of
:class:`~lab.harness.capture.CaptureRead` and the predicate's args, and
returns ``(ok: bool, reason: str)``.

Builtins:

* ``ocr_contains(needle)`` — any ``front-panel-ocr`` capture's text
  contains ``needle`` (case-sensitive).
* ``rs232_matches(regex)`` — any ``rs232`` capture matches ``regex``.
* ``composite_hash_in(hashes)`` — the ``front-panel-composite``
  capture's SHA-256 is in the set.

Unknown predicate names raise :class:`PredicateError`. New predicates
register themselves via :func:`register`.
"""

from __future__ import annotations

import re
from typing import Callable

from .capture import CaptureRead


class PredicateError(ValueError):
    pass


Predicate = Callable[[list[CaptureRead], dict], "tuple[bool, str]"]
_REGISTRY: dict[str, Predicate] = {}


def register(name: str, fn: Predicate) -> None:
    if name in _REGISTRY:
        raise PredicateError(f"predicate {name!r} already registered")
    _REGISTRY[name] = fn


def get(name: str) -> Predicate:
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        raise PredicateError(
            f"unknown predicate {name!r}; known: {sorted(_REGISTRY)}"
        ) from exc


def names() -> list[str]:
    return sorted(_REGISTRY)


def _ocr_contains(
    captures: list[CaptureRead], args: dict
) -> tuple[bool, str]:
    try:
        needle = str(args["needle"])
    except KeyError as exc:
        raise PredicateError("ocr_contains: missing arg 'needle'") from exc
    ocr = [c for c in captures if c.kind == "front-panel-ocr"]
    if not ocr:
        return False, "no front-panel-ocr capture was read"
    for cap in ocr:
        if cap.text is not None and needle in cap.text:
            return True, ""
    return False, f"needle {needle!r} not found in front-panel-ocr capture"


def _rs232_matches(
    captures: list[CaptureRead], args: dict
) -> tuple[bool, str]:
    try:
        regex = str(args["regex"])
    except KeyError as exc:
        raise PredicateError("rs232_matches: missing arg 'regex'") from exc
    pat = re.compile(regex)
    logs = [c for c in captures if c.kind == "rs232"]
    if not logs:
        return False, "no rs232 capture was read"
    for cap in logs:
        if cap.text is not None and pat.search(cap.text):
            return True, ""
    return False, f"regex {regex!r} did not match any rs232 capture"


def _composite_hash_in(
    captures: list[CaptureRead], args: dict
) -> tuple[bool, str]:
    try:
        hashes = set(args["hashes"])
    except KeyError as exc:
        raise PredicateError(
            "composite_hash_in: missing arg 'hashes'"
        ) from exc
    comp = [c for c in captures if c.kind == "front-panel-composite"]
    if not comp:
        return False, "no front-panel-composite capture was read"
    for cap in comp:
        if cap.sha256 in hashes:
            return True, ""
    return (
        False,
        "front-panel-composite sha256 "
        + ",".join(sorted(c.sha256 for c in comp))
        + " not in the allowed set",
    )


register("ocr_contains", _ocr_contains)
register("rs232_matches", _rs232_matches)
register("composite_hash_in", _composite_hash_in)
