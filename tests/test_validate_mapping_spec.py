#!/usr/bin/env python3
"""Regression tests for validate_mapping_spec reference checks.

Run with: uv run --no-project python3 tests/test_validate_mapping_spec.py
"""
from __future__ import annotations

import copy
import importlib.util
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "data-mapping"
    / "scripts"
    / "validate_mapping_spec.py"
)
SPEC = importlib.util.spec_from_file_location("validate_mapping_spec", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def base_spec() -> dict:
    return {
        "version": "1",
        "sources": [{"name": "source_a", "kind": "table"}],
        "targets": [{"name": "target_entity", "grain": "one row per entity"}],
        "mappings": [
            {
                "id": "map_identifier",
                "target": "target_entity.identifier",
                "sources": ["source_a.entity_id"],
                "transform": "copy",
            }
        ],
    }


class ValidateMappingSpecTests(unittest.TestCase):
    def test_valid_spec_passes(self) -> None:
        self.assertEqual(validator.validate_spec(base_spec()), [])

    def test_undeclared_source_fails(self) -> None:
        spec = base_spec()
        spec["mappings"][0]["sources"] = ["missing.entity_id"]
        errors = validator.validate_spec(spec)
        self.assertTrue(
            any("missing" in error and "not declared" in error for error in errors),
            errors,
        )

    def test_undeclared_target_entity_fails(self) -> None:
        spec = base_spec()
        spec["mappings"][0]["target"] = "does_not_exist.identifier"
        errors = validator.validate_spec(spec)
        self.assertTrue(
            any("does_not_exist" in error and "not declared" in error for error in errors),
            errors,
        )

    def test_duplicate_mapping_id_fails(self) -> None:
        spec = base_spec()
        second = copy.deepcopy(spec["mappings"][0])
        second["target"] = "target_entity.other"
        spec["mappings"].append(second)
        errors = validator.validate_spec(spec)
        self.assertTrue(
            any("duplicate id 'map_identifier'" in error for error in errors),
            errors,
        )

    def test_empty_mappings_with_targets_fails(self) -> None:
        spec = base_spec()
        spec["mappings"] = []
        errors = validator.validate_spec(spec)
        self.assertTrue(any("mappings" in error and "empty" in error for error in errors), errors)

    def test_empty_mappings_without_targets_passes(self) -> None:
        spec = base_spec()
        spec["targets"] = []
        spec["mappings"] = []
        self.assertEqual(validator.validate_spec(spec), [])

    def test_unmapped_empty_sources_still_allowed_for_declared_target(self) -> None:
        spec = base_spec()
        spec["mappings"][0]["sources"] = []
        spec["mappings"][0]["transform"] = "unmapped"
        self.assertEqual(validator.validate_spec(spec), [])


if __name__ == "__main__":
    unittest.main()
