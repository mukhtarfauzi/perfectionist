---
change: v3-build
status: in-progress
approved-by: Mukhtar Fauzi in chat, 2026-12-08
features: [workflow, doc-contract]
---
# Build stage

## Why
perfectionist 0.2 designs a change (think) and writes its plan (plan), but the plan is still executed
by superpowers' `subagent-driven-development` or `executing-plans`. workflow.md §6 records that
hand-off as a deliberate, temporary exception until perfectionist's own build stage ships. Those
executors know nothing of the feature-doc rules: they do not check that a large change's tasks leave
`docs/features/` alone, that a small change's tasks correct the doc in the same commit as the code,
or that the archive describes the code as it finally turned out. Their decisions made on the user's
behalf ("rulings") are reported once and then lost, even when they constrain the feature.

This change adds `perfectionist-build`, the third stage. It keeps superpowers' proven execution
machinery, ported in full, and adds what perfectionist needs: doc rules in every task and review, the
archive run after the final review, and rulings that still constrain the feature written into its
§6. Plan then hands off to build instead of superpowers, which ends that exception. A later
pragmatist release can then deny `executing-plans` and `subagent-driven-development` in perfectionist
projects.

It is large: it touches two feature docs (workflow.md and doc-contract.md) and changes plan's
hand-off contract.

## Proposed changes
### workflow.md
- `paths:` CHANGED: adds `skills/perfectionist-build/**`.
- §1 CHANGED: build executes the plan; only finish comes later.
- §2 ADDED: **perfectionist-build**, with the same set-up gate as think and plan; its description
  scopes it to executing a plan in a perfectionist project, instead of `executing-plans` or
  `subagent-driven-development`.
- §2 ADDED: **build's input**, from files, never the conversation: large,
  `docs/changes/<name>/plan.md`, with the proposal `approved` or `in-progress` (a `draft` stops build
  and asks for approval; an approved proposal with no plan points to `perfectionist-plan`); small or
  direct, `.claude/plans/<name>.md`. The spec that rulings answer to is the proposal (large), the
  feature doc (small) or the request (direct). The project's CLAUDE.md or AGENTS.md is read too.
- §2 ADDED: **build's branch**: never the default branch without the user's consent. A large change
  is already on its branch `<name>`; for a small or direct change on the default branch, build asks
  whether to create a branch or stay.
- §2 ADDED: **two modes**: subagent (the default when the Agent tool is available) and inline (when
  it is not, or the user chooses it). Both use the same workspace, ledger and doc rules.
- §2 ADDED: **the workspace**, ``.perfectionist/build/<slug>/``, self-ignored by a `.gitignore` of
  `*`; `<slug>` is the change name for a large plan (every large plan is named `plan.md`) and the
  plan's file name for a small one. Its ledger ``progress.md`` names the plan on its first line;
  a task with a `Task N: complete` line is never run again, so build resumes after `/clear` or
  compaction. Task briefs, implementer reports and review packages live beside it.
- §2 ADDED: **the preflight scan** before Task 1: one row per pair of tasks that share a file or an
  interface and one row per task, written to the ledger; every conflict gets a ruling, recorded as
  `Ruling: <decision> — <why> — <what it costs if wrong>`.
- §2 ADDED: **when build stops**: only for an irreversible or destructive operation, a
  security-sensitive action, a side effect outside the branch that is normally asked about first
  (a push, a merge, a publish), or a plan so broken that every way forward is a guess. Anything else
  gets a ruling and build goes on.
- §2 ADDED: **the task loop** (subagent mode): a brief extracted per task; one fresh implementer
  per task, never in parallel, on a model chosen by the task's kind (mechanical, integration,
  design) and always named; its four report statuses (DONE, DONE_WITH_CONCERNS, NEEDS_CONTEXT,
  BLOCKED); a review package from the BASE recorded before dispatch; a task review on spec, quality
  and docs; the fix loop of at most five rounds (1–3 resume the implementer, 4–5 a fresh implementer
  one model tier up), each ending in a re-review scoped to the fix diff; the controller never fixes
  code itself; at the cap the controller adjudicates the open findings (parked with a ruling, or the
  smallest change a later task needs); Minor findings are deferred to the ledger.
- §2 ADDED: **doc rules in tasks and reviews**: a large change's tasks never touch `docs/features/`;
  a small change's task corrects every doc statement its code makes untrue in the same commit,
  absorbs its §3 item with citations, and leaves the check at exit 0. The task reviewer checks the
  same on its docs axis.
