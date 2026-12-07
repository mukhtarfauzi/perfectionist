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
status: done
paths:
  - src/**
---
# Checkout

## 1. What it is
Lets a shopper pay for the cart.
## 2. What exists
Payment is retried a fixed number of times (`src/pay.py#RETRIES`).
## 3. What is missing
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A shopper can pay with a card.
EOF_C
mkdir -p docs/changes/add-wallets
cat > docs/changes/add-wallets/proposal.md <<'EOF_W'
---
change: add-wallets
status: approved
approved-by: Test in chat, 2026-12-07
features: [checkout]
---
# Wallet payments

## Why
Shoppers want to pay with a wallet as well as a card.
## Proposed changes
### checkout.md
- §2 ADDED: `pay(method)` accepts "card" or "wallet"; both are retried RETRIES times.
- §4 ADDED: `pay(method: str) -> int` raises ValueError for any other method.
- §8 ADDED: A shopper can pay with a wallet.
## Approach
Add a `method` parameter to `pay` in `src/pay.py`, defaulting to "card".
## Open questions
None.
## Out of scope
Refunds.
EOF_W
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
git switch -q -c add-wallets
