#!/usr/bin/env python3
"""Regression tests for --changed prose discovery in a git work tree.

Audit finding 4 (docs/audit-triage.md): `--changed` listed only unstaged
tracked changes, so staged and untracked prose passed unchecked —
slop-audit.sh printed "no changed prose files" and exited 0, and
redundancy-audit.py fell through to a misleading usage error. These tests
pin the fixed contract: the changed set is the union of unstaged tracked,
staged, and untracked prose files, for both entry points.

Run with: uv run --no-project python3 skills/sloptimizer/tests/test_changed_prose.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SLOP_AUDIT = SCRIPTS / "slop-audit.sh"
REDUNDANCY_AUDIT = SCRIPTS / "redundancy-audit.py"

LONG_HEADLINE = (
    "the quarterly review committee approved every proposed migration step "
    "after checking the rollout timeline against the delivery calendar")
# A paragraph above MIN_WORDS, written identically into two changed files so
# redundancy-audit.py must compare across the staged/untracked boundary.
PARAGRAPH = (
    "the platform team documented the deployment procedure so that every "
    "service owner can reproduce the release checklist without asking the "
    "on-call engineer for help during an incident review")


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True,
                   capture_output=True, text=True)


class ChangedProseTests(unittest.TestCase):
    def test_changed_union_covers_staged_and_untracked_prose(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.email", "test@example.com")
            git(repo, "config", "user.name", "Test")
            (repo / "base.md").write_text("# Base\n\nan initial committed note\n", encoding="utf-8")
            git(repo, "add", "base.md")
            git(repo, "commit", "-qm", "base")

            # Staged but never committed.
            (repo / "staged.md").write_text(f"{LONG_HEADLINE}\n\n{PARAGRAPH}\n", encoding="utf-8")
            git(repo, "add", "staged.md")
            # Untracked.
            (repo / "untracked.md").write_text(f"{PARAGRAPH}\n", encoding="utf-8")
            # Modified in the work tree, left unstaged.
            (repo / "base.md").write_text(
                "# Base\n\nan initial committed note\n\n## Update\n\n"
                f"{LONG_HEADLINE}\n", encoding="utf-8")

            audit = subprocess.run(["bash", str(SLOP_AUDIT), "--changed", "--target", "headline"],
                                   cwd=repo, check=False, text=True, capture_output=True)
            self.assertEqual(audit.returncode, 1,
                             f"slop-audit --changed: {audit.stdout}\n{audit.stderr}")
            for name in ("base.md", "staged.md", "untracked.md"):
                self.assertIn(name, audit.stdout,
                              f"slop-audit --changed missed {name}:\n{audit.stdout}")

            redundancy = subprocess.run([sys.executable, str(REDUNDANCY_AUDIT), "--changed"],
                                        cwd=repo, check=False, text=True, capture_output=True)
            # Both changed files carry the same paragraph, so the union must
            # reach the comparison instead of exiting 2 with a usage error.
            self.assertNotEqual(redundancy.returncode, 2,
                                f"redundancy-audit --changed: {redundancy.stderr}")
            combined = redundancy.stdout + redundancy.stderr
            self.assertIn("staged.md", combined)
            self.assertIn("untracked.md", combined)


if __name__ == "__main__":
    unittest.main()