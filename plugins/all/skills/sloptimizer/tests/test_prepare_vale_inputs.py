#!/usr/bin/env python3
"""Regression tests for prepare-vale-inputs.py output-root handling.

Audit finding 1 (docs/audit-triage.md): the script recursively deleted an
existing output_root before validating inputs, so direct invocation with a
non-temporary root destroyed data even on a usage error. These tests pin the
fixed contract: a pre-existing non-empty output root exits 2 and stays
byte-identical, and a missing input path never touches the root either.

Run with: uv run --no-project python3 skills/sloptimizer/tests/test_prepare_vale_inputs.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare-vale-inputs.py"


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class PrepareValeInputsTests(unittest.TestCase):
    def run_script(self, output_root: Path, *paths: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(output_root), *(str(p) for p in paths)],
            check=False, text=True, capture_output=True,
        )

    def test_existing_nonempty_root_exits_2_and_stays_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "inputs"
            (root / "sub").mkdir(parents=True)
            (root / "keep.txt").write_text("keep me\n", encoding="utf-8")
            (root / "sub" / "deep.txt").write_bytes(b"\x00\x01binary")
            note = Path(tmp) / "notes.md"
            note.write_text("---\ntitle: x\n---\n\n# Title\n", encoding="utf-8")
            before = snapshot(root)

            # Valid inputs against a populated root: refuse, do not delete.
            result = self.run_script(root, note)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(snapshot(root), before)

            # A typo'd input must also exit 2 without touching the root,
            # i.e. validation happens before any filesystem mutation.
            result = self.run_script(root, Path(tmp) / "typo.md")
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("no such file", result.stderr)
            self.assertEqual(snapshot(root), before)

            # Sanity: a fresh root still works end to end.
            fresh = Path(tmp) / "fresh"
            result = self.run_script(fresh, note)
            self.assertEqual(result.returncode, 0, result.stderr)
            prepared = Path(result.stdout.strip())
            self.assertTrue(prepared.is_file())
            self.assertFalse(prepared.read_text(encoding="utf-8").startswith("---\n"))


if __name__ == "__main__":
    unittest.main()