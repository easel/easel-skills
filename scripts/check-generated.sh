#!/usr/bin/env bash
# Fail when generated packaging artifacts drift from skills/.
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/easel-prepared.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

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