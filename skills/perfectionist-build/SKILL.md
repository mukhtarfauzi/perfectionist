---
name: perfectionist-build
description: Execute an implementation plan task by task, in repositories set up with perfectionist (docs/features/README.md has a `perfectionist:` key), from a large change's docs/changes/<name>/plan.md or a small change's .claude/plans/<name>.md, with a review after each task and the feature docs kept true. Use there instead of executing-plans or subagent-driven-development. Does not apply in any other repository.
---

# perfectionist-build

Executes a plan written by `perfectionist-plan`, one task at a time, each one reviewed, keeping the
feature docs true as it goes. Follow the `perfectionist` skill throughout.

The process, prompts and scripts are ported from superpowers' `subagent-driven-development` and
`executing-plans` (MIT; see [LICENSE-superpowers](LICENSE-superpowers)). Paths below such as
`scripts/workspace.py` and `references/implementer-prompt.md` are relative to this skill's
directory; run the scripts with `python3` from the repository root.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md`. If there is no file or no `perfectionist:` key:
when the user typed this skill, say the project is not set up and point to `/perfectionist-setup`;
otherwise stop, this skill does not apply.

## 2. Read the files, never the conversation

First: if `.perfectionist/build/<slug>/progress.md` records `Archive: complete`, the archive deleted
the plan on purpose; go to §13. `<slug>` is the change name the user gave or, for a large change,
the current branch name, which equals the change name.

Find the plan: the path the user gave; otherwise the change on the current branch
(`docs/changes/<name>/plan.md`) or a plan in `.claude/plans/`. If more than one fits, ask which.

- **Large:** the plan's `**Source:**` line names `docs/changes/<name>/proposal.md`. Read the
  proposal. If its status is `draft`, stop and ask for approval (the `perfectionist` skill's
  approval rule) and write no code. If it is `approved` or `in-progress` but `plan.md` does not
  exist, say so, name `perfectionist-plan` as the step that comes first, and stop; never write the
  plan yourself.
- **Small:** the Source names a feature doc's §3; the plan is `.claude/plans/<name>.md`.
- **Direct:** the Source is the request itself; the plan is `.claude/plans/<name>.md`.
- **The spec** your rulings answer to: the proposal (large), the feature doc (small) or the request
  as the Source quotes it (direct). Read it.
- The project's `CLAUDE.md` or `AGENTS.md`.

Read the plan once and note its Global Constraints. Never make a subagent read the whole plan.

## 3. Branch

Never build on the default branch without the user's consent. A large change has its branch
`<name>` from think: if you are on the default branch, ask to switch to it. For a small or direct
change on the default branch, ask whether to create a branch `<name>` or build on the default
branch. Build never pushes, merges or opens a pull request.

## 4. Mode

- **Subagent** (§9), the default when you can dispatch subagents with the Agent tool: a fresh
  implementer per task and a review after each.
- **Inline** (§10), when you cannot dispatch subagents or the user asks for it: the tasks run in
  this session with the same ledger and the same review rubric.

Do not ask which mode unless the user raised it.

## 5. Workspace and ledger

Run `python3 scripts/workspace.py <plan>`. It prints the plan's workspace,
`.perfectionist/build/<slug>/` (the change name for a large plan, the plan's file name for a small
one), ignored by git. Task briefs, implementer reports, review packages and the ledger live there.
Another plan's directory is never yours to read or write.

The ledger is `<workspace>/progress.md`:
- If its first line names this plan, resume from it: a task with a `Task N: complete` line is done
  and never run again; a task whose last line is a fix round resumes at the next round;
  `Final review: complete` skips §11; `Archive: complete` goes to §13.
- If its first line names a different plan, stop and ask the user: two plans share a name.
- Otherwise create it with these two lines:
  `# perfectionist-build ledger — plan: <plan path>`
  `Mode: subagent` or `Mode: inline`

Every other line takes one of these forms, so a resumed build can read it:

