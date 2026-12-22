#!/usr/bin/env python3
"""Regression tests for release version consistency in validate.py.

Run with: uv run --no-project python3 scripts/tests/test_validate.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATE = Path("scripts") / "validate.py"
VALIDATE_SOURCE = (REPO_ROOT / VALIDATE).read_text(encoding="utf-8")
PLUGIN_VERSION = re.search(
    r'^PLUGIN_VERSION = "([^"]+)"', VALIDATE_SOURCE, re.MULTILINE
).group(1)
MISMATCH_VERSION = "999.999.999"


class VersionConsistencyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / "repo"
        shutil.copytree(
            REPO_ROOT,
            self.repo,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
        )

    def run_validate(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.repo / VALIDATE)],
            text=True,
            capture_output=True,
            check=False,
        )

    def assert_validate_fails_with(self, expected: str) -> None:
        result = self.run_validate()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(expected, result.stderr)

    def set_json_version(self, relative_path: str, version: str) -> None:
        path = self.repo / relative_path
        data = json.loads(path.read_text(encoding="utf-8"))
        data["version"] = version
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def test_baseline_passes(self):
        result = self.run_validate()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_package_yaml_version_mismatch_fails(self):
        path = self.repo / "package.yaml"
        text = path.read_text(encoding="utf-8")
        updated = re.sub(
            r"(?m)^version:\s*\S+\s*$",
            f"version: {MISMATCH_VERSION}",
            text,
            count=1,
        )
        path.write_text(updated, encoding="utf-8")
        self.assert_validate_fails_with(f"package.yaml version must be {PLUGIN_VERSION}")

    def test_codex_root_manifest_version_mismatch_fails(self):
        self.set_json_version(".codex-plugin/plugin.json", MISMATCH_VERSION)
        self.assert_validate_fails_with(f"plugin.version must be {PLUGIN_VERSION}")

    def test_claude_root_manifest_version_mismatch_fails(self):
        self.set_json_version(".claude-plugin/plugin.json", MISMATCH_VERSION)
        self.assert_validate_fails_with(f"claude-plugin.version must be {PLUGIN_VERSION}")

    def test_wrapper_manifest_version_mismatch_fails(self):
        for manifest_path in (
            "plugins/all/.codex-plugin/plugin.json",
            "plugins/all/.claude-plugin/plugin.json",
            "plugins/sloptimizer/.codex-plugin/plugin.json",
            "plugins/sloptimizer/.claude-plugin/plugin.json",
        ):
            with self.subTest(manifest=manifest_path):
                self.set_json_version(manifest_path, MISMATCH_VERSION)
                try:
                    self.assert_validate_fails_with(
                        f"{manifest_path} version must be {PLUGIN_VERSION}"
                    )
                finally:
                    original = REPO_ROOT / manifest_path
                    shutil.copyfile(original, self.repo / manifest_path)


if __name__ == "__main__":
    unittest.main()
