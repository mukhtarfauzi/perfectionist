---
change: v2-think-plan
status: approved
approved-by: Mukhtar Fauzi in chat, 2026-12-07
features: [doc-contract, workflow (new)]
---
# Think and plan stages

## Why
perfectionist v0.1 defines where documents go and keeps them true, but the work that produces them
still runs through superpowers' `brainstorming` and `writing-plans`. Those skills start every design
from a blank page: they never read the living feature docs, so their output is a free-standing spec
instead of a change to the documents the project already keeps. Decisions recorded in a doc's §6 are
re-argued, its §7 questions go unseen, and the design has to be re-expressed against the docs at
archive.

This change adds the first two workflow stages of the suite, `perfectionist-think` and
`perfectionist-plan`. They keep the shape that works in superpowers and change what they read and
write: think starts from the affected feature docs, and both write in perfectionist's formats and
locations. Think and plan ship together, so that once pragmatist's guard denies `brainstorming` in a
perfectionist project there is no gap between an approved design and its plan.

## Proposed changes
### doc-contract.md
- §2 CHANGED: the core skill routes open-ended feature work to `perfectionist-think` and plan writing
  to `perfectionist-plan`; setup's CLAUDE.md block says the same.
- §2 CHANGED: a proposal is approved by its owner's explicit yes in chat, which the agent records as
  `status: approved` plus `approved-by:`; a change that needs someone else's approval (criterion 4)
  is still approved by that person.
- §4 CHANGED: proposal frontmatter gains an optional `approved-by` key.
- §6 ADDED: the approval decision, with the reason (writing the status by hand was friction with no
  safety gain when the approver is the person in the chat).
- §6 CHANGED: "Superpowers enforcement" notes that `brainstorming` and `writing-plans` are now
  replaced.

### workflow.md (new)
The whole doc is drafted below.

## Approach
- **Two skills of our own**, `skills/perfectionist-think/SKILL.md` and
  `skills/perfectionist-plan/SKILL.md`, written for perfectionist rather than wrapping or forking
  superpowers (v1 decision: a suite of our own). Their process follows superpowers' proven shape:
  one question per message, two or three approaches with a recommendation, the design presented
  section by section for approval, a self-review, then the user's review.
- **Think, when.** Model-invoked only in a set-up repository, and only for open-ended work: a new
  feature whose shape is undecided, or several plausible designs. Bug fixes, refactors and specific
  requests go straight to work. Typing `/perfectionist-think` runs it for any change; in a repository
  that is not set up it says so and points to `/perfectionist-setup`.
- **Think, grounding.** It reads the index, finds the affected features by name and by `paths:`
  matching the files the work will touch, and reads each affected doc whole. §2 is the starting
  point, §6 decisions are not reversed silently (a design that contradicts one says so), and §7
  questions are checked for ones the design answers. A feature with no doc gets one first: think
  documents the current behaviour from the code, with citations, as its own commit
  (`docs: document <feature> as it is`), and the check must pass before design starts.
