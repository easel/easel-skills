#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

base="${1:-${CHECK_COMMENTS_BASE:-origin/main}}"
uv run --script scripts/check-comments.py --base "$base"
