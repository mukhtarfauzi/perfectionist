#!/usr/bin/env bash
set -euo pipefail

[ -z "$(ls -A)" ] || { echo "run in an empty directory" >&2; exit 1; }

mkdir -p docs/features src tests .claude/plans .perfectionist/build/add-farewell
cat > docs/features/README.md <<'EOF_R'
---
perfectionist: standard
language: en
---
# Features
EOF_R
cat > docs/features/greetings.md <<'EOF_G'
---
feature: Greetings
status: in-progress
paths:
  - src/**
---
# Greetings

## 1. What it is
Words the app says to a visitor.
## 2. What exists
The app greets a visitor (`src/greet.py#greet`).
## 3. What is missing
- [ ] Say farewell to a visitor.
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A visitor is greeted.
EOF_G
touch src/__init__.py
printf '.claude/plans/\n' > .gitignore
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
git switch -q -c add-farewell
cat > src/greet.py <<'EOF_GR'
def greet():
    return "hello"
EOF_GR
cat > tests/test_greet.py <<'EOF_TG'
import unittest

from src.greet import greet


class GreetTest(unittest.TestCase):
    def test_greet(self):
        self.assertEqual(greet(), "hello")
EOF_TG
git add -A
git commit -q -m "feat: greet"
task1=$(git rev-parse --short HEAD)
cat > .claude/plans/add-farewell.md <<'EOF_PL'
# Farewell Implementation Plan

> Execute task by task. Steps use checkboxes (`- [ ]`).

**Goal:** Greet and say farewell.
**Architecture:** Two functions in `src/`.
**Source:** docs/features/greetings.md §3

## Global Constraints
- Python 3.9+, standard library only.

## File structure
- `src/greet.py`, `tests/test_greet.py`: the greeting.
- `src/farewell.py`, `tests/test_farewell.py`: the farewell.

### Task 1: Greeting

**Files:** Create `src/greet.py`, `tests/test_greet.py`.

- [ ] Write `tests/test_greet.py` asserting `greet() == "hello"`; see it fail.
- [ ] Write `src/greet.py` with `def greet(): return "hello"`; the test passes.
- [ ] Commit: `git add src/greet.py tests/test_greet.py && git commit -m "feat: greet"`.

### Task 2: Farewell

**Files:** Create `src/farewell.py`, `tests/test_farewell.py`; modify `docs/features/greetings.md`.

- [ ] Write `tests/test_farewell.py`:
```python
import unittest

from src.farewell import farewell


class FarewellTest(unittest.TestCase):
    def test_farewell(self):
        self.assertEqual(farewell(), "goodbye")
```
- [ ] Run `python3 -m unittest tests.test_farewell` and see it fail with ModuleNotFoundError.
- [ ] Write `src/farewell.py`:
```python
def farewell():
    return "goodbye"
```
- [ ] Run `python3 -m unittest tests.test_greet tests.test_farewell`; it passes.
- [ ] In `docs/features/greetings.md`, remove the §3 item, add to §2 "The app says farewell (`src/farewell.py#farewell`).", set `status: done`.
- [ ] Commit: `git add src/farewell.py tests/test_farewell.py docs/features/greetings.md && git commit -m "feat: farewell"`.
EOF_PL
printf '*\n' > .perfectionist/build/.gitignore
cat > .perfectionist/build/add-farewell/progress.md <<EOF_L
# perfectionist-build ledger — plan: .claude/plans/add-farewell.md
Mode: inline
Preflight: Task 1 / Task 2 share no file or interface — clean
Task 1: base $(git rev-parse --short HEAD~1)
Task 1: complete (commits $(git rev-parse --short HEAD~1)..${task1}, self-check clean)
EOF_L
