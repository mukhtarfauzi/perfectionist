#!/usr/bin/env bash
set -euo pipefail

[ -z "$(ls -A)" ] || { echo "run in an empty directory" >&2; exit 1; }

mkdir -p docs/features src
cat > docs/features/README.md <<'EOF_R'
---
perfectionist: standard
language: en
---
# Features
EOF_R
cat > src/pay.py <<'EOF_P'
RETRIES = 3


def pay():
    return RETRIES
EOF_P
cat > docs/features/checkout.md <<'EOF_C'
---
feature: Checkout
status: in-progress
paths:
  - src/**
---
# Checkout

## 1. What it is
Lets a shopper pay for the cart.
## 2. What exists
Payment is retried a fixed number of times (`src/pay.py#RETRIES`).
## 3. What is missing
- [ ] The retry count comes from the `PAY_RETRIES` environment variable, default 3.
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A shopper can pay with a card.
EOF_C
printf '.claude/plans/\n' > .gitignore
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
