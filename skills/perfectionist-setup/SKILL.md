---
name: perfectionist-setup
description: Set up a repository for perfectionist living feature docs. Run once per project.
disable-model-invocation: true
---

# perfectionist-setup

Sets up `docs/features/` for living feature docs. Ask one question per message and wait for the
answer. Never move, rename or rewrite an existing document, and never delete text. The only existing files setup edits are `docs/features/README.md` (adding keys and markers), the project's `CLAUDE.md` or `AGENTS.md` (after the user agrees), `.gitignore`, and, only if the user accepts the CI offer in step 8, the project's CI workflow. That offer also adds `.github/scripts/perfectionist_check.py`.

## 1. Already set up?

If `docs/features/README.md` has a `perfectionist:` key in its frontmatter, report the format, the
language and the number of feature docs, then stop.

## 2. Look for existing formats

Check for each of these and report what you find, with file counts:

| Found | Means |
|---|---|
| `docs/features/` without the key | an existing feature-doc contract |
| `openspec/` | OpenSpec specs and changes |
| `docs/superpowers/specs/` or `docs/superpowers/plans/` | superpowers designs and plans |
| `specs/NNN-*/` | spec-kit features |
| `docs/adr/` | architecture decision records |

## 3. Ask

1. **Format**, only if step 2 found something: keep the project's own format (`project`) or adopt
   perfectionist's (`standard`)? One line on each: `project` keeps their contract and adds routing,
   cite-or-delete and archive on top; `standard` uses perfectionist's 8-section format, and existing
   docs stay as they are until someone migrates them. With nothing found, use `standard` without
   asking.
2. **Language** of feature docs and proposals. Offer the language most existing docs are written in,
   or `en` if there are none.

## 4. Write `docs/features/README.md`

```markdown
---
perfectionist: standard
language: en
---
# Features

<!-- perfectionist-index:start -->
<!-- perfectionist-index:end -->
```

Use the user's answers for `perfectionist:` and `language:`. If the README already exists, merge those two keys into its existing frontmatter block (or add the block if it has none), add the markers under the title, and keep all its text. For `project`, ask where the project's contract lives and add one line below the index markers naming it, such as `Contract: see docs/features/CONTRACT.md` or `Contract: the sections below`. Do not move the contract. Tell the user once: under `project`, a doc is indexed and gets edit reminders only if its frontmatter has `feature:` and `paths:`, and setup does not add them to their docs.

## 5. Propose the CLAUDE.md block

Use the file the project already has, `CLAUDE.md` or `AGENTS.md`; if neither exists, `CLAUDE.md`.
Show this block, and add it only after the user agrees:

```markdown
## Feature docs (perfectionist)
- Feature docs live in `docs/features/`; follow the `perfectionist` skill for format, routing and archive.
- Large changes go through `docs/changes/<name>/` (proposal.md, plan.md); plans for small changes go to `.claude/plans/`.
- Open-ended feature work starts with the `perfectionist-think` skill; plans are written with `perfectionist-plan` and executed with `perfectionist-build`.
- Workflow skills from other plugins write their designs and plans to those locations, not to their own default paths.
- Before merging a branch that has `docs/changes/<name>/`, run the perfectionist archive procedure; it is done when the check exits 0.
```

## 6. Ignore personal plans

Add `.claude/plans/` to `.gitignore` unless an existing line already covers it.

## 7. Build the index

Run the check with `--fix-index` (see the perfectionist-check skill) and show its output.
Warnings are fine at this point. Errors in existing docs are reported, not fixed: with `standard`
chosen over an existing format, old docs fail until they are migrated, which is a separate task.

## 8. Offer a CI step

Ask whether to add one. If step 7 exited 1, say that the step will fail until those docs are fixed,
and offer a separate workflow file (`.github/workflows/feature-docs.yml`, below) instead of editing
an existing workflow. If yes:

1. Copy `scripts/check.py` from the perfectionist-check skill directory (the sibling of this
   skill's directory) to `.github/scripts/perfectionist_check.py`. Tell the user the version it
   prints with `--version`, so they know which version they copied.
2. Add this step to the project's existing CI workflow, after checkout. If there is none, or step 7
   exited 1, create `.github/workflows/feature-docs.yml`:

```yaml
name: feature-docs
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 .github/scripts/perfectionist_check.py --root .
```

Finish by listing the files you created or changed. Do not commit unless the user asks.
