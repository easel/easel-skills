#!/usr/bin/env python3
"""Regression tests for validate_expectations column kwargs handling.

Run with: uv run --no-project python3 skills/data-quality/tests/test_validate_expectations.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_expectations.py"


class ValidateExpectationsTests(unittest.TestCase):
    def run_script(self, document: object) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "suite.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), str(path)],
                check=False,
                text=True,
                capture_output=True,
            )

    def test_table_columns_ordered_list_passes(self):
        result = self.run_script(
            [
                {
                    "expectation_type": "expect_table_columns_to_match_ordered_list",
                    "kwargs": {"column_list": ["a", "b"]},
                }
            ]
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_table_column_count_passes(self):
        result = self.run_script(
            [
                {
                    "expectation_type": "expect_table_column_count_to_equal",
                    "kwargs": {"value": 2},
                }
            ]
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_column_expectation_requires_column_kwarg(self):
        result = self.run_script(
            [{"expectation_type": "expect_column_values_to_not_be_null", "kwargs": {"mostly": 1}}]
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("must contain 'column'", result.stderr)

    def test_column_expectation_with_column_passes(self):
        result = self.run_script(
            [
                {
                    "expectation_type": "expect_column_values_to_not_be_null",
                    "kwargs": {"column": "a"},
                    "id": "x",
                    "comment": "c",
                    "description": "d",
                    "severity": "warn",
                }
            ]
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
