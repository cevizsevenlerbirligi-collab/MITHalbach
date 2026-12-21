import sys
import unittest
from pathlib import Path

import mithalbach


class EnvironmentTests(unittest.TestCase):
    def test_mithalbach_import_is_pinned_to_target_worktree(self):
        root = Path(__file__).resolve().parents[1]
        imported = Path(mithalbach.__file__).resolve()
        self.assertTrue(imported.is_relative_to((root / "src").resolve()))
        self.assertIn(str((root / "src").resolve()), [str(Path(path).resolve()) for path in sys.path])
