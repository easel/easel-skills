#!/usr/bin/env python3
"""Tests for the repo-triage snapshot script."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "repo-triage" / "scripts" / "repo_snapshot.py"


def run_git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return proc.stdout.strip()


class RepoSnapshotChangedFilesTest(unittest.TestCase):
    def test_name_status_records_become_objects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run_git(repo, "init", "-q")
            run_git(repo, "config", "user.email", "test@example.com")
            run_git(repo, "config", "user.name", "Test User")

            (repo / "keep.txt").write_text("one\n", encoding="utf-8")
            (repo / "old.txt").write_text("rename me\n", encoding="utf-8")
            (repo / "gone.txt").write_text("delete me\n", encoding="utf-8")
            run_git(repo, "add", ".")
            run_git(repo, "commit", "-qm", "base")
            base = run_git(repo, "rev-parse", "HEAD")

            (repo / "keep.txt").write_text("two\n", encoding="utf-8")
            run_git(repo, "mv", "old.txt", "new.txt")
            (repo / "gone.txt").unlink()
            (repo / "sp ace.txt").write_text("added\n", encoding="utf-8")
            (repo / "line\nbreak.txt").write_text("added too\n", encoding="utf-8")
            run_git(repo, "add", "-A")
            run_git(repo, "commit", "-qm", "change")

            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--cwd", str(repo), "--base", base],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
            snapshot = json.loads(proc.stdout)

        changed = snapshot["branch_compare"]["files_changed_vs_base"]
        by_path = {entry["path"]: entry for entry in changed}
        self.assertEqual(
            by_path,
            {
                "keep.txt": {"status": "M", "path": "keep.txt"},
                "new.txt": {"status": "R100", "path": "new.txt", "old_path": "old.txt"},
                "gone.txt": {"status": "D", "path": "gone.txt"},
                "sp ace.txt": {"status": "A", "path": "sp ace.txt"},
                "line\nbreak.txt": {"status": "A", "path": "line\nbreak.txt"},
            },
        )


if __name__ == "__main__":
    unittest.main()
