"""Run repository tests with this worktree's src directory pinned first."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
sys.path.insert(0, str(SOURCE))

for name in list(sys.modules):
    if name == "mithalbach" or name.startswith("mithalbach."):
        del sys.modules[name]

import mithalbach

print(f"Python executable: {sys.executable}")
print(f"Python source: {mithalbach.__file__}")
if not Path(mithalbach.__file__).resolve().is_relative_to(SOURCE.resolve()):
    raise SystemExit("Target worktree imports are not pinned")

suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
result = unittest.TextTestRunner(verbosity=1).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
