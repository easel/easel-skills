#!/usr/bin/env bash
# Fail when generated packaging artifacts drift from skills/.
#
# Materializes prepared output into a throwaway directory (via prepare.sh
# --dest) and compares it against the worktree copies under plugins/ and
# .grok-plugin/plugin-index.json. Nothing in the repository is rewritten here;
# run scripts/prepare.sh explicitly to refresh generated artifacts in place.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/easel-prepared.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

# Seed the staging tree with the current wrapper copies so the prepared
# result can be compared file-for-file against the worktree.
if [[ -d plugins ]]; then
  cp -R plugins "$TMP/"
fi

bash scripts/prepare.sh --dest "$TMP"

drift_lines=()

if [[ -d "$TMP/plugins" || -d "$ROOT/plugins" ]] \
  && ! plugin_diff="$(diff -rq "$TMP/plugins" "$ROOT/plugins" 2>&1)"; then
  drift_lines+=("plugins/ differs from freshly prepared output:")
  drift_lines+=("$plugin_diff")
fi

# Plugin shas in the index require git; outside a checkout the comparison
# would produce false positives, so only the wrapper trees are checked.
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if ! cmp -s "$TMP/.grok-plugin/plugin-index.json" "$ROOT/.grok-plugin/plugin-index.json"; then
    drift_lines+=(".grok-plugin/plugin-index.json differs from freshly prepared output")
  fi
else
  echo "note: skipping plugin-index.json comparison (not a git checkout)"
fi

if [[ ${#drift_lines[@]} -gt 0 ]]; then
  echo "FAIL: generated packaging artifacts have drifted from skills/." >&2
  echo "Run: bash scripts/prepare.sh && git add plugins .grok-plugin" >&2
  echo >&2
  printf '%s\n' "${drift_lines[@]}" >&2
  exit 1
fi

echo "OK: generated packaging artifacts match skills/"