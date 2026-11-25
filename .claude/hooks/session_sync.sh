#!/bin/sh
# SessionStart hook: sync with origin and identify the person (AGENTS.md section 1).
# Stdout is added to the agent's context. Always exits 0.

root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "session_sync: not a git repository"; exit 0; }
cd "$root" || exit 0

echo "== Session sync (AGENTS.md section 1) =="

# Commit hook path.
hp=$(git config core.hooksPath 2>/dev/null)
if [ "$hp" != ".githooks" ]; then
  git config core.hooksPath .githooks && echo "NOTE: core.hooksPath was '${hp:-unset}', set it to .githooks."
fi

# Fetch with a 20 s limit.
if perl -e 'alarm 20; exec @ARGV' git fetch origin >/dev/null 2>&1; then
  branch=$(git branch --show-current)
  dirty=$(git status --porcelain)
  if [ "$branch" = "main" ]; then
    if [ -n "$dirty" ]; then
      echo "WARNING: working tree has uncommitted changes; NOT pulling. Tell your person before syncing."
    elif git pull --rebase origin main >/dev/null 2>&1; then
      echo "On main: pulled with rebase, up to date with origin/main."
    else
      echo "WARNING: 'git pull --rebase origin main' failed (conflict?). Stop and tell your person."
    fi
  else
    behind=$(git rev-list --count HEAD..origin/main 2>/dev/null || echo "?")
    echo "On branch '$branch': $behind commit(s) behind origin/main."
    if [ "$behind" != "0" ]; then
      echo "ACTION: run 'git rebase origin/main' (or 'git merge origin/main' if the branch is pushed and shared)."
    fi
    [ -n "$dirty" ] && echo "WARNING: working tree has uncommitted changes."
  fi
else
  echo "WARNING: 'git fetch origin' failed or timed out (20 s); sync manually."
fi

# Identity.
email=$(git config user.email)
person=$(awk -F'|' -v e="$email" '
  function trim(s) { gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
  /^\|/ { p = trim($2); m = trim($4)
    if (m ~ /^\(pending/) next
    if (m == e && p != "Person") { print p; exit } }' AGENTS.md 2>/dev/null)
if [ -n "$person" ]; then
  echo "Identity: $email -> $person. Work only for $person."
else
  echo "WARNING: git user.email '${email:-unset}' is not in the identity table in AGENTS.md. Ask the person and stop."
fi
exit 0