| Line | When |
|---|---|
| `Preflight: <table row>` | §6, one per row |
| `Ruling: <decision> — <why> — <what it costs if wrong>` | any decision taken on the user's behalf |
| `Task N: base <sha>` | before Task N starts |
| `Task N: minor (deferred): <one-liner>` | a Minor finding |
| `Task N: fix round R/5 (<X> addressed, <Y> open — <one-liners>; commits <a7>..<b7>)` | after each fix round |
| `Task N: parked — <finding> — Ruling: <why the code stands> — <what it costs if wrong>` | §9, the breaker; §10 |
| `Task N: complete (commits <a7>..<b7>, review clean)` or `(… , <K> parked)` | the task is done, subagent mode |
| `Task N: complete (commits <a7>..<b7>, self-check clean)` or `(… , <K> parked)` | the task is done, inline mode |
| `Final review: parked — <finding> — Ruling: <why> — <what it costs if wrong>` | §11, a residual finding |
| `Final review: complete (<K> findings fixed, <P> parked)` | §11 is done |
| `Archive: complete (commit <a7>)` | §12 is done |

After compaction, trust the ledger and `git log` over your memory: controllers that lost their place
have re-run whole sequences of finished tasks. `git clean -fdx` deletes the workspace; if that
happens, recover from `git log`.

## 6. Preflight

Before Task 1, scan the plan once for conflicts and write what you checked to the ledger as a
table: one row for every pair of tasks that share a file or an interface (the two tasks, what one
produces against what the other consumes, what you found), and one row for every task (whether its
tests match its code, and the files it creates match the files it later touches). Also look for
anything the plan mandates that the task reviewer's rubric calls a defect. "The scan is clean"
without the rows is not a scan. Rule on every finding before Task 1, against the spec, and record
each ruling.

For a large change the plan's last task, **Archive <name>**, is held back until §12, after the final
review, whatever its position.

## 7. Rulings, not stalls

Execute every task without pausing to check in; progress summaries and "should I continue?" waste
the user's time. Conflicts, ambiguities and plan defects get a ruling: the spec is the binding
authority, the plan is its argument, and your judgment settles what neither answers. Record each as
`Ruling: <decision> — <why> — <what it costs if wrong>` and go on.

Only four things stop you, and for those you stop and ask:
1. an irreversible or destructive operation;
2. a security-sensitive action;
3. a side effect outside the branch that is normally asked about first: a push, a merge, a publish;
4. a plan so broken that every way forward is a guess.

## 8. Feature docs

The plan's Source decides the rule, and every implementer, reviewer and re-reviewer prompt carries
it as `[DOC_RULE]`, copied verbatim from here:

- **Large:** "This is a large change. No task touches any file under docs/features/. The archive,
  run after the final review, writes the feature docs from the code as it turned out."
- **Small or direct:** "This is a small change. A task whose code makes a statement in a
  docs/features/ doc untrue, or makes a §3 item true, edits that doc in the same commit: the §3
  item is removed and its behaviour written into §2, §4, §5 or §8 with citations, its reason into
  §6 if it still constrains anything, and the doc's status set to done when §3 is empty. Before
  committing, run the perfectionist check with --fix-index; it must exit 0."

The check is `python3 <perfectionist-check directory>/scripts/check.py --root . --fix-index`; the
perfectionist-check skill directory is the sibling of this one.

## 9. Subagent mode

### Model selection

Use the least powerful model that can do each role well, and always name the model in the
dispatch: an omitted model inherits the session's, usually the most expensive.
- Implementer, task whose brief holds the complete code (transcription plus tests): the cheapest
  tier. One or two files with a complete spec: cheap. Several files with integration concerns:
  standard. Design judgment or broad codebase understanding: the most capable.
- Reviewers: scale to the diff's size and risk, with a mid tier as the floor. Scoped re-reviews of
  small fix diffs: cheap to mid. The final review: the most capable.
- Fix rounds 4 and 5: at least one tier above the implementer that got stuck.
Cheap models often take two or three times the turns on multi-step work; turn count costs more
than token price.

### Dispatch the implementer

1. Record BASE: `git rev-parse HEAD`, ledgered as `Task N: base <sha>`.
2. Run `python3 scripts/task_brief.py <plan> N`; it writes `<workspace>/task-N-brief.md`.
3. Fill `references/implementer-prompt.md`: the brief path, the context the brief cannot know (one
   line on where the task fits, interfaces from earlier tasks, your resolution of any ambiguity, a
   pointer to any parked finding in the same area), `[GLOBAL_CONSTRAINTS]` (the plan's Global
   Constraints section, verbatim), `[DOC_RULE]` from §8, `[DIRECTORY]` (the repository root), and
   the report file `<workspace>/task-N-report.md`. Exact values appear only in the brief and the
   Global Constraints. Never paste earlier tasks' history into a dispatch.
