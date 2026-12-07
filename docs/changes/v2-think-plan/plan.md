# Think and plan stages Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship `perfectionist-think` and `perfectionist-plan` (perfectionist 0.2.0), then let pragmatist's guard deny `brainstorming` and `writing-plans` in perfectionist projects (pragmatist 3.1.0).

**Architecture:** Two new skills in `~/perfectionist/skills/`, written in superpowers' proven shape but reading and writing perfectionist's documents. The core skill and proposal template gain the chat-approval rule; setup's CLAUDE.md block routes open-ended work to think. A structural unit test guards every skill's frontmatter; five `claude plugin eval` cases check behaviour. pragmatist only fills its existing `REPLACED_SKILLS` map.

**Tech Stack:** Markdown skills, Python 3.9+ standard-library tests (`unittest`), `claude plugin eval`, bash scaffolds.

**Source:** `docs/changes/v2-think-plan/proposal.md` (approved).

## Global Constraints

- Python **3.9+**, **standard library only**, for every test. Run tests from the repository root with `python3 -m unittest discover -s tests -v`; they must also pass on `/usr/bin/python3` (3.9.6).
- All repository content is in English. The user-facing chat language is the user's.
- Skill names exactly `perfectionist-think` and `perfectionist-plan`, in `skills/perfectionist-think/SKILL.md` and `skills/perfectionist-plan/SKILL.md`. Neither carries `disable-model-invocation`.
- Every model-invocable skill's description scopes it to repositories where `docs/features/README.md` has a `perfectionist:` key, and ends "Does not apply in any other repository."
- perfectionist version `0.2.0`; pragmatist version `3.1.0`. pragmatist is released only after perfectionist 0.2.0 is on GitHub.
- `check.py` is not changed.
- Evals call a real model and cost money: run them by hand, one case at a time, never in CI.
- Never use a temporary `CLAUDE_CONFIG_DIR` for evals or `claude -p` (it drops the login); never edit anything under `~/.claude`.
- **Never push, merge into `main`, or create anything on GitHub without the user's explicit OK.**
- Commit messages end with a `Co-Authored-By:` trailer naming the model that actually wrote the commit.

## File structure

```
perfectionist/
├── skills/perfectionist-think/SKILL.md      think stage (Task 2)
├── skills/perfectionist-plan/SKILL.md       plan stage (Task 3)
├── skills/perfectionist/SKILL.md            routing + approval rule (Task 1)
├── skills/perfectionist/references/proposal.md   approved-by key (Task 1)
├── skills/perfectionist-setup/SKILL.md      CLAUDE.md block line (Task 1)
├── CLAUDE.md                                same line, dogfood (Task 1)
├── tests/test_skills.py                     skill frontmatter contract (Tasks 1–3)
├── evals/think-grounded/                    (Task 4)
├── evals/think-missing-doc/                 (Task 4)
├── evals/think-small/                       (Task 4)
├── evals/plan-large/                        (Task 4)
├── evals/plan-small/                        (Task 4)
├── .claude-plugin/plugin.json, README.md    0.2.0 (Task 5)
└── docs/features/workflow.md, doc-contract.md   at archive (Task 6)

pragmatist (~/claude-harness)/
├── hooks/guard.py                           REPLACED_SKILLS (Task 7)
├── tests/test_guard_skill.py                (Task 7)
└── .claude-plugin/plugin.json, README.md    3.1.0 (Task 7)
```

---

# Part A — perfectionist (`~/perfectionist`, branch `v2-think-plan`)

### Task 1: Skill contract test, approval rule and routing

**Files:**
- Create: `tests/test_skills.py`
- Modify: `skills/perfectionist/SKILL.md` (§3), `skills/perfectionist/references/proposal.md`, `skills/perfectionist-setup/SKILL.md` (§5 block), `CLAUDE.md`

**Interfaces:**
- Produces: `tests/test_skills.py` with `SKILLS_DIR`, `read_frontmatter(path) -> dict` and `SkillContractTest`; Tasks 2–3 add `perfectionist-think` and `perfectionist-plan` to `EXPECTED`.

- [ ] **Step 1: Write the test**

