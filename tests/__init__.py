"""Test-package bootstrap that pins imports to this repository source tree."""
from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
SOURCE_TEXT = str(SOURCE)
if SOURCE_TEXT not in sys.path:
    sys.path.insert(0, SOURCE_TEXT)
