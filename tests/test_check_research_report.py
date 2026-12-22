#!/usr/bin/env python3
"""Regression tests for the research report structure check."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "research-review"
    / "scripts"
    / "check_research_report.py"
)


class CheckResearchReportTests(unittest.TestCase):
    def run_check(self, body: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), str(report)],
                check=False,
                text=True,
                capture_output=True,
            )

    def test_slash_words_alone_do_not_count_as_citations(self):
        result = self.run_check(
            "# Question\n\nWhich transport?\n\n"
            "# Findings\n\nUse TCP/IP and/or UDP.\n\n"
            "# Recommendation\n\nKeep it simple.\n\nAs of 2026.\n"
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("expected at least two source links", result.stderr)

    def test_markdown_links_urls_and_local_paths_count_as_citations(self):
        result = self.run_check(
            "# Question\n\nWhich transport?\n\n"
            "# Findings\n\nSee [docs](https://example.com/a-b) and "
            "https://example.org/spec.\n\n"
            "# Recommendation\n\nFollow `skills/research-review/SKILL.md`, "
            "./notes.md, and ../README.md.\n\nAs of 2026.\n"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("research report structure looks usable", result.stdout)


if __name__ == "__main__":
    unittest.main()