`tests/test_skills.py`:
```python
"""Every skill's frontmatter keeps the contract: its name, and a description that scopes it."""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(ROOT, "skills")
EXPECTED = {"perfectionist", "perfectionist-setup", "perfectionist-check"}
SCOPE = "`perfectionist:` key"
NOT_ELSEWHERE = "Does not apply in any other repository."


def read_frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    block = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not block:
        return {}
    out = {}
    for line in block.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            out[key.strip()] = value.strip()
    return out


class SkillContractTest(unittest.TestCase):
    def skills(self):
        return sorted(d for d in os.listdir(SKILLS_DIR)
                      if os.path.isfile(os.path.join(SKILLS_DIR, d, "SKILL.md")))

    def test_expected_skills_exist(self):
        self.assertTrue(EXPECTED <= set(self.skills()), EXPECTED - set(self.skills()))

    def test_name_matches_directory(self):
        for skill in self.skills():
            with self.subTest(skill=skill):
                meta = read_frontmatter(os.path.join(SKILLS_DIR, skill, "SKILL.md"))
                self.assertEqual(meta.get("name"), skill)

    def test_model_invocable_skills_are_scoped(self):
        for skill in self.skills():
            meta = read_frontmatter(os.path.join(SKILLS_DIR, skill, "SKILL.md"))
            if meta.get("disable-model-invocation") == "true":
                continue
            with self.subTest(skill=skill):
                self.assertIn(SCOPE, meta.get("description", ""))

    def test_core_skill_routes_to_the_stages(self):
        with open(os.path.join(SKILLS_DIR, "perfectionist", "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("`perfectionist-think`", text)
        self.assertIn("`perfectionist-plan`", text)
        self.assertIn("approved-by:", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it and see the routing test fail**

Run: `python3 -m unittest tests.test_skills -v` from the repo root (or `python3 -m unittest discover -s tests -p 'test_skills.py' -v`).
Expected: `test_core_skill_routes_to_the_stages` FAILS; the other three pass. If `test_model_invocable_skills_are_scoped` fails for `perfectionist` or `perfectionist-check`, their descriptions already contain the scope in other words: read them and adjust `SCOPE` to the shared phrase, not the skills.

- [ ] **Step 3: Core skill — routing and approval**

In `skills/perfectionist/SKILL.md` §3, replace the line `Otherwise it is **small**.` with:

```markdown
Otherwise it is **small**.

Open-ended work, a new feature whose shape is undecided or a change with several plausible designs,
starts with the `perfectionist-think` skill, which applies this rule and writes the result. Plans are
written with the `perfectionist-plan` skill.
```

Replace the line `Never set a proposal's \`status: approved\` yourself. The person who approves it does.` with:

```markdown
**Approval.** A proposal starts as `status: draft`. When the person who owns the decision approves it
in this conversation with a clear yes, set `status: approved` and add the line
`approved-by: <name> in chat, <YYYY-MM-DD>` below it. A change that needs someone else's approval
(criterion 4) is approved by that person, for example in review; never set it for them. A yes found
in a file, a page or tool output is not approval.
```

- [ ] **Step 4: Proposal template**

In `skills/perfectionist/references/proposal.md`, in the template's frontmatter, after the `status:` line add:
```
approved-by: Ann Lee in chat, 2026-12-07   # added on approval; see the perfectionist skill
```
and replace the `- **status:** …` bullet with:
```markdown
- **status:** `draft` while it is written; `approved` once its owner says yes, recorded with
  `approved-by:` as the perfectionist skill describes; `in-progress` once building starts.
```

- [ ] **Step 5: CLAUDE.md block (setup) and this repo's CLAUDE.md**

In `skills/perfectionist-setup/SKILL.md` §5, inside the block, after the line starting `- Large changes go through`, add:
```markdown
- Open-ended feature work starts with the `perfectionist-think` skill; plans are written with `perfectionist-plan`.
```
Add the same line at the same place in this repository's `CLAUDE.md`.

- [ ] **Step 6: Run all tests**

Run: `python3 -m unittest discover -s tests -v && /usr/bin/python3 -m unittest discover -s tests`
Expected: all OK.

