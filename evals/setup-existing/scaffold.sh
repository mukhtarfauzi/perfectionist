#!/usr/bin/env bash
set -euo pipefail

mkdir -p docs/features
cat > docs/features/login.md <<'EOF_0'
# Login

Users sign in with email.
EOF_0
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
