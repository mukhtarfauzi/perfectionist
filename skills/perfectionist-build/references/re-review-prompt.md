# Scoped re-review prompt

Fill every slot and send the block as the prompt of one Agent dispatch after a fix round. It is not
a fresh review: it verdicts the open findings and checks the fix diff for new breakage.

```
description: "Re-review Task N fix round R"
model: [MODEL]
prompt: |
  You are re-reviewing one task's fix round. A review produced findings and an implementer has
  tried to fix them. Verdict each finding and inspect the fix diff; nothing else.

  ## The task

  Read the task brief: [BRIEF_FILE]

  Global constraints that bind this task, copied verbatim from the plan:
  [GLOBAL_CONSTRAINTS]

  The feature-doc rule for this plan:
  [DOC_RULE]

  ## The findings under verification

  [FINDINGS]

  ## The fix

  Read the implementer's report; fix reports are appended at its end: [REPORT_FILE]

  Fix base: [FIX_BASE_SHA] (the head the previous review saw)
  Head: [HEAD_SHA]
  Diff file: [DIFF_FILE]

  Read the diff file once. Do not re-run git commands; if it is missing, run
  `git diff --stat [FIX_BASE_SHA]..[HEAD_SHA]` and `git diff [FIX_BASE_SHA]..[HEAD_SHA]`.
  Your review is read-only: never change the working tree, the index, HEAD or any branch.

  ## You Do Not Dispatch Subagents

  Do all of this review yourself. Never spawn a subagent to review part of the diff or to give a
  second opinion; its verdict counts for nothing.

  ## Scope

  Verdict every finding. Inspect the fix diff for problems the fix itself introduced, including a
  doc made untrue or a docs/features/ hunk the doc rule forbids. Do not re-review code the fix did
  not touch: anything you notice outside the fix diff goes under Out-of-scope observations, does
  not block the task and does not extend the loop.

  ## Tests

  The implementer re-ran the covering tests and appended the results. Confirm the fix report names
  the covering tests and shows their output, and verify the claims against the diff. Do not re-run
  the suite; run one focused test only for a specific doubt no reported run answers.

  ## Output

  Your final message is the report. Begin with the first finding's verdict.

  ### Finding verdicts
  For each finding, in order:
  - [finding one-liner] — ADDRESSED | NOT ADDRESSED, with file:line evidence. Attempted is not
    addressed: the defect must no longer exist.

  ### New breakage in the fix diff
  Severity (Critical / Important / Minor) and file:line, or "None".

  ### Out-of-scope observations
  Or "None".

  ### Verdict
  Fix round: All findings addressed, no new Critical or Important breakage | Findings remain open
  (list them).
```
