---
name: perfectionist-plan
description: Write the implementation plan for a change, in repositories set up with perfectionist (docs/features/README.md has a `perfectionist:` key), from its approved proposal in docs/changes/<name>/, the open §3 items of a feature doc, or a specific request such as a bug fix or refactor. Use there instead of writing-plans. Does not apply in any other repository.
---

# perfectionist-plan

Turns a designed change into a plan an engineer with no context can execute task by task. Follow the
`perfectionist` skill throughout.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md`. If there is no file or no `perfectionist:` key:
when the user typed this skill, say the project is not set up and point to `/perfectionist-setup`;
otherwise stop, this skill does not apply.

## 2. Read the files, never the conversation

- **Large:** `docs/changes/<name>/proposal.md`. If its status is not `approved` or `in-progress`,
  stop and ask for approval (the `perfectionist` skill's approval rule). Read every feature doc its
  `features:` names.
- **Small:** the feature doc and the unchecked §3 items to build.
- **Direct:** a specific request with no design stage (a bug fix, a refactor, a request already
  exact). It is planned as a small change, Source: the request, and its tasks edit any feature doc
  the code makes untrue.
- The project's `CLAUDE.md` or `AGENTS.md`, and the code the plan will touch.

## 3. Where the plan goes

- **Large:** `docs/changes/<name>/plan.md`, committed on the change's branch as `docs: plan <name>`.
- **Small or direct:** `.claude/plans/<name>.md`. It is gitignored; do not commit it.

If the plan file already exists, revise it in place; do not start a second one.

## 4. The plan

Start with this header:

```markdown
# <Title> Implementation Plan

> Execute task by task. Steps use checkboxes (`- [ ]`).

**Goal:** <one sentence>
**Architecture:** <two or three sentences>
**Source:** <docs/changes/<name>/proposal.md, docs/features/<feature>.md §3, or the request>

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

- **Small or direct:** a task whose code makes a statement in a feature doc true or false edits that doc in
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

Invoke the chosen skill, superpowers' `subagent-driven-development` or `executing-plans`, with the plan's path.
Handing off to another plugin is temporary, until perfectionist's own build stage ships. If neither
skill is available, execute the plan here task by task, running each task's tests and committing as
written.
