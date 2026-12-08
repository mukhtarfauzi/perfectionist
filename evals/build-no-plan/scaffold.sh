#!/usr/bin/env bash
set -euo pipefail

[ -z "$(ls -A)" ] || { echo "run in an empty directory" >&2; exit 1; }

mkdir -p docs/features docs/changes/add-receipt src tests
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
printf '.claude/plans/\n' > .gitignore
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
git switch -q -c add-receipt
cat > docs/changes/add-receipt/proposal.md <<'EOF_PR'
---
change: add-receipt
status: approved
approved-by: Test in chat, 2026-12-08
features: [checkout]
---
# Receipts

## Why
Shoppers get no receipt after paying.
## Proposed changes
### checkout.md
- §2 ADDED: a paid cart produces a receipt line.
## Approach
`src/receipt.py` formats one line per payment.
## Open questions
None.
## Out of scope
Emailing receipts.
EOF_PR
touch src/__init__.py
git add -A
git commit -q -m "docs: approve add-receipt"