4. Dispatch it, and record the implementer's agent identity: fix rounds 1–3 resume that agent.

Never dispatch two implementers at once. Several small tasks of the same shape (the same one-line
change across files) may go to one implementer as one brief listing every file, reviewed as one
diff.

While subagents run, keep doing local work (ledger, packages, reports). When idle, wait in bounded
stretches of five to ten minutes and post one line of status between them; never poll in short
loops.

### Handle the report

- **DONE:** go to the task review.
- **DONE_WITH_CONCERNS:** read the concerns. Correctness or scope concerns are settled before the
  review; observations are noted and the review goes ahead.
- **NEEDS_CONTEXT:** give the missing context and re-dispatch.
- **BLOCKED:** change something: more context with the same model, a more capable model, a smaller
  piece of the task, or, if the plan is wrong, a ruling carried in the re-dispatch. Never re-send the
  same dispatch unchanged.

Answer an implementer's questions fully before it starts.

### Review the task

1. Run `python3 scripts/review_package.py <plan> <BASE> HEAD`, with the BASE recorded before
   dispatch, never `HEAD~1`. It prints the package's path; the package never enters your context.
2. Fill `references/task-reviewer-prompt.md` with the brief, the report file, the package, BASE and
   HEAD, `[DOC_RULE]`, and `[GLOBAL_CONSTRAINTS]` (the ones that bind the task, copied verbatim).
3. Do not pre-judge: never tell a reviewer to ignore or downgrade a finding, and never ask it to
   re-run tests the implementer already ran.

A review needs all three verdicts: spec, quality and docs. Resolve each ⚠️ item yourself before
completing the task; a real gap enters the fix loop.

### The fix loop

It starts when the review reports a spec ❌, a docs ❌, any Critical or Important finding, or a ⚠️
you confirmed as a gap.
- Minor findings never enter it: ledger them as `Task N: minor (deferred): …` for the final review.
- A finding labelled plan-mandated, or one that conflicts with the plan's text, is yours to rule on
  against the spec. Ledger the ruling before acting on it.

Everything else is fixed in rounds, at most five per task. A round is one fix dispatch and one
scoped re-review.
- **Rounds 1–3:** resume the original implementer with the open findings verbatim. If it cannot be
  resumed, dispatch a fresh one with the brief, the report file, the findings and
  `[GLOBAL_CONSTRAINTS]`.
- **Rounds 4–5:** dispatch a fresh implementer one model tier up, with the brief, the report file,
  the findings, `[GLOBAL_CONSTRAINTS]` and: "A prior implementer attempted this task <R-1> times;
  you own it now. Read the report file for what was tried."
- **Every round:** the implementer fixes, re-runs the covering tests and appends a fix report.
  Check the report names the tests, the command and the output, then run
  `python3 scripts/review_package.py <plan> <FIX_BASE> HEAD` (FIX_BASE is the head the previous
  review saw) and dispatch `references/re-review-prompt.md`: `[MODEL]`, `[BRIEF_FILE]`,
  `[GLOBAL_CONSTRAINTS]`, `[DOC_RULE]`, `[FINDINGS]`, `[REPORT_FILE]`, `[FIX_BASE_SHA]`, `[HEAD_SHA]`
  and `[DIFF_FILE]`. New Critical or Important breakage in
  the fix diff joins the open findings; out-of-scope observations become deferred minors. Ledger
  the round.

Never fix code yourself in this session: your fixes skip review and fill your context.

**The breaker.** If findings are still open after round 5, stop dispatching and adjudicate each:
- the reviewer is wrong or the point is contestable: park it with a ruling and its cost if wrong;
- real, but nothing later builds on it: park it with a ruling that says so and its cost if wrong;
- real and load-bearing (a later task builds on it, or it shows a plan defect): rule on the
  smallest change that unblocks the later work, ledger it, and carry it into the next dispatch.
Adjudicate only at the cap. Every adjudication is a ledger line, `Task N: parked — …` in the form of §5; a silent discard is
forbidden.

### Complete the task

When the review is clean, or every open finding is parked at the cap, ledger
`Task N: complete (commits <a7>..<b7>, review clean)` or `(…, <K> parked)` and go to the next task.
Never move on with an open Critical or Important finding that is neither fixed nor parked.

