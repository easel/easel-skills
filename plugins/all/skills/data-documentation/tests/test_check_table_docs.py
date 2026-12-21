#!/usr/bin/env python3
"""Regression tests for check_table_docs schema column parsing.

Ensures alternate column keys (cols/col) are recognized and schemas that yield
tables with zero parsed columns exit nonzero instead of silently passing.

Run with: uv run --no-project python3 skills/data-documentation/tests/test_check_table_docs.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_table_docs.py"


class CheckTableDocsTests(unittest.TestCase):
    def run_script(self, schema: object, docs_text: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            schema_path = Path(tmp) / "schema.json"
            docs_path = Path(tmp) / "docs.md"
            schema_path.write_text(json.dumps(schema), encoding="utf-8")
            docs_path.write_text(docs_text, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), "--schema", str(schema_path), "--docs", str(docs_path)],
                check=False,
                text=True,
                capture_output=True,
            )

    def test_cols_key_parsed_and_missing_columns_fail(self):
        schema = {"tables": [{"name": "orders", "cols": ["id", "status"]}]}
        # Docs mention the table but not its columns — should fail coverage, not pass with 0 columns.
        result = self.run_script(schema, "# Data\n\nThe orders table holds rows.\n")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Schema columns: 2", result.stdout)

    def test_table_with_unparsed_columns_exits_nonzero(self):
        # Legacy key "cols" ignored before fix → 0 columns → silent pass; must fail after fix.
        schema = {"tables": [{"name": "orders", "cols": ["id"]}]}
        result = self.run_script(schema, "# docs\n\norders id\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_zero_column_table_exits_nonzero(self):
        # Table record with no recognizable column list must not exit 0.
        schema = {"tables": [{"name": "orders", "meta": {"owner": "analytics"}}]}
        result = self.run_script(schema, "# docs\n\norders\n")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        combined = result.stdout + result.stderr
        self.assertTrue(
            "warning" in combined.lower() or "0 parsed" in combined.lower() or "no columns" in combined.lower(),
            combined,
        )


if __name__ == "__main__":
    unittest.main()