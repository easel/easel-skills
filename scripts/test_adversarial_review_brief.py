#!/usr/bin/env python3
"""Hardening tests for adversarial-review adapter command examples.

Run with: python3 scripts/test_adversarial_review_brief.py
"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "skills" / "adversarial-review" / "references"
ADAPTERS = REFERENCES / "adapters.md"
PLAN_REVIEW = REFERENCES / "plan-review.md"
GUARD = "test -s review-target.md"


class AdversarialReviewBriefTests(unittest.TestCase):
    def read(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def test_adapters_guard_brief_and_pass_it_as_file_or_stdin(self):
        text = self.read(ADAPTERS)
        self.assertNotIn("$(cat", text)
        self.assertIn(GUARD, text)
        self.assertIn("grok --prompt-file review-target.md", text)
        self.assertIn("codex exec - < review-target.md", text)
        self.assertIn("claude -p < review-target.md", text)

    def test_plan_review_guard_brief_and_pass_it_as_file_or_stdin(self):
        text = self.read(PLAN_REVIEW)
        self.assertNotIn("$(cat", text)
        self.assertIn(GUARD, text)
        self.assertIn("grok --prompt-file review-target.md", text)
        self.assertIn("claude -p < review-target.md", text)


if __name__ == "__main__":
    unittest.main()
