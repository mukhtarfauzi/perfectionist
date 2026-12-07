---
feature: Workflow stages
status: in-progress
paths:
  - skills/perfectionist-think/**
  - skills/perfectionist-plan/**
---
# Workflow stages

## 1. What it is
The stages that take a feature from idea to merged code while writing into the living docs: think designs a change against the feature docs, plan turns it into tasks. Build and finish come later.

## 2. What exists
- **perfectionist-think**, `skills/perfectionist-think/SKILL.md`, applies only where `docs/features/README.md` has a `perfectionist:` key, and its description scopes it to open-ended work instead of `brainstorming`: a new feature whose shape is undecided, or a change with several plausible designs. Bug fixes, refactors and specific requests do not use it. When the user types it in a project that is not set up it says so and points to `/perfectionist-setup`; otherwise it stops (`skills/perfectionist-think/SKILL.md#Check`).
- **Grounding.** Think reads the index, finds the affected features by name and by `paths:` globs, reads each affected doc whole, and tells the user what exists (§2), which decisions (§6) constrain the work and which open questions (§7) it may answer. A design that contradicts a §6 decision says so; it is never reversed silently (`skills/perfectionist-think/SKILL.md#Ground`).
- **A feature with no doc** is documented first: its current behaviour from the code, every claim cited, the check at exit 0, committed on its own as `docs: document <feature> as it is`, and only then designed against (`skills/perfectionist-think/SKILL.md#Ground`).
- **Large or small.** Think states which, with the reason, by the core skill's four criteria, and the user can override (`skills/perfectionist-think/SKILL.md#Large`).
- **The discussion** asks one question per message, proposes two or three approaches with a recommendation first, and presents the design in sections phrased as changes to feature-doc sections (`skills/perfectionist-think/SKILL.md#Discuss`).
- **Think's output.** Large: `docs/changes/<name>/proposal.md` from the proposal template with `status: draft`, committed as `docs: propose <name>` on its branch `<name>` (created first when on the default branch), then the user's approval recorded under the core skill's approval rule (`skills/perfectionist/SKILL.md#approval`) and committed as `docs: approve <name>`. Small: new work as §3 checkboxes and decisions in §6 of the feature doc, committed as `docs: plan <what> in <feature>`, with no proposal; a doc whose status is `done` is set back to `in-progress` because §3 must be empty when done (`skills/perfectionist-think/SKILL.md#Write`, `skills/perfectionist-think/SKILL.md#done`).
- **Think's commits** are docs only. When a commit is due on the default branch, a large change first creates its branch `<name>`; any other commit asks the user whether to commit on the default branch or on a new branch (`skills/perfectionist-think/SKILL.md#Commits`).
- **Think's hand-off.** Once the proposal is approved or the small change's doc edit is committed, think invokes `perfectionist-plan` if the user asked for the work to go on past the design. Otherwise, and whenever it stops earlier (a proposal waiting for approval, a commit waiting for the user's answer), it ends by saying what is left and naming `perfectionist-plan` as the step that follows; the user's scope wins over the workflow (`skills/perfectionist-think/SKILL.md#Hand`).
- **perfectionist-plan**, `skills/perfectionist-plan/SKILL.md`, has the same set-up gate and reads files only, never the conversation: for a large change the proposal, which must be `approved` or `in-progress` or the plan stops and asks for approval, plus every feature doc it names; for a small one the feature doc and its unchecked §3 items; for a direct request (a bug fix, a refactor, a request already exact, with no design stage) the request itself, planned as a small change whose tasks edit any feature doc the code makes untrue (`skills/perfectionist-plan/SKILL.md#Direct`); in all three the project's CLAUDE.md or AGENTS.md and the code to be touched (`skills/perfectionist-plan/SKILL.md#Read`).
- **Where the plan goes.** Large: `docs/changes/<name>/plan.md`, committed as `docs: plan <name>`. Small or direct: `.claude/plans/<name>.md`, which is gitignored and not committed, and so is a direct request's plan. An existing plan file is revised in place, never duplicated (`skills/perfectionist-plan/SKILL.md#Where`, `skills/perfectionist-plan/SKILL.md#revise`).
- **The plan's form** is a header, Global Constraints copied verbatim from the proposal's Approach, the docs' §4 and the project's rules, a file structure, then small test-first tasks with complete code and no placeholders (`skills/perfectionist-plan/SKILL.md#plan`).
- **Docs in the plan.** Small: a task whose code makes a doc statement true or false edits that doc in the same commit, absorbing the §3 item. Large: no task edits a feature doc, and the last task is always the archive procedure, ending with the check at exit 0 and `docs: archive <name>` (`skills/perfectionist-plan/SKILL.md#Documentation`).
- **Plan's hand-off.** For a large change the proposal is set to `in-progress` and committed with the plan. Plan then offers superpowers' `subagent-driven-development` (recommended) or `executing-plans` and invokes the choice; with neither available it executes the tasks itself. Handing off to another plugin is temporary, until perfectionist's own build stage ships (`skills/perfectionist-plan/SKILL.md#Hand`).
- **Evals,** run by hand: `think-grounded`, `think-draft-only`, `think-missing-doc`, `think-small`, `plan-large` and `plan-small` in `evals/`.

## 3. What is missing
- [ ] perfectionist-build (sub-project 4).
- [ ] perfectionist-finish (sub-project 5).

## 6. Decisions

| Decision | Choice | Why |
|---|---|---|
| Release order | think and plan ship together | once pragmatist's guard denies `brainstorming` there must be no gap between an approved design and its plan |
| When think runs | only for open-ended work; size decides only its output | bug fixes, refactors and specific requests need no design discussion, and a rule that runs on every change gets skipped |
| A feature with no doc | documented as it is, in its own commit, before the design | the design then has a §2 and §6 to start from, and the doc's first commit records behaviour, not intent |
| Shape of the skills | skills of our own in superpowers' proven shape, not a wrapper or fork | the process works; what changes is what they read (the feature docs) and where they write |
| Plan's hand-off | to superpowers' executors until build ships | a plan with no executor stops the workflow; this is a deliberate, temporary exception to handing off only inside this suite |
| Plan takes a direct request | plan also plans a specific request with no design stage | pragmatist denies `writing-plans` in these projects and nothing else would plan a bug fix or refactor |
| Approval | the owner's yes in chat, recorded as `approved-by` | writing the status by hand was friction with no safety gain when the approver is in the chat |
| Think's hand-off | invoke plan only when the user asked to go on past the design; otherwise name it as the next step | in the `claude -p` runs the agent read the hand-off and stopped on purpose: the large run because the user asked for "the design and write-up only", the small run because it would not commit unasked, which the commit rule now also requires on the default branch. A skill that overrides the user's scope gets ignored; naming the step keeps the workflow findable |

## 7. Open questions
1. Without pragmatist, `brainstorming` can fire before think: with superpowers loaded, a think-grounded run invoked `brainstorming` first and only switched to think after reading the docs. Whether perfectionist needs its own hook, or the setup CLAUDE.md line is enough (it was absent in the fixture), is undecided. The `claude -p` runs also loaded the owner's global CLAUDE.md, which names when brainstorming applies, so the run is not clean evidence about think's description alone.
2. Evals that need `git commit` cannot pass in the `claude plugin eval` sandbox (git fails with an xcrun cache "Operation not permitted"), so `think-missing-doc`'s `doc-committed-first` grader fails there regardless of behaviour, so that case's expected sandbox score is 0.67.
3. The `npx skills` path (other agents) is untested.

## 8. Acceptance criteria
- Asking for an open-ended change to a documented feature produces a proposal whose Proposed changes name sections of that feature's doc (eval `think-grounded`).
- Asking for one on an undocumented feature writes a doc for its current behaviour, citing the code, before any design (eval `think-missing-doc`). That the doc is committed first is not checkable in the eval sandbox (open question 2); check it with `git log` after a manual run.
- A small open-ended change adds §3 checkboxes, writes no proposal, and the reply names `perfectionist-plan` as the next step (eval `think-small`).
- Without a yes given after the proposal is shown, the proposal stays `draft`, no approval is recorded or committed, and the reply names `perfectionist-plan` as the step after approval (eval `think-draft-only`).
- A large change's plan is in `docs/changes/<name>/plan.md` and ends with the archive task (eval `plan-large`).
- A small change's plan is in `.claude/plans/` and its tasks edit the doc with the code (eval `plan-small`).

## History
- 2026-12-07 · v2-think-plan · branch v2-think-plan
- 2026-12-07 · think-handoff · branch think-handoff
