#!/usr/bin/env python3
"""Regression tests for validate_expectations.py shape validation."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "data-quality" / "scripts" / "validate_expectations.py"
SPEC = importlib.util.spec_from_file_location("validate_expectations", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
validate_expectations = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_expectations)


def suite_with(expectation: dict) -> dict:
    return {
        "expectation_suite_name": "example_suite",
        "expectations": [expectation],
    }


class ValidateExpectationsTests(unittest.TestCase):
    def test_real_great_expectations_fields_are_accepted(self):
        suite = suite_with(
            {
                "id": "6f2d0b0a-3c5e-4f7a-9b1d-2b8d4e6f8a10",
                "expectation_type": "expect_column_values_to_not_be_null",
                "kwargs": {"column": "customer_id"},
                "meta": {"status": "required"},
                "comment": "customer_id is part of the record key",
                "description": "Reject null customer identifiers",
                "severity": "critical",
            }
        )
        self.assertEqual(validate_expectations.validate_document(suite), [])

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "suite.json"
            path.write_text(json.dumps(suite), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(path)],
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_column_expectation_rejects_empty_kwargs(self):
        suite = suite_with(
            {
                "expectation_type": "expect_column_values_to_not_be_null",
                "kwargs": {},
            }
        )
        errors = validate_expectations.validate_document(suite)
        self.assertTrue(
            any(
                "expectations[0].kwargs" in error and "must not be empty" in error
                for error in errors
            ),
            errors,
        )

    def test_column_expectation_rejects_kwargs_without_column(self):
        suite = suite_with(
            {
                "expectation_type": "expect_column_values_to_be_between",
                "kwargs": {"min_value": 1},
            }
        )
        errors = validate_expectations.validate_document(suite)
        self.assertTrue(
            any(
                "expectations[0].kwargs" in error and "'column'" in error
                for error in errors
            ),
            errors,
        )

    def test_column_expectation_via_type_alias_rejects_empty_kwargs(self):
        suite = suite_with(
            {
                "type": "expect_column_to_exist",
                "kwargs": {},
            }
        )
        errors = validate_expectations.validate_document(suite)
        self.assertTrue(
            any(
                "expectations[0].kwargs" in error and "must not be empty" in error
                for error in errors
            ),
            errors,
        )


if __name__ == "__main__":
    unittest.main()
