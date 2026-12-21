"""Pin test imports to this worktree instead of another installed copy."""
from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
SOURCE_TEXT = str(SOURCE)
if SOURCE_TEXT not in sys.path:
    sys.path.insert(0, SOURCE_TEXT)
