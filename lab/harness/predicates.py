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

A predicate returns ``False`` only when it looked and the answer was no.
An unknown name, a bad argument, or a capture that is absent or not text
raises :class:`PredicateError`, which the runner records as INCOMPLETE
(R207-2). New predicates register themselves via :func:`register`.
"""

from __future__ import annotations

import re
from typing import Callable

from .capture import CaptureRead


# Capture digests are lowercase hex SHA-256; anything else never matches.
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


class PredicateError(ValueError):
    """The predicate could not be evaluated; this is not a "no"."""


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


def _text_arg(predicate: str, args: dict, key: str) -> str:
    """A non-empty string argument (an empty one would match anything)."""
    if key not in args:
        raise PredicateError(f"{predicate}: missing arg {key!r}")
    value = args[key]
    if not isinstance(value, str) or not value:
        raise PredicateError(
            f"{predicate}: {key} must be a non-empty string, got {value!r}"
        )
    return value


def _of_kind(captures: list[CaptureRead], kind: str) -> list[CaptureRead]:
    found = [c for c in captures if c.kind == kind]
    if not found:
        raise PredicateError(f"no {kind} capture was read")
    return found


def _texts(captures: list[CaptureRead], kind: str) -> list[str]:
    texts = [c.text for c in _of_kind(captures, kind)]
    if None in texts:
        raise PredicateError(f"{kind} capture is not UTF-8 text")
    return [t for t in texts if t is not None]


def _ocr_contains(
    captures: list[CaptureRead], args: dict
) -> tuple[bool, str]:
    needle = _text_arg("ocr_contains", args, "needle")
    if any(needle in text for text in _texts(captures, "front-panel-ocr")):
        return True, ""
    return False, f"needle {needle!r} not found in front-panel-ocr capture"


def _rs232_matches(
    captures: list[CaptureRead], args: dict
) -> tuple[bool, str]:
    regex = _text_arg("rs232_matches", args, "regex")
    try:
        pat = re.compile(regex)
    except (re.error, OverflowError, RecursionError) as exc:
        raise PredicateError(
            f"rs232_matches: invalid regex {regex!r}: {exc}"
        ) from exc
    if any(pat.search(text) for text in _texts(captures, "rs232")):
        return True, ""
    return False, f"regex {regex!r} did not match any rs232 capture"


def _composite_hash_in(
    captures: list[CaptureRead], args: dict
) -> tuple[bool, str]:
    if "hashes" not in args:
        raise PredicateError("composite_hash_in: missing arg 'hashes'")
    hashes = args["hashes"]
    if (
        not isinstance(hashes, list)
        or not hashes
        or not all(isinstance(h, str) and _SHA256_RE.fullmatch(h) for h in hashes)
    ):
        raise PredicateError(
            "composite_hash_in: hashes must be a non-empty list of lowercase "
            f"hex SHA-256 digests, got {hashes!r}"
        )
    comp = _of_kind(captures, "front-panel-composite")
    if any(cap.sha256 in hashes for cap in comp):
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