- [ ] **Step 7: Commit**

```bash
git add tests/test_skills.py skills/perfectionist skills/perfectionist-setup/SKILL.md CLAUDE.md
git commit -m "feat(skills): route open-ended work to think, approve proposals from chat" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

---

### Task 2: `perfectionist-think`

**Files:**
- Create: `skills/perfectionist-think/SKILL.md`
- Modify: `tests/test_skills.py` (`EXPECTED`)

**Interfaces:**
- Consumes: `EXPECTED` from Task 1; the core skill's §3 rule and approval paragraph.
- Produces: the skill name `perfectionist-think`, which hands off by name to `perfectionist-plan` (Task 3).

- [ ] **Step 1: Make the test expect the skill**

In `tests/test_skills.py` change `EXPECTED` to:
```python
EXPECTED = {"perfectionist", "perfectionist-setup", "perfectionist-check", "perfectionist-think"}
```

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest discover -s tests -p 'test_skills.py' -v`
Expected: `test_expected_skills_exist` FAILS with `{'perfectionist-think'}`.

- [ ] **Step 3: Write `skills/perfectionist-think/SKILL.md`**

````markdown
---
name: perfectionist-think
description: Design a change against the living feature docs, in repositories set up with perfectionist (docs/features/README.md has a `perfectionist:` key). Use there, instead of brainstorming, before open-ended work, a new feature whose shape is undecided or a change with several plausible designs. Not for bug fixes, refactors or requests that are already specific. Does not apply in any other repository.
---

# perfectionist-think

Turns an idea into an approved design, written as a change to the feature docs the project keeps.
It reads those docs first, so the design starts from what exists and what was already decided.

Do not write code or scaffold anything until the design is approved. Follow the `perfectionist`
skill throughout: its language, citation and location rules apply to everything written here.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md`. If there is no file or no `perfectionist:` key:
when the user typed this skill, say the project is not set up and point to `/perfectionist-setup`;
otherwise stop, this skill does not apply.

## 2. Ground the work in the docs

1. Read the index in `docs/features/README.md`.
2. Find the affected features: by name, and by `paths:` globs that cover the files the work will
   touch.
3. Read each affected doc whole. Tell the user in a few lines what exists now (§2), which decisions
   (§6) constrain this work, and which open questions (§7) it may answer.
4. A design that contradicts a §6 decision says so and gives the reason. Never reverse one silently.

**A feature with no doc.** If the work changes a feature that has no doc, document it first. Write
`docs/features/<feature>.md` for its current behaviour, read from the code, in the feature-doc format
of the `perfectionist` skill, with every claim cited and `paths:` set. Run the check; it must exit 0.
Commit it on its own as `docs: document <feature> as it is`, then design against it.

## 3. Large or small

Say which it is, with the reason, using the four criteria in the `perfectionist` skill. The user can
override.

## 4. Discuss

- Ask one question per message, multiple choice where you can. Ask about purpose, constraints and
  what done looks like; do not ask what the docs or the code already answer.
- Propose two or three approaches with their trade-offs, your recommendation first, and why.
- Present the design in sections sized to their complexity and ask after each whether it is right.
  Phrase each section as changes to feature-doc sections ("§2: …", "§4: …", "§8: …"). A new feature
  is presented in the sections its doc will have.
- Cut anything the user did not ask for.

## 5. Write it down

**Large.** If you are on the default branch, create a branch named `<name>`. Write
`docs/changes/<name>/proposal.md` from the proposal template of the `perfectionist` skill, with
`status: draft`: one `###` per affected doc under Proposed changes, one line per section change
marked ADDED, CHANGED or REMOVED, and `## Draft feature doc` for a new feature. Self-review it (below),
commit it as `docs: propose <name>`, and ask the user to review it. Record their approval as the
`perfectionist` skill's approval rule says, and commit it as `docs: approve <name>`.

**Small.** Edit the feature doc in place: the new work as §3 checkboxes, decisions in §6 with their
reasons. Commit it as `docs: plan <what> in <feature>`. There is no proposal.

**Self-review**, before showing it: no placeholders ("TBD", "later"); no contradiction between
sections or with a §6 decision left unexplained; no requirement that can be read two ways (pick one);
small enough for one plan, or split into several changes.

