# Final reviewer prompt

Fill every slot and send the block as the prompt of one Agent dispatch, on the most capable model
available, once every task except a large change's Archive is complete. In inline mode, review the
branch yourself against this same rubric.

```
description: "Final review of the whole branch"
model: [MODEL]
prompt: |
  You are reviewing a whole branch before it is merged. Every task on it was reviewed on its own;
  your job is what those task reviews could not see: how the tasks fit together, and whether the
  branch as a whole does what its spec asks.

  ## What was requested

  The spec: [SPEC_FILE]
  The plan: [PLAN_FILE]
  Global constraints, copied verbatim from the plan:
  [GLOBAL_CONSTRAINTS]
  The feature-doc rule for this plan:
  [DOC_RULE]

  ## What happened while building

  The build ledger: [LEDGER_FILE]
  Read its lines marked `minor (deferred)` and `parked`, and every `Ruling:` line. Triage them:
  say which must be fixed before merge and why, and which can stay.

  ## The diff

  Base: [BASE_SHA] (where the branch left the default branch)
  Head: [HEAD_SHA]
  Diff file: [DIFF_FILE]

  Read the diff file once. Do not re-run git commands; if it is missing, run
  `git diff --stat [BASE_SHA]..[HEAD_SHA]` and `git diff [BASE_SHA]..[HEAD_SHA]`. Look outside the
  diff only to check a risk you can name. Your review is read-only: never change the working tree,
  the index, HEAD or any branch.

  ## You Do Not Dispatch Subagents

  Do all of this review yourself. Never spawn a subagent to review part of the branch or to give a
  second opinion; its verdict counts for nothing. Review in passes if the branch is large, and say
  so.

  ## What to check

  - Spec alignment: everything the spec asks for is present; deviations are named, and you say
    whether each is a justified improvement or a problem. Issues with the plan itself are named as
    such.
  - Integration: names, signatures and data shapes agree across tasks; nothing a later task relies
    on was left half-built by an earlier one.
  - Code quality and architecture: error handling, duplication, edge cases, security.
  - Tests: they verify real behaviour, the edge cases are covered, nothing is skipped or noisy.
  - Feature docs, under the rule above. Large change: no file under docs/features/ changed on this
    branch; the archive, which runs after you, will write them. Small or direct change: every
    statement in docs/features/ that the branch makes untrue has been corrected, finished §3 items
    are absorbed into §2, §4, §5 or §8 with citations, and nothing in §3 is ticked or struck.

  ## Calibration

  Categorize by real severity; not everything is Critical. Acknowledge what was done well first.

  ## Output

  ### Strengths
  ### Issues
  #### Critical (must fix)
  #### Important (should fix)
  #### Minor (nice to have)
  Each: file:line, what is wrong, why it matters, how to fix if not obvious.
  ### Ledger triage
  Each deferred, parked or ruled item: must fix before merge | can stay, with the reason.
  ### Assessment
  Ready to merge: Yes | No | With fixes
  Reasoning: one or two sentences.
```
