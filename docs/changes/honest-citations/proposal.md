---
change: honest-citations
status: draft
features: [doc-contract]
---
# Honest citations and an archive trigger

## Why
Three gaps let a feature doc go stale while the tooling reports it healthy.

1. Nothing prompts the archive before merge. The Decisions table promises "a CLAUDE.md rule offers
   it at branch end", but the block setup writes only says to follow the skill. The check warns
   about an unarchived change folder only once it is already on the default branch.
2. A line citation can drift silently. The check verifies that the line exists, not that it still
   holds the code. Add lines above `check.py:253-326` and the citation still passes while pointing
   at different code. The README's "a check script fails when a citation stops resolving" claims
   more than the check does.
3. A doc cannot mention, inline, a path that deliberately does not exist (a file in a user's
   project, a file §3 plans to add). The only documented way out is a fenced block, so
   `doc-contract.md` itself drops backticks from such paths and reads inconsistently.

## Proposed changes
### doc-contract.md
- §2 CHANGED: the check also resolves symbol citations (`path#name`); a double-backtick span is
  never a citation; setup's CLAUDE.md block carries the archive trigger. §2 is shortened to what
  each part does, citing the skills instead of restating them.
- §4 CHANGED: the citation forms are listed, with symbol citations preferred for code that moves.
- §6 ADDED: rows for symbol citations and the double-backtick escape.
- §8 ADDED: a criterion for a symbol citation whose name is gone.

## Approach
- `check.py`: a token `path#name`, where `name` is an identifier or dotted identifiers, resolves
  when the file resolves and every part of `name` appears in it as a whole word (case-insensitive
  for Markdown files, where the name is a heading word). A `#` followed by anything else is an
  anchor: only the path is checked. A token with both `#name` and a line suffix is not a citation.
- Double-backtick spans are already skipped by the inline-code pattern; document that and test it.
- The core skill's cite-or-delete rule, the check skill's message table and the README state what
  the check does and does not catch, and recommend `#name` over line numbers for code that moves.
- Setup's CLAUDE.md block and this repository's `CLAUDE.md` gain one line: before merging a branch
  that has `docs/changes/<name>/`, run the archive procedure.

## Open questions
None.

## Out of scope
Detecting drift in line citations themselves (hashing cited lines, or a lockfile of cited content).
