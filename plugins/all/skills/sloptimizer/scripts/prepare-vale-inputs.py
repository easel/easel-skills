#!/usr/bin/env python3
"""Prepare temporary Vale inputs while preserving line numbers."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


MARKDOWN_SUFFIXES = {".md", ".mdx"}


def blank_frontmatter(text: str) -> str:
    if not text.startswith("---\n"):
        return text
    lines = text.splitlines(keepends=True)
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            frontmatter = lines[: index + 1]
            rest = lines[index + 1 :]
            blanked = ["\n" if line.endswith("\n") else "" for line in frontmatter]
            return "".join(blanked + rest)
    return text


def prepare_path(path: Path, output_root: Path, index: int) -> Path:
    if not path.is_file() or path.suffix.lower() not in MARKDOWN_SUFFIXES:
        return path
    text = path.read_text(encoding="utf-8")
    prepared = blank_frontmatter(text)
    if prepared == text:
        return path
    target_dir = output_root / str(index)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / path.name
    target.write_text(prepared, encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_root")
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()

    output_root = Path(args.output_root)

    # Validate every input before touching the filesystem: a destructive step
    # ahead of validation would destroy data even on a plain usage error.
    missing = [raw for raw in args.paths if not Path(raw).is_file()]
    if missing:
        # Passing a missing path through leaves Vale reading stdin and
        # reporting a clean file, so a typo would look like a passing audit.
        for raw in missing:
            print(f"prepare-vale-inputs: no such file: {raw}", file=sys.stderr)
        return 2

    if output_root.exists():
        if not output_root.is_dir():
            print(f"prepare-vale-inputs: output root is not a directory: {output_root}", file=sys.stderr)
            return 2
        if any(output_root.iterdir()):
            # Never delete a pre-existing non-empty tree; pick a fresh root
            # (or clear it yourself) instead.
            print(
                f"prepare-vale-inputs: refusing to reuse non-empty output root: {output_root}",
                file=sys.stderr,
            )
            return 2
    output_root.mkdir(parents=True, exist_ok=True)

    for index, raw_path in enumerate(args.paths):
        print(prepare_path(Path(raw_path), output_root, index))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
