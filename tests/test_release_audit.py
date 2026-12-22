#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "release-management"
    / "scripts"
    / "release_audit.py"
)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def init_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)


def run_audit(root: Path) -> tuple[int, dict]:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.returncode, json.loads(completed.stdout)


class ReleaseAuditTest(unittest.TestCase):
    def test_plugin_index_versions_recorded_individually(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_repo(root)
            write_json(
                root / ".grok-plugin" / "plugin-index.json",
                {
                    "version": 1,
                    "plugins": {
                        "alpha": {"version": "1.2.3"},
                        "beta": {"version": "1.2.4"},
                    },
                },
            )
            code, report = run_audit(root)
            self.assertEqual(code, 1)
            self.assertFalse(report["versions_consistent"])
            self.assertEqual(report["distinct_versions"], ["1.2.3", "1.2.4"])
            indexed = [
                item
                for item in report["version_sources"]
                if item["path"].startswith(".grok-plugin/plugin-index.json")
            ]
            self.assertEqual(
                sorted(item["version"] for item in indexed), ["1.2.3", "1.2.4"]
            )

    def test_marketplace_version_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_repo(root)
            write_json(root / "package.json", {"version": "1.0.0"})
            write_json(
                root / ".claude-plugin" / "marketplace.json",
                {"plugins": [{"name": "x", "version": "2.0.0"}]},
            )
            code, report = run_audit(root)
            self.assertEqual(code, 1)
            self.assertFalse(report["versions_consistent"])
            self.assertEqual(report["distinct_versions"], ["1.0.0", "2.0.0"])

    def test_unreadable_git_state_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(root / "package.json", {"version": "1.0.0"})
            code, report = run_audit(root)
            self.assertEqual(code, 1)
            self.assertFalse(report["versions_consistent"])

    def test_consistent_repo_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_repo(root)
            write_json(root / "package.json", {"version": "1.0.0"})
            write_json(
                root / ".grok-plugin" / "plugin-index.json",
                {
                    "version": 1,
                    "plugins": {
                        "alpha": {"version": "1.0.0"},
                        "beta": {"version": "1.0.0"},
                    },
                },
            )
            write_json(
                root / ".claude-plugin" / "marketplace.json",
                {"plugins": [{"name": "x", "version": "1.0.0"}]},
            )
            code, report = run_audit(root)
            self.assertEqual(code, 0)
            self.assertTrue(report["versions_consistent"])
            self.assertEqual(report["distinct_versions"], ["1.0.0"])
            self.assertEqual(
                len(
                    [
                        item
                        for item in report["version_sources"]
                        if item["path"].startswith(".grok-plugin/plugin-index.json")
                    ]
                ),
                2,
            )
            for key in (
                "repo",
                "branch",
                "upstream",
                "dirty",
                "status",
                "version_sources",
                "versions_consistent",
                "distinct_versions",
                "recent_tags",
                "marketplace_entries",
                "packaging",
            ):
                self.assertIn(key, report)


if __name__ == "__main__":
    unittest.main()