- **Think, output.** It states large or small with the reason (the core skill's four criteria).
  Design sections are phrased as changes to feature-doc sections. Large: `proposal.md` from the
  template, committed first on a `<name>` branch. Small: new work as §3 checkboxes and decisions in
  §6 of the feature doc, no proposal. Then it hands off to `perfectionist-plan`.
- **Plan.** It reads files only: the proposal (large) or the doc's §3 items (small), the affected
  feature docs, and the project's CLAUDE.md or AGENTS.md. It writes `docs/changes/<name>/plan.md`
  (large, committed) or `.claude/plans/<name>.md` (small). The plan keeps writing-plans' form:
  header, Global Constraints, small test-first tasks with complete code, a self-review. Global
  Constraints come from the proposal's Approach, the docs' §4 and the project rules. Small: every
  task whose code makes a doc statement true or false edits that doc in the same commit, absorbing
  §3 items. Large: feature docs are not touched during the build, and the last task is always the
  core skill's archive procedure. Just before handing off to an executor it sets the proposal to `in-progress`.
- **Plan, hand-off.** Until `perfectionist-build` ships, plan offers superpowers'
  `subagent-driven-development` (recommended) or `executing-plans` and invokes the user's choice.
  This is a deliberate, temporary exception to "a stage hands off only to this suite". Without
  superpowers, the plan is executed task by task in the session.
- **Approval.** The core skill and the proposal template change as in Proposed changes.
- **pragmatist.** `REPLACED_SKILLS` gains `brainstorming → perfectionist-think` and
  `writing-plans → perfectionist-plan`. Release perfectionist 0.2.0 first, then pragmatist 3.1.0,
  so the guard never denies a skill whose replacement is not installed.
- **Evals,** run by hand like v1's: think reads the existing doc and its proposal names that doc's
  sections; a feature with no doc gets one committed first; a small change produces §3 checkboxes
  and no proposal; a large plan lands in `docs/changes/<name>/plan.md` with archive as its last
  task; a small plan lands in `.claude/plans/` with the doc edit inside a task.

## Open questions
1. Without pragmatist's guard, `brainstorming`'s description ("You MUST use this before any creative
   work") competes with think's in a perfectionist project. Is think's description plus the
   CLAUDE.md line enough for think to win, or does perfectionist need a hook of its own? The evals
   answer this; they run once with superpowers installed and without pragmatist.
   Result (2026-12-07): `think-grounded`, `think-missing-doc` and `think-small` each invoked
   `perfectionist:perfectionist-think` and never called `brainstorming`. This does not answer the
   question: the eval runner starts each run with its own config, and the loaded skills and plugins
   there included neither superpowers nor pragmatist, so `brainstorming` was not available to compete.
   think wins when it has no competitor; the case against a competitor is still untested.
   Result with a competitor (2026-12-07): the `think-grounded` and `think-small` prompts were run with
   `claude -p --plugin-dir` in the owner's normal config, where superpowers' `brainstorming` and
   `writing-plans` are loaded and pragmatist is not (the fixtures have no project CLAUDE.md, so the
   setup line was absent). think-grounded invoked `brainstorming` first, then, after reading
   `docs/features/`, the `perfectionist` and `perfectionist-think` skills, and wrote the proposal on
   branch `add-saved-cards` as think says. think-small never invoked `brainstorming`: it loaded the
   `perfectionist` skill, read think's SKILL.md and edited the feature doc's §3 and §6, but did not
   commit the edit. So think's description alone does not stop `brainstorming` from firing first;
   the docs pulled the run back on course. Whether that is enough, or perfectionist needs its own
   hook, stays open for the workflow doc.
2. Does a skill reliably invoke the next one by name (think → plan, plan → superpowers), in Claude
   Code and through `npx skills` in other agents?
   Result (2026-12-07): partly. `plan-large` invoked `perfectionist:perfectionist-plan`; `plan-small`
   did too (its grader does not require it, the transcript shows it). No think run invoked
   `perfectionist-plan` although think's step 6 says to; the models stopped after the proposal or doc
   edit (one said it stopped because the prompt said not to write code), so the handoff did not fire
   in these runs. plan -> superpowers and the `npx skills` path were
   not tested.
   The two `claude -p` runs above did not invoke `perfectionist-plan` either: think-grounded stopped
   after `docs: approve`, think-small before committing.

## Out of scope
- `perfectionist-build` and `perfectionist-finish` (sub-projects 4 and 5).
- Any change to `check.py`.
- Migrating existing projects' CLAUDE.md blocks; the new line reaches projects set up from now on.

## Draft feature doc
`docs/features/workflow.md`, as it should read after archive:

```markdown
---
feature: Workflow stages
status: in-progress
paths:
  - skills/perfectionist-think/**
  - skills/perfectionist-plan/**
---
# Workflow stages

## 1. What it is
The stages that take a feature from idea to merged code while writing into the living docs: think
designs a change against the feature docs, plan turns it into tasks. Build and finish come later.

## 2. What exists
- perfectionist-think: when it runs, grounding in the affected docs, writing a missing doc first,
  large or small, the discussion, proposal or §3 output, hand-off to plan (cited to its SKILL.md).
- perfectionist-plan: inputs, plan locations, plan form, doc edits per task (small) or archive as the
  last task (large), proposal status, hand-off to superpowers until build ships.

## 3. What is missing
- [ ] perfectionist-build (sub-project 4).
- [ ] perfectionist-finish (sub-project 5).

## 6. Decisions
- Think and plan ship together (no gap once the guard denies brainstorming).
- Think runs only for open-ended work; size decides only its output.
- A feature with no doc is documented as it is before the design.
- Skills of our own in superpowers' shape, not a wrapper or fork.
- Plan hands off to superpowers until build ships.
- Approval by the owner's yes in chat, recorded with approved-by.

## 7. Open questions
(Carried from this proposal if still open at archive.)

## 8. Acceptance criteria
- Asking for an open-ended change to a documented feature produces a proposal whose Proposed changes
  name sections of that feature's doc.
- Asking for one on an undocumented feature first commits a doc for its current behaviour.
- A small open-ended change adds §3 checkboxes and writes no proposal.
- A large change's plan is in docs/changes/<name>/plan.md and ends with the archive task.
- A small change's plan is in .claude/plans/ and its tasks edit the doc with the code.
```
