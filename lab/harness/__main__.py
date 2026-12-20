"""Entry point for ``python3 -m lab.harness``.

The runner lives in :mod:`lab.harness.runner`; this module only wires
``argv`` to its ``_main`` so ``python3 -m lab.harness <exp>`` works out
of the box. See :mod:`lab.harness.runner` for the CLI shape and exit
codes (``0`` PASS, ``1`` FAIL, ``3`` INCOMPLETE — matching
``flowgraphs/run_verdict.py``).
"""

from __future__ import annotations

import sys

from .runner import _main

if __name__ == "__main__":
    sys.exit(_main())
