# Proposal format (`docs/changes/<name>/proposal.md`)

```markdown
---
change: add-guest-checkout
status: draft                  # draft · approved · in-progress
approved-by: Ann Lee in chat, 2026-12-07   # only once approved, never while draft; see the perfectionist skill
features: [checkout, auth]     # docs this change affects; a new feature is written "name (new)"
---
# Guest checkout

## Why
## Proposed changes
### checkout.md
- §2 ADDED: …
- §6 CHANGED: …
- §8 REMOVED: …
## Approach
## Open questions
## Out of scope
## Draft feature doc
```

- **Why:** the problem, for a reader who was not in the conversation.
- **Proposed changes:** one `###` per affected feature doc, one line per section change, marked
  ADDED, CHANGED or REMOVED. They are applied at archive, as the code actually turned out.
- **Approach:** how it will be built, at the level a reviewer needs to approve it. Step-by-step work
  belongs in `plan.md`.
- **Draft feature doc:** only when the change creates a feature. The whole doc as it should read
  after archive, or an outline pointing at sections of this proposal that already hold the content.
- **status:** `draft` while it is written; `approved` once its owner says yes, recorded with
  `approved-by:` as the perfectionist skill describes; `in-progress` once building starts.
- Proposals are not citation-checked: they cite code that does not exist yet.
