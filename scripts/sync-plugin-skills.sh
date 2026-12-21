#!/usr/bin/env bash
# Sync canonical skills/ into marketplace plugin wrappers.
#
# skills/ is the source of truth. Do not edit plugins/*/skills/ by hand.
# Optional --dest DIR redirects the written plugin tree (default: the repo
# root), letting callers stage prepared output without touching the worktree.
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
else
  DEST="$ROOT"
fi

skills=()
while IFS= read -r -d '' skill_dir; do
  skills+=("$(basename "$skill_dir")")
done < <(find skills -mindepth 1 -maxdepth 1 -type d -print0 | sort -z)

if [[ ${#skills[@]} -eq 0 ]]; then
  echo "FAIL: no skills found under skills/" >&2
  exit 1
fi

RSYNC_EXCLUDES=(
  --exclude '__pycache__/'
  --exclude '*.pyc'
  --exclude '.DS_Store'
)

for name in "${skills[@]}"; do
  if [[ -d "$DEST/plugins/$name" ]]; then
    mkdir -p "$DEST/plugins/$name/skills"
    rsync -a --delete "${RSYNC_EXCLUDES[@]}" "skills/$name/" "$DEST/plugins/$name/skills/$name/"
  fi
  if [[ -d "$DEST/plugins/all" ]]; then
    mkdir -p "$DEST/plugins/all/skills"
    rsync -a --delete "${RSYNC_EXCLUDES[@]}" "skills/$name/" "$DEST/plugins/all/skills/$name/"
  fi
done

if [[ -d "$DEST/plugins/all/skills" ]]; then
  while IFS= read -r -d '' wrapper_skill; do
    name="$(basename "$wrapper_skill")"
    if [[ ! -d "skills/$name" ]]; then
      rm -rf "$wrapper_skill"
      echo "removed stale ${wrapper_skill#"$DEST"/}"
    fi
  done < <(find "$DEST/plugins/all/skills" -mindepth 1 -maxdepth 1 -type d -print0 2>/dev/null || true)
fi

echo "OK: synced ${#skills[@]} skills into plugin wrappers"
