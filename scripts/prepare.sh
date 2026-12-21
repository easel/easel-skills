#!/usr/bin/env bash
# Regenerate derived packaging artifacts from canonical skills/.
#
# Refreshes:
#   - plugins/*/skills/** marketplace skill copies
#   - .grok-plugin/plugin-index.json marketplace catalog
#
# Optional --dest DIR materializes the refreshed artifacts under DIR instead
# of the repository tree, so validation can inspect prepared output without
# rewriting the worktree. The default destination is the repository itself.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DEST=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dest)
      [[ $# -ge 2 ]] || { echo "FAIL: --dest requires a directory" >&2; exit 2; }
      DEST="$2"
      shift 2
      ;;
    *)
      echo "FAIL: unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -n "$DEST" ]]; then
  mkdir -p "$DEST"
  DEST="$(cd "$DEST" && pwd)"
  bash scripts/sync-plugin-skills.sh --dest "$DEST"
  python3 scripts/generate-plugin-index.py --dest "$DEST"
else
  bash scripts/sync-plugin-skills.sh
  python3 scripts/generate-plugin-index.py
fi

echo "OK: prepared generated packaging artifacts"