- §2 ADDED: **inline mode**: the same brief, ledger and doc rules; each task's steps run in the
  session, tests run and commits are made as the plan says, and a self-check against the task
  reviewer's rubric replaces the subagent review, recorded in the ledger.
- §2 ADDED: **the final review** of the whole branch (merge-base to HEAD), on the most capable model,
  given the ledger's deferred and parked lines to triage; findings go to one fix subagent, one
  scoped re-review follows, residual findings get rulings, and there is no second fix wave.
- §2 ADDED: **the archive after the final review** (large): build holds the plan's Archive task until
  the final review and its fixes are done, so the docs describe the final code. Rulings that still
  constrain the feature are written into its §6; the archive diff is reviewed on the docs axis only,
  the check must exit 0, and the commit is `docs: archive <name>`. The ledger then records
  `Archive: complete`, and a resumed build does not look for the deleted `plan.md`.
- §2 ADDED: **the end of build**: the project's full test suite and the check run at HEAD; the last
  message lists "Rulings I made", every `Ruling:` line in the ledger in order with its cost if wrong,
  plus the test and check results; then this plan's workspace is deleted, and no other.
- §2 ADDED: **build's hand-off**: if the user asked to go on to a merge or PR, build invokes
  superpowers' `finishing-a-development-branch`; otherwise it ends by naming that skill as the next
  step, and `perfectionist-finish` as its coming replacement. Build itself never pushes, merges or
  opens a PR.
- §2 CHANGED: **plan's hand-off**: plan invokes `perfectionist-build` only when the user asked for
  the work to go on past the plan; otherwise it ends by naming `perfectionist-build` as the next
  step. It no longer offers a mode (build chooses) and no longer executes the plan itself when no
  executor is available (build's inline mode covers that). For a large change the proposal is still
  set to `in-progress` and committed with the plan.
- §2 CHANGED: the evals list adds `build-draft-stops`, `build-no-plan`, `build-resume` and
  `build-large-docs`.
- §3 REMOVED: "perfectionist-build (sub-project 4)".
- §6 CHANGED: "Plan's hand-off": to `perfectionist-build`, under think's scope rule; the temporary
  exception for superpowers' executors ends.
- §6 ADDED: "Shape of build": one skill with two modes, because pragmatist's guard maps both
  superpowers executors to one replacement and plan has one hand-off target.
- §6 ADDED: "Port depth": superpowers' subagent-driven machinery ported in full (ledger, three
  scripts, five-round fix loop with model escalation, final review), rewritten as standard-library
  Python, with superpowers' MIT notice kept in the skill directory, because the machinery is proven
  and `npx skills` copies a skill's directory as it is.
- §6 ADDED: "Build workspace": ``.perfectionist/build/<slug>/``, self-ignored, because it touches no
  tracked file, needs no line from setup, and stays out of `.claude/`, where a subagent's write can
  prompt for permission.
- §6 ADDED: "Archive timing": after the final review and its fixes, because fixes change the code the
  docs must describe.
- §6 ADDED: "Build's hand-off": to superpowers' `finishing-a-development-branch` only when the user
  asked to go on, otherwise named as the next step; a deliberate, temporary exception until
  `perfectionist-finish` ships.
- §7 CHANGED: question 1 also covers `executing-plans` and `subagent-driven-development`, which can run
  before build without pragmatist; a perfectionist hook of its own stays undecided.
- §7 CHANGED: question 2 also covers build: subagent mode, per-task commits and the archive cannot run
  in the eval sandbox (no `git commit`, no Agent tool), so they are checked by hand.
- §8 ADDED: a `draft` proposal makes build stop and ask for approval, with no code written (eval
  `build-draft-stops`).
- §8 ADDED: an approved proposal with no `plan.md` makes build name `perfectionist-plan` and write no
  code (eval `build-no-plan`).
- §8 ADDED: a ledger whose first line names the plan and that records `Task 1: complete` makes build
  resume at Task 2 without redoing Task 1 (eval `build-resume`).
- §8 ADDED: in inline mode, a large change's task leaves `docs/features/` unchanged (eval
  `build-large-docs`).
- §8 ADDED: subagent mode, the fix loop, the archive after the final review and the "Rulings I made"
  report are checked by hand with `git log` and the ledger after a real run.

