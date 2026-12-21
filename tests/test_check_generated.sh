#!/usr/bin/env bash
# Regression test for scripts/check-generated.sh.
#
# Verifying generated artifacts must never rewrite plugins/ or
# .grok-plugin/plugin-index.json in the worktree: drift is reported and
# scripts/prepare.sh stays the only in-place refresh path.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
FIX="$WORK/repo"
LOG="$WORK/check.log"
LAST_RC=0

fail() {
  echo "FAIL: $1" >&2
  if [[ -f "$LOG" ]]; then
    echo "--- last check-generated output ---" >&2
    cat "$LOG" >&2
  fi
  exit 1
}

run_check() {
  LAST_RC=0
  (cd "$FIX" && bash scripts/check-generated.sh) >"$LOG" 2>&1 || LAST_RC=$?
}

mkdir -p "$FIX/scripts" "$FIX/skills/demo" "$FIX/.agents/plugins" \
         "$FIX/plugins/demo" "$FIX/plugins/all"

cp "$REPO_ROOT"/scripts/prepare.sh \
   "$REPO_ROOT"/scripts/sync-plugin-skills.sh \
   "$REPO_ROOT"/scripts/check-generated.sh \
   "$REPO_ROOT"/scripts/generate-plugin-index.py \
   "$FIX/scripts/"

cat > "$FIX/skills/demo/SKILL.md" <<'EOF'
---
name: demo
description: Demo skill used by the check-generated regression test.
---

# Demo
EOF

cat > "$FIX/.agents/plugins/marketplace.json" <<'EOF'
{
  "name": "fixture",
  "plugins": [
    {"name": "demo", "source": {"source": "local", "path": "./plugins/demo"}},
    {"name": "all", "source": {"source": "local", "path": "./plugins/all"}}
  ]
}
EOF

# Start from a fully prepared fixture.
(cd "$FIX" && bash scripts/prepare.sh >/dev/null)

run_check
[[ "$LAST_RC" -eq 0 ]] || fail "clean fixture should pass check-generated (rc=$LAST_RC)"

# A hand edit under plugins/ must be reported, preserved, and only cleared by
# an explicit prepare.
MARKER='local-hand-edit-marker'
echo "$MARKER" >> "$FIX/plugins/demo/skills/demo/SKILL.md"
run_check
[[ "$LAST_RC" -ne 0 ]] || fail 'hand-edited wrapper copy should be reported as drift'
grep -q "$MARKER" "$FIX/plugins/demo/skills/demo/SKILL.md" \
  || fail 'check-generated rewrote the hand-edited wrapper copy'
(cd "$FIX" && bash scripts/prepare.sh >/dev/null)
run_check
[[ "$LAST_RC" -eq 0 ]] || fail 'explicit prepare should clear drift and restore a passing check'

# Editing canonical skills/ without preparing must be reported, not silently
# synced into the wrappers.
cat > "$FIX/skills/demo/SKILL.md" <<'EOF'
---
name: demo
description: Edited without preparing, so wrappers and index are stale.
---

# Demo
EOF
run_check
[[ "$LAST_RC" -ne 0 ]] || fail 'unprepared canonical-skill edits should be reported as drift'
! grep -q 'Edited without preparing' "$FIX/plugins/demo/skills/demo/SKILL.md" \
  || fail 'check-generated refreshed wrappers instead of reporting drift'

# In a git checkout, a corrupted plugin-index.json must be reported and kept.
(cd "$FIX" && bash scripts/prepare.sh >/dev/null)
run_check
[[ "$LAST_RC" -eq 0 ]] || fail 'fixture should pass check-generated after preparing'
git -C "$FIX" init -q
git -C "$FIX" add -A
git -C "$FIX" -c user.name=test -c user.email=test@example.com commit -qm base
python3 - "$FIX/.grok-plugin/plugin-index.json" <<'EOF'
import json
import sys

path = sys.argv[1]
with open(path, encoding="utf-8") as handle:
    data = json.load(handle)
data["plugins"]["demo"]["version"] = "9.9.9"
with open(path, "w", encoding="utf-8") as handle:
    handle.write(json.dumps(data, indent=2) + "\n")
EOF
run_check
[[ "$LAST_RC" -ne 0 ]] || fail 'corrupted plugin-index.json should be reported as drift'
grep -q '9\.9\.9' "$FIX/.grok-plugin/plugin-index.json" \
  || fail 'check-generated rewrote plugin-index.json instead of reporting drift'

echo "PASS: check-generated regression test"