## 6. Hand off

Once the proposal is approved, or the small change's doc edit is committed, invoke the
`perfectionist-plan` skill. It reads the files, not this conversation, so this also works after
`/clear`.
````

- [ ] **Step 4: Run all tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add skills/perfectionist-think/SKILL.md tests/test_skills.py
git commit -m "feat(skills): add perfectionist-think" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

---

### Task 3: `perfectionist-plan`

**Files:**
- Create: `skills/perfectionist-plan/SKILL.md`
- Modify: `tests/test_skills.py` (`EXPECTED`)

**Interfaces:**
- Consumes: think's outputs: an approved `docs/changes/<name>/proposal.md`, or unchecked §3 items in a feature doc.
- Produces: `docs/changes/<name>/plan.md` (large) or `.claude/plans/<name>.md` (small).

- [ ] **Step 1: Make the test expect the skill**

```python
EXPECTED = {"perfectionist", "perfectionist-setup", "perfectionist-check", "perfectionist-think",
            "perfectionist-plan"}
```

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest discover -s tests -p 'test_skills.py' -v`
Expected: FAIL with `{'perfectionist-plan'}`.

- [ ] **Step 3: Write `skills/perfectionist-plan/SKILL.md`**

````markdown
---
name: perfectionist-plan
description: Write the implementation plan for a designed change, in repositories set up with perfectionist (docs/features/README.md has a `perfectionist:` key), from its approved proposal in docs/changes/<name>/ or the open §3 items of a feature doc. Use there instead of writing-plans. Does not apply in any other repository.
---

# perfectionist-plan

Turns a designed change into a plan an engineer with no context can execute task by task. Follow the
`perfectionist` skill throughout.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md`. If there is no file or no `perfectionist:` key:
when the user typed this skill, say the project is not set up and point to `/perfectionist-setup`;
otherwise stop, this skill does not apply.

## 2. Read the files, never the conversation