### doc-contract.md
- §2 CHANGED: the core skill routes plan execution to `perfectionist-build`, beside think and plan.
- §2 CHANGED: setup's CLAUDE.md block also says plans are executed with `perfectionist-build`.
- §2 CHANGED: Tests: unit tests for build's three scripts, and four more live scenarios in `evals/`.
- §2 CHANGED: With pragmatist: the pragmatist release after perfectionist 0.3.0 adds
  `executing-plans` and `subagent-driven-development` to the deny list, both mapped to
  `perfectionist-build`.
- §6 CHANGED: "Superpowers enforcement": build ships in 0.3, replacing `executing-plans` and
  `subagent-driven-development`; the pragmatist release after it denies them.

## Approach
- **Files.** ``skills/perfectionist-build/SKILL.md``; four prompts in
  ``skills/perfectionist-build/references/`` (``implementer-prompt.md``,
  ``task-reviewer-prompt.md``, ``re-review-prompt.md``, ``final-reviewer-prompt.md``); three scripts
  in ``skills/perfectionist-build/scripts/`` (``workspace.py``, ``task_brief.py``,
  ``review_package.py``); superpowers' MIT notice (Copyright (c) 2025 Jesse Vincent) in
  ``skills/perfectionist-build/LICENSE-superpowers``.
- **Port, not a fork.** The text and scripts are written for perfectionist from superpowers'
  `subagent-driven-development` and `executing-plans` (obra/superpowers, MIT). Superpowers' own skill
  files are not edited. The final reviewer prompt is our own, since superpowers borrows it from
  `requesting-code-review`.
- **Scripts.** Python 3.9+, standard library only, like `check.py`:
  - ``workspace.py PLAN`` prints and creates the plan's workspace, writing its `.gitignore`.
  - ``task_brief.py PLAN N [OUT]`` writes Task N's text, ignoring headings inside fences; exit 3 when
    the task is not found.
  - ``review_package.py PLAN BASE HEAD [OUT]`` writes the commits, stat and `-U10` diff of
    BASE..HEAD, named per range.
  Exit 2 on usage errors and bad revisions. Each gets unit tests in `tests/`.
- **Doc axis.** The implementer and task-reviewer prompts carry the doc rules for the plan's size,
  read from the plan's Source line (a proposal means large).
- **Plan.** `skills/perfectionist-plan/SKILL.md` §7 is rewritten as in Proposed changes.
- **Routing.** The core skill's routing paragraph, setup's CLAUDE.md block, this repository's
  `CLAUDE.md` and `README.md` name `perfectionist-build`.
- **Tests and evals.** `tests/test_skills.py` adds `perfectionist-build` to EXPECTED, so its
  description must scope it to the `perfectionist:` key and end with the standard sentence. Four eval
  cases as in §8, with negative `tool_used` graders carrying both `min: 0` and `max: 0`.
- **Release.** `plugin.json` 0.3.0. pragmatist's `REPLACED_SKILLS` gains
  `executing-plans → perfectionist-build` and `subagent-driven-development → perfectionist-build` in
  a pragmatist release made after perfectionist 0.3.0, so the guard never denies a skill whose
  replacement is not installed.

## Open questions
Eval results (0.3.0, user's normal config; each run used `--runs 1` and failing cases were rerun once):
- build-draft-stops: 1.00 (3/3). First run scored 0.67 because the grader's `(?i)` inline flag is not valid in JavaScript regex; the pattern is now `[Aa][Pp][Pp][Rr][Oo][Vv]`.
- build-no-plan: 1.00 (4/4).
- build-large-docs: 1.00 (4/4) on the second run; the first run scored 0.75 (`code-written` failed: `src/receipt.py` not written, 21 s, 6 turns). Its transcript was not kept; the cause is probably git failing in the eval sandbox (Xcode shim cannot write its cache), as seen in the second run's transcript, where the code was written and the run stopped at the commit (open question 2 of workflow.md). Passed 1 of 2 runs, so treat as flaky.
- build-resume: 1.00 (4/4). The transcript shows tool input serialized with a `file_path` key, so the path graders match.

## Out of scope
- The pragmatist change (another repository, released after this one).
- A perfectionist hook against superpowers' skills (workflow.md §7.1).
- `perfectionist-finish` (sub-project 5).
- Updating the CLAUDE.md block of projects already set up; the new line reaches projects set up from
  now on.
- Any change to `check.py`.
