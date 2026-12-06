# Feature doc format (`perfectionist: standard`)

One file per feature: `docs/features/<feature>.md`, kebab-case.

```markdown
---
feature: Checkout
status: in-progress            # proposed · in-progress · done · retired
paths:                         # code this feature owns, as globs from the repository root
  - apps/web/src/checkout/**
---
# Checkout

## 1. What it is
## 2. What exists
## 3. What is missing
## 4. Contracts
## 5. Screens
## 6. Decisions
## 7. Open questions
## 8. Acceptance criteria

## History
- 2026-12-06 · add-guest-checkout · #123
```

| Section | Required | Holds |
|---|---|---|
| 1. What it is | yes | Two sentences a PM or QA can read without the code. |
| 2. What exists | yes | Current behaviour, present tense, every claim cited. |
| 3. What is missing | yes | The only impermanent section: checkboxes for work not done. Empty when `status: done`. |
| 4. Contracts | no | APIs, schemas, events and file formats the feature owns, cited. |
| 5. Screens | no | Screens and their states, cited to the code that renders them. |
| 6. Decisions | yes | Choices that constrain future work, each with its reason. Keep a rejected option if someone could propose it again. |
| 7. Open questions | yes | Unresolved questions. Write "None." when there are none. |
| 8. Acceptance criteria | yes | Checks a PM or QA can run without reading code. |
| History | no | One line per archived change. |

- Headings may be in the project's language. The check recognises a section by its number
  (`## 6.`), so keep the numbers.
- Leave out an optional section that does not apply; do not leave it empty.
- `status`: `proposed` (agreed, nothing built) · `in-progress` · `done` (§3 empty) · `retired`
  (reason in §6).
- In `paths:`, `*` matches within one path segment and `**` matches any number of segments.
