"""Fail on a module with no docstring, a shell or JS file with no header, or a non-ASCII comment.

Run `python harness/prose.py [--javascript] [PATH ...]`; PATHs narrow the check to those paths.
Ruff's `RUF001`-`RUF003` miss the em dash.
The scanners and the run sit in the `prose/` folder beside this file.
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path


# A repository need not ignore `__pycache__`, so the run writes no bytecode beside the scanners.
sys.dont_write_bytecode = True
# `python -I` keeps this file's folder off `sys.path`; `run_path` puts the scanners' folder on it.
runpy.run_path(str(Path(__file__).resolve().parent / "prose"))
