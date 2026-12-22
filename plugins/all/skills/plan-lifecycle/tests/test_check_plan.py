#!/usr/bin/env python3
"""Regression tests for check_plan.py input handling."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_plan.py"


class CheckPlanTests(unittest.TestCase):
    def run_script(self, path: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(path)],
            check=False,
            text=True,
            capture_output=True,
        )

    def test_missing_file_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing-plan.md"
            result = self.run_script(path)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(f"{path}: cannot read file:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_directory_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            result = self.run_script(path)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(f"{path}: cannot read file:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_non_utf8_file_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.md"
            path.write_bytes(b"# Goal\n\xff\xfe\x80\n")
            result = self.run_script(path)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(f"{path}: cannot read file:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_valid_plan_still_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.md"
            path.write_text(
                "# Goal\n# Scope\n# Tasks\n# Validation\n# Risks\n# Open Questions\n",
                encoding="utf-8",
            )
            result = self.run_script(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