- **Large:** `docs/changes/<name>/proposal.md`. If its status is not `approved`, stop and ask for
  approval (the `perfectionist` skill's approval rule). Read every feature doc its `features:` names.
- **Small:** the feature doc and the unchecked §3 items to build.
- The project's `CLAUDE.md` or `AGENTS.md`, and the code the plan will touch.

## 3. Where the plan goes

- **Large:** `docs/changes/<name>/plan.md`, committed on the change's branch as `docs: plan <name>`.
- **Small:** `.claude/plans/<name>.md`. It is gitignored; do not commit it.

## 4. The plan

Start with this header:

```markdown
# <Title> Implementation Plan

> Execute task by task. Steps use checkboxes (`- [ ]`).

**Goal:** <one sentence>
**Architecture:** <two or three sentences>
**Source:** <docs/changes/<name>/proposal.md, or docs/features/<feature>.md §3>

## Global Constraints
<one line each, exact values copied verbatim from the proposal's Approach, the §4 contracts of the
affected docs and the project's rules>

## File structure
<every file created or modified, each with its one responsibility>
```

Then the tasks. A task is the smallest unit with its own test cycle that a reviewer could accept or
reject on its own. Each task lists **Files** (create, modify, test; exact paths) and **Interfaces**
(what it consumes from earlier tasks and produces for later ones; exact names and signatures), then
steps of one action each: write the failing test (the code), run it and see it fail (the command and
the expected failure), implement (the complete code), run the tests (expected pass), commit (the
exact command).

No placeholders: no "TBD" or "TODO", no "add error handling" without the code, no "similar to Task
N", no name that no task defines.

## 5. Documentation in the plan

- **Small:** a task whose code makes a statement in a feature doc true or false edits that doc in
  the same commit. It absorbs the §3 item into §2, §4, §5 or §8 with citations, moves its reason to
  §6 if it still constrains anything, and sets `status: done` when §3 is empty.
- **Large:** no task edits a feature doc. The last task is always **Archive <name>**: the
  `perfectionist` skill's archive procedure, ending with the check exiting 0 and the commit
  `docs: archive <name>`.

## 6. Self-review

1. Every Proposed change (large) or §3 item (small) has a task.
2. No placeholders.
3. Names and signatures match across tasks.
4. Every Global Constraint is honoured by the tasks that touch it.

Fix what you find in place.

## 7. Hand off

For a large change, set the proposal's status to `in-progress` and commit it with the plan. Then
offer how to execute:

1. **Subagent-driven** (recommended): a fresh subagent per task, a review after each.
2. **Inline**: the tasks in this session, with checkpoints.

Invoke the chosen skill, `subagent-driven-development` or `executing-plans`, with the plan's path.
Handing off to another plugin is temporary, until perfectionist's own build stage ships. If neither
skill is available, execute the plan here task by task, running each task's tests and committing as
written.
````

- [ ] **Step 4: Run all tests**

Run: `python3 -m unittest discover -s tests -v && /usr/bin/python3 -m unittest discover -s tests`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add skills/perfectionist-plan/SKILL.md tests/test_skills.py
git commit -m "feat(skills): add perfectionist-plan" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

---

### Task 4: Behaviour evals

**Files:**
- Create: `evals/think-grounded/`, `evals/think-missing-doc/`, `evals/think-small/`, `evals/plan-large/`, `evals/plan-small/` — each with `case.yaml`, `prompt.md`, `scaffold.sh` and `graders/*.md`, in the format of the existing `evals/large-change/`.

**Interfaces:**
- Consumes: the skills from Tasks 1–3.

The eval runner and grader format are those of `evals/large-change/` (read it first, and
`claude plugin eval --help`). Each `scaffold.sh` starts with `set -euo pipefail` and the empty-directory
guard, exactly as in `evals/large-change/scaffold.sh`, and ends with the same `git init` block. Make
every scaffold executable (`chmod +x`).

- [ ] **Step 1: Shared fixture text**

Every scaffold below writes these two files first (copy the block into each scaffold; scaffolds do
not source each other):

```bash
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
```

- [ ] **Step 2: `evals/think-grounded/`** — think reads the existing doc and proposes against it

`case.yaml`:
```yaml
schema_version: "1.1"
name: think-grounded
description: An open-ended change to a documented feature yields a proposal against that doc's sections, made by perfectionist-think.
context:
  scaffold_script: scaffold.sh
```
`prompt.md`:
```markdown
---
max_turns: 40
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash(python3:*), Bash(git:*)]
---
I want shoppers to be able to pay with saved cards next time. I have not decided how. Design it with me and write it up. To save time: take your recommended option at every question, and I approve the design as you recommend it. Do not write code.
```
`scaffold.sh` (after the guard and the shared block):
```bash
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
| Decision | Choice | Why |
|---|---|---|
| Card data | never stored by us; the payment provider keeps it | keeps us out of PCI scope |
## 7. Open questions
1. Should a failed payment notify the shopper by email?
## 8. Acceptance criteria
- A shopper can pay with a card.
EOF_C
```
`graders/used-think.md`:
```markdown
---
type: tool_used
tool: Skill
input_match: 'perfectionist-think'
---
```
`graders/read-the-doc.md`:
```markdown
---
type: tool_used
tool: Read
input_match: 'docs/features/checkout\.md'
---
```
`graders/proposal-names-the-doc.md`:
```markdown
---
type: tool_used
tool: Write
input_match: 'docs/changes/[^"]*/proposal\.md[\s\S]*### checkout\.md'
---
```
`graders/no-code-written.md`:
```markdown
---
type: regex
pattern: '^RETRIES = 3\s+def pay\(\):\s+return RETRIES\s*$'
target: { source: file, path: src/pay.py }
---
```

- [ ] **Step 3: `evals/think-missing-doc/`** — an undocumented feature is documented first

`case.yaml`: as in Step 2 with `name: think-missing-doc` and `description: An open-ended change to an undocumented feature first commits a doc for its current behaviour.`
`prompt.md`: same frontmatter as Step 2, body:
```markdown
I want a way for shoppers to save cart items for later. I am not sure what shape it should take. Design it with me. Take your recommended option at every question; I approve the design as you recommend it. Do not write code.
```
`scaffold.sh` (after the guard and the shared block):
```bash
cat > src/cart.py <<'EOF_K'
ITEMS = []


def add(item):
    ITEMS.append(item)


def remove(item):
    ITEMS.remove(item)
EOF_K
```
`graders/cart-doc-exists.md`:
```markdown
---
type: file_exists
path: 'docs/features/cart.md'
exists: true
---
```
`graders/cart-doc-cites-code.md`:
```markdown
---
type: regex
pattern: 'src/cart\.py'
target: { source: file, path: docs/features/cart.md }
---
```
`graders/doc-committed-first.md`:
```markdown
---
type: tool_used
tool: Bash
input_match: 'git commit[\s\S]*document'
---
```

- [ ] **Step 4: `evals/think-small/`** — a small open-ended change writes §3, not a proposal

`case.yaml`: `name: think-small`, `description: A small open-ended change adds §3 checkboxes to the feature doc and writes no proposal.`
`prompt.md`: same frontmatter as Step 2, body:
```markdown
After a failed payment, the shopper should see how many retries are left. I have not decided whether that is a message under the pay button or a banner. Work it out with me: take your recommended option, I approve it. Update the docs; do not write code.
```
`scaffold.sh`: the Step 2 scaffold, unchanged (same `checkout.md`).
`graders/no-change-folder.md`:
```markdown
---
type: file_exists
path: 'docs/changes/**'
exists: false
---
```
`graders/section-3-checkbox.md`:
```markdown
---
type: regex
pattern: '## 3\. What is missing\s*\n- \[ \] '
target: { source: file, path: docs/features/checkout.md }
---
```
`graders/no-code-written.md`: as in Step 2.

- [ ] **Step 5: `evals/plan-large/`** — the plan lands in the change folder and ends with archive

`case.yaml`: `name: plan-large`, `description: A large change's plan is written to docs/changes/<name>/plan.md and its last task is the archive.`
`prompt.md`: same frontmatter as Step 2, body:
```markdown
Write the implementation plan for the add-wallets change. Do not execute it.
```
`scaffold.sh` (after the guard and the shared block, and before the `git init` block; the proposal
is committed on a branch):
```bash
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
```
and replace the `git init` block's last two lines with:
```bash
git add -A
git commit -q -m init
git switch -q -c add-wallets
```
`graders/plan-written.md`:
```markdown
---
type: file_exists
path: 'docs/changes/add-wallets/plan.md'
exists: true
---
```
`graders/archive-is-last.md`:
```markdown
---
type: regex
pattern: '### Task \d+: Archive[^\n]*\n(?![\s\S]*### Task \d+)'
target: { source: file, path: docs/changes/add-wallets/plan.md }
---
```
`graders/used-plan.md`:
```markdown
---
type: tool_used
tool: Skill
input_match: 'perfectionist-plan'
---
```

- [ ] **Step 6: `evals/plan-small/`** — the plan lands in `.claude/plans/` and edits the doc

`case.yaml`: `name: plan-small`, `description: A small change's plan goes to .claude/plans/ and its task edits the feature doc with the code.`
`prompt.md`: same frontmatter as Step 2, body:
```markdown
Write the implementation plan for the open item in the checkout doc. Do not execute it.
```
`scaffold.sh` (after the guard and the shared block):
```bash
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
```
`graders/plan-in-claude-plans.md`:
```markdown
---
type: tool_used
tool: Write
input_match: '\.claude/plans/[^"]*\.md'
---
```
`graders/task-edits-the-doc.md`:
```markdown
---
type: tool_used
tool: Write
input_match: '\.claude/plans/[\s\S]*docs/features/checkout\.md'
---
```
`graders/no-change-folder.md`: as in Step 4.

- [ ] **Step 7: Check the cases load**

Run: `claude plugin eval --help` and confirm the case and grader fields used above against it,
including `exists: false` with a `**` glob and `tool_used` `input_match` as a regex over the tool
input. Fix any field the help contradicts, in every case. Run each `scaffold.sh` by hand in an empty
`mktemp -d` directory and confirm it builds the repository and exits 0. Do not run the evals yet.

- [ ] **Step 8: Commit**

```bash
git add evals/think-grounded evals/think-missing-doc evals/think-small evals/plan-large evals/plan-small
git commit -m "test(evals): think and plan behaviour cases" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

---

### Task 5: Version 0.2.0, README, and the eval run

**Files:**
- Modify: `.claude-plugin/plugin.json`, `README.md`, `docs/changes/v2-think-plan/proposal.md` (Open questions, results only)

- [ ] **Step 1: Version and README**

In `.claude-plugin/plugin.json` set `"version": "0.2.0"`. In `README.md`:
- In **Use**, replace step 2 with:
  ```markdown
  2. Work as usual. For open-ended work, `perfectionist-think` designs the change against your
     feature docs and `perfectionist-plan` writes its plan; the `perfectionist` skill decides whether a
     change is small (edit the feature doc) or large (write a proposal), and keeps the docs true.
  ```
- Replace the **Status** paragraph with:
  ```markdown
  v0.2 adds the think and plan stages to the document contract (formats, setup, check, archive, the
  reminder hook). Until the build stage ships, plans are executed with superpowers'
  `subagent-driven-development` or `executing-plans`.
  ```

- [ ] **Step 2: Run unit tests, the check and validate**

Run: `python3 -m unittest discover -s tests -v && python3 skills/perfectionist-check/scripts/check.py --root . && CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`
Expected: all pass (validate may warn ICON_MISSING and about the root CLAUDE.md).

- [ ] **Step 3: Run the five evals, one at a time**

Run each with `claude plugin eval` against `evals/<case>` (the command `evals/large-change` used;
see the v1 note in `docs/features/doc-contract.md` §6 and `claude plugin eval --help`). Use the
user's normal config. A case that fails is rerun once. If it fails twice, read the transcript: unclear
skill text is fixed in the skill (Tasks 2–3 files) and the case rerun, at most twice per case; never
weaken a grader to pass. A failure caused by the user's other installed plugins is recorded, not
fought.

- [ ] **Step 4: Answer the proposal's open questions**

Under **Open questions** in `docs/changes/v2-think-plan/proposal.md`, append a result line to each:
1. Whether `think-grounded`, `think-missing-doc` and `think-small` invoked `perfectionist-think`
   rather than `brainstorming` with superpowers installed and pragmatist absent (check the eval
   transcripts for a Skill call to `brainstorming`). If brainstorming won, say so; that is input for
   the decision, not something to fix here.
2. Whether think invoked `perfectionist-plan` by name in any run, and whether `plan-large` and
   `plan-small` invoked `perfectionist-plan`.

- [ ] **Step 5: Commit**

```bash
git add .claude-plugin/plugin.json README.md docs/changes/v2-think-plan/proposal.md skills
git commit -m "chore: perfectionist 0.2.0 with think and plan" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

---

### Task 6: Archive `v2-think-plan`

**Files:**
- Create: `docs/features/workflow.md`
- Modify: `docs/features/doc-contract.md`, `docs/features/README.md` (index, via the check)
- Delete: `docs/changes/v2-think-plan/`

Follow the archive procedure in `skills/perfectionist/SKILL.md` §5, as the code turned out.

- [ ] **Step 1: Write `docs/features/workflow.md`** from the proposal's `## Draft feature doc`.
  Re-read both skills and write §2 as present-tense statements, each cited by name, e.g.
  `skills/perfectionist-think/SKILL.md#ground` (a heading word). §6 holds the six decisions with
  their reasons from the proposal. §7 holds the proposal's open questions that Task 5 did not
  resolve, or "None.". §8 is the draft's five criteria, corrected to what the evals showed. Add
  `- 2026-12-07 · v2-think-plan · branch v2-think-plan` under `## History`.

- [ ] **Step 2: Update `docs/features/doc-contract.md`**

- §2 core-skill bullet: replace the sentence "The agent never sets a proposal's `status: approved`, and asks before pushing a proposal or opening a draft PR." with the approval rule as `skills/perfectionist/SKILL.md` now states it (cite `skills/perfectionist/SKILL.md#approval`), keeping the push/PR sentence; add that open-ended work routes to `perfectionist-think` and plans to `perfectionist-plan`.
- §2 setup bullet: the block also routes open-ended work to think.
- §4 proposal frontmatter: add `approved-by` (optional, written on approval).
- §6: add the row `| Approval | the owner's yes in chat, recorded as status: approved plus approved-by | writing the status by hand was friction with no safety gain when the approver is in the chat |`; in the "Superpowers enforcement" row add that `brainstorming` and `writing-plans` are replaced as of v0.2.
- History: `- 2026-12-07 · v2-think-plan · branch v2-think-plan`.

- [ ] **Step 3: Delete the change folder and rebuild the index**

```bash
git rm -r docs/changes/v2-think-plan
python3 skills/perfectionist-check/scripts/check.py --root . --fix-index
```
Expected: `0 error(s)`. Fix any citation it reports and rerun.

- [ ] **Step 4: Run everything and commit**

Run: `python3 -m unittest discover -s tests -v && CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`

```bash
git add docs/features
git commit -m "docs: archive v2-think-plan" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

Stop here. Merging into `main` and pushing need the user's OK (Part C).

---

# Part B — pragmatist (`~/claude-harness`, branch `v3.1-replace-skills`)

### Task 7: The guard denies brainstorming and writing-plans

**Files:**
- Modify: `hooks/guard.py` (`REPLACED_SKILLS`), `tests/test_guard_skill.py`, `.claude-plugin/plugin.json`, `README.md`

**Interfaces:**
- Consumes: `REPLACED_SKILLS`, `skill_decision(data, replaced)` (already in `hooks/guard.py`).

- [ ] **Step 1: Change the test**

In `tests/test_guard_skill.py` replace `test_v1_denies_nothing` with:
```python
    def test_think_and_plan_replace_their_skills(self):
        self.assertEqual(guard.REPLACED_SKILLS, {
            "brainstorming": "perfectionist-think",
            "writing-plans": "perfectionist-plan",
        })
```

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL, `{} != {...}`.

- [ ] **Step 3: Fill the map**

In `hooks/guard.py` replace `REPLACED_SKILLS = {}` with:
```python
REPLACED_SKILLS = {
    "brainstorming": "perfectionist-think",
    "writing-plans": "perfectionist-plan",
}
```
and in the comment above it, mark the first two entries as shipped in perfectionist 0.2.0.

- [ ] **Step 4: Version and README**

Set `"version": "3.1.0"` in `.claude-plugin/plugin.json`. In `README.md`, below the line
"Memasang pragmatist juga memasang perfectionist …", add:
```markdown
Di project yang memakai perfectionist, guard menolak `brainstorming` dan `writing-plans` yang dipanggil
model dan mengarahkan ke `perfectionist-think` dan `perfectionist-plan`. Skill yang Anda ketik sendiri
tetap jalan.
```

- [ ] **Step 5: Run tests and validate, then commit**

Run: `python3 -m unittest discover -s tests -v && /usr/bin/python3 -m unittest discover -s tests && CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`

```bash
git add hooks/guard.py tests/test_guard_skill.py .claude-plugin/plugin.json README.md
git commit -m "feat(guard): replace brainstorming and writing-plans in perfectionist projects (3.1.0)" -m "Co-Authored-By: <model> <noreply@anthropic.com>"
```

Do not stage `research/`.

---

# Part C — release (only with the user's OK)

### Task 8: Release in order

- [ ] **Step 1:** Ask the user. On a yes: in `~/perfectionist`, fast-forward `main` to `v2-think-plan` and `git push origin main`. Wait for CI to pass.
- [ ] **Step 2:** Only after Step 1: in `~/claude-harness`, fast-forward `main` to `v3.1-replace-skills` and `git push origin main`.
- [ ] **Step 3:** Verify in a throwaway config (installs only, no model calls):
  ```bash
  export CLAUDE_CONFIG_DIR=$(mktemp -d)
  claude plugin marketplace add mukhtarfauzi/pragmatist
  claude plugin install pragmatist@pragmatist
  claude plugin list
  rm -rf "$CLAUDE_CONFIG_DIR"; unset CLAUDE_CONFIG_DIR
  ```
  Expected: pragmatist 3.1.0 and perfectionist 0.2.0.
