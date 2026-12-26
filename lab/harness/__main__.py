"""Entry point for ``python3 -m lab.harness``.

The runner lives in :mod:`lab.harness.runner`; this module only wires
``argv`` to its ``_main`` so ``python3 -m lab.harness <exp>`` works out
of the box. See :mod:`lab.harness.runner` for the CLI shape and exit
codes (``0`` PASS, ``1`` FAIL, ``3`` INCOMPLETE — matching
``flowgraphs/run_verdict.py``).

If the runner cannot be loaded, for example because ``python3`` is older
than 3.11 and has no ``tomllib``, that is INCOMPLETE too: an uncaught
import error would exit 1, the FAIL code (R211-Q1).
"""

from __future__ import annotations

import sys

from .console import say

# ``EXIT[INCOMPLETE]`` spelled out, because the module that holds it is
# among those that may not load. A test ties the two together.
_INCOMPLETE_EXIT = 3


def main() -> int:
    try:
        from .runner import _main
    except (ImportError, SyntaxError) as exc:
        say(
            f"RESULT: INCOMPLETE (harness not loadable: {exc}; it needs "
            f"Python 3.12, this is {sys.version.split()[0]})",
            err=True,
        )
        return _INCOMPLETE_EXIT
    return _main()


if __name__ == "__main__":
    sys.exit(main())