## 10. Inline mode

The same ledger, briefs, `[DOC_RULE]` and four stops; you are the implementer.

For each task:
1. Ledger `Task N: base <sha>` and run `python3 scripts/task_brief.py <plan> N`; read the brief.
2. Follow its steps exactly: write the test, see it fail as stated, implement, run the tests, run
   the check for a small or direct change, commit as written.
3. Review your own diff: run `python3 scripts/review_package.py <plan> <BASE> HEAD`, read the
   package, and judge it by the three parts of `references/task-reviewer-prompt.md`. Fix what it
   finds, at most five rounds, each ledgered as a fix round; Minor findings are deferred. A finding
   still open after round 5 is adjudicated as in §9's breaker and ledgered as `Task N: parked — …`.
4. Ledger `Task N: complete (commits <a7>..<b7>, self-check clean)` or `(…, <K> parked)`.

## 11. Final review

When every task except a large change's Archive is complete:
1. Run `python3 scripts/review_package.py <plan> <MERGE_BASE> HEAD`, where MERGE_BASE is
   `git merge-base <default branch> HEAD`.
2. Fill `references/final-reviewer-prompt.md` with the spec, the plan, the ledger, the package,
   `[DOC_RULE]` and `[GLOBAL_CONSTRAINTS]`, and dispatch it on the most capable model. In inline
   mode, do this review yourself by the same rubric.
3. If it returns findings, save its report as `<workspace>/final-review.md` and dispatch one fix
   implementer with the complete list (never one per finding): the implementer prompt with
   `[BRIEF_FILE]` set to that report file and `[GLOBAL_CONSTRAINTS]` filled. Then one scoped
   re-review of the fix range with `references/re-review-prompt.md`, its `[BRIEF_FILE]` likewise the
   final review's report file.
   Residual findings are adjudicated as in the breaker and ledgered as `Final review: parked — …`.
   There is no second fix wave; residual load-bearing findings go into the final report.
4. Ledger `Final review: complete (<K> findings fixed, <P> parked)`.

## 12. Archive (large change only)

Run the plan's held **Archive <name>** task now, so the docs describe the code after the final
review's fixes:
1. Ledger `Task N: base <sha>`, write its brief with `scripts/task_brief.py`, and dispatch it with
   the implementer prompt with `[GLOBAL_CONSTRAINTS]` filled (in inline mode, do it yourself). Its
   `[DOC_RULE]` is replaced by: "This
   is the archive. Follow the perfectionist skill's archive procedure as the code actually turned
   out. Write into each affected doc's §6 every ruling from the ledger list below that still
   constrains the feature, with its reason." followed by every line of the ledger containing `Ruling:`.
2. Review it on the feature-docs axis only: the task-reviewer prompt with `[DOC_RULE]` set to "This
   is the archive, the one task that edits docs/features/: Part 3's large-change prohibition does
   not apply to it. Judge Part 3 only and give the spec and quality verdicts as n/a (archive):
   every statement the archive wrote cites code that exists and says what that code does; the
   proposal's Proposed changes are all applied or their absence explained; each affected doc has
   its History line; docs/changes/<name>/ is deleted." The check must exit 0. The fix loop applies
   as in §9, and every fix round and re-review of the archive carries the archive's `[DOC_RULE]`
   from steps 1 and 2, never §8's large-change rule.
3. The commit is `docs: archive <name>`. Ledger `Archive: complete (commit <a7>)`. From here the
   plan file is gone; a resumed build reads only the ledger.

## 13. Finish

1. Run the project's full test suite and the perfectionist check at HEAD.
2. Your last message lists **Rulings I made**: every line in the ledger containing `Ruling:`, in the
   order made, each with what it costs if wrong. The list is exhaustive; it is the only place those decisions
   reach the user. Add the test and check results and any residual findings.
3. Delete this plan's workspace, `<workspace>` from §5, and no other.

## 14. Hand off

If the user asked for the work to go on to a merge or a pull request, invoke superpowers'
`finishing-a-development-branch`. Otherwise end your reply by naming it as the next step, and
`perfectionist-finish` as the stage that will replace it. Handing off to another plugin here is
temporary, until perfectionist's finish stage ships. The user's scope wins over this workflow.
