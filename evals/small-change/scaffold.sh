#!/usr/bin/env bash
set -euo pipefail

mkdir -p docs/features
cat > docs/features/README.md <<'EOF_0'
---
perfectionist: standard
language: en
---
# Features
EOF_0
mkdir -p docs/features
cat > docs/features/checkout.md <<'EOF_1'
---
feature: Checkout
status: done
paths:
  - src/**
---
# Checkout

## 1. What it is
Lets a shopper pay for the cart.
## 2. What exists
A failed payment is retried 3 times (`src/pay.py:1`).
## 3. What is missing
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A shopper can pay with a card.
EOF_1
mkdir -p src
cat > src/pay.py <<'EOF_2'
RETRIES = 3


def pay():
    return RETRIES
EOF_2
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
