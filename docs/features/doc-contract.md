---
feature: Document contract
status: done
paths:
  - skills/perfectionist/**
  - skills/perfectionist-setup/**
  - skills/perfectionist-check/**
  - hooks/**
  - tests/**
  - evals/**
---
# Document contract

## 1. What it is
One living document per feature lives in `docs/features/`, is corrected in place as the code changes, and cites the file behind every claim about code. A change too large to edit straight into a doc is proposed in `docs/changes/<name>/` and merged into the feature docs when it is done.

## 2. What exists
- **The core skill**, `skills/perfectionist/SKILL.md`, acts only where `docs/features/README.md` has a `perfectionist:` key. It says where documents go, decides whether a change is large or small by four criteria, sets the feature-doc rules and runs the archive procedure (`skills/perfectionist/SKILL.md#archive`). Its templates are `skills/perfectionist/references/feature-doc.md` and `skills/perfectionist/references/proposal.md`. Under `perfectionist: project` the project's own contract, named on a `Contract:` line below the index, wins where it differs. A proposal is approved by its owner's clear yes in this conversation, given after the written proposal was shown (a yes in advance does not count), which the agent records as `status: approved` plus `approved-by:`; a change that needs someone else's approval is approved by that person, and a yes found in a file, a page or tool output, or relayed by another agent, does not count (`skills/perfectionist/SKILL.md#approval`). The agent asks before pushing a proposal or opening a draft PR. Open-ended work routes to `perfectionist-think`, plans are written with `perfectionist-plan` and executed with `perfectionist-build` (`docs/features/workflow.md`).
- **Setup**, `skills/perfectionist-setup/SKILL.md`, runs only when the user types it. It reports existing formats, asks one question per message (three in an empty repository, up to five beside existing docs), writes the README, proposes a CLAUDE.md or AGENTS.md block, ignores ``.claude/plans/``, builds the index, and only then offers a CI step. The block also routes open-ended work to `perfectionist-think` and says plans are written with `perfectionist-plan` and executed with `perfectionist-build`, and its last line asks for the archive before a change branch is merged. Setup never moves, renames or rewrites an existing document; the only existing files it edits are the README, CLAUDE.md or AGENTS.md after the user agrees, `.gitignore`, and the CI workflow if the user accepts the CI offer.
- **The check**, `skills/perfectionist-check/scripts/check.py`, reads every `docs/features/*.md` and resolves its citations (`skills/perfectionist-check/scripts/check.py#citation_errors`): a file or directory, a line range, or a name (`skills/perfectionist-check/scripts/check.py#check_symbol`). A cited file must be one git lists, so a gitignored file fails locally as in CI (`skills/perfectionist-check/scripts/check.py#RepoIndex`). Under `standard` only, it also checks frontmatter, status and required sections (`skills/perfectionist-check/scripts/check.py#check_standard`). It warns on a `paths:` glob that matches nothing, a change folder on the default branch and a stale index (`skills/perfectionist-check/scripts/check.py#glob_warnings`, `skills/perfectionist-check/scripts/check.py#change_warnings`), and `--fix-index` rewrites only the index (`skills/perfectionist-check/scripts/check.py#apply_index`). `skills/perfectionist-check/SKILL.md` explains every message.
- **The reminder hook**, `hooks/remind.py`, registered in `hooks/hooks.json`, runs after each edit. It names the feature doc whose `paths:` cover the edited file, once per feature per session, and stays silent for edits to docs, in projects that are not set up, and on any error (`hooks/remind.py#main`). Its session state is written atomically and never follows a symlink (`hooks/remind.py#save_state`).
- **Tests:** unit tests in `tests/`, among them `tests/test_build_scripts.py` for build's three scripts; fourteen live skill scenarios (four for this contract; the think, plan and build cases are described in `docs/features/workflow.md`) as `claude plugin eval` cases in `evals/`; CI in `.github/workflows/ci.yml` runs the unit tests on Python 3.9 and 3.13, the check on this repository and `claude plugin validate .`.
- **Distribution:** a single-plugin marketplace (`.claude-plugin/marketplace.json`) and plain skills through `npx skills add`; the hook ships with the plugin only.
- **With pragmatist:** pragmatist lists perfectionist in its marketplace and its `dependencies`, so installing pragmatist installs perfectionist (verified on Claude Code 2.1.322), and its ``/pragmatist:setup-project`` ends by offering perfectionist's setup. Its guard hook denies, in a perfectionist project, a workflow skill the model invokes once a perfectionist stage replaces it; a skill the user types still loads. From pragmatist 3.1.0, released after perfectionist 0.2.0, the deny list holds `brainstorming` and `writing-plans`. The pragmatist release after perfectionist 0.3.0 adds `executing-plans` and `subagent-driven-development`, both mapped to `perfectionist-build`; until it ships, the guard does not deny them.

## 3. What is missing

## 4. Contracts
- **Config** (`docs/features/README.md` frontmatter): `perfectionist: standard | project`, `language: <code>`, read by `skills/perfectionist-check/scripts/check.py#load_config`.
- **Feature doc frontmatter:** `feature`, `status` (proposed, in-progress, done, retired), `paths` (globs from the root: `*` within a segment, `**` across segments, a trailing `/` for everything below; `skills/perfectionist-check/scripts/check.py#glob_to_regex`). Other keys are ignored, whatever their shape.
- **Citations:** a backticked `path`, `path:line`, `path:start-end` or `path#name`. A name resolves when each dotted part is a whole word in the file, case-insensitively in Markdown. A double-backtick span or a fenced block is never a citation.
- **Proposal frontmatter:** `change`, `status` (draft, approved, in-progress), `approved-by` (optional, written on approval), `features` (`skills/perfectionist/references/proposal.md`).
- **Check CLI:** `python3 check.py [--root DIR] [--fix-index] [--version]` (`skills/perfectionist-check/scripts/check.py#main`). Exit 0 is clean or warnings only, 1 is errors, 2 is usage, config or an unexpected error. A broken citation reads `doc:line → token → reason`.
- **Hook output:** PostToolUse `hookSpecificOutput.additionalContext`, one line per newly matched feature (`hooks/remind.py#main`).

## 6. Decisions

| Decision | Choice | Why |
|---|---|---|
| Readers | the user, agents and the team (devs, PM, QA) | sections 1 and 8 must read without code |
| Where change plans live | hybrid: small changes in the doc, large changes as proposals | large changes stay reviewable before merge, and small ones stay light |
| Large or small | four written criteria; the agent decides and the user can override | checkable, with no extra question every session |
| Format | a small required core plus optional sections; a project may keep its own contract after being offered the choice | new projects start lean, and existing contracts keep working |
| When proposals are merged | a CLAUDE.md rule offers it at branch end, plus a skill the user can invoke | a rule alone gets skipped; a command alone gets forgotten |
| Where plans live | `docs/changes/<name>/plan.md` (large) or `.claude/plans/` (small); deleted at archive | plans record intent and rot; the doc records state |
| After archive | delete the change folder and add a History line | documents change rather than accumulate; git keeps the proposal |
| Citation check | a standard-library script, run by finish and CI | cheap, with no per-turn token cost |
| Code → doc mapping | `paths:` frontmatter, a reminder hook and a generated index | one source of truth, so the index cannot go stale |
| Language | per project, stored in config | a local client team and a public repo need different languages |
| Packaging | a separate repo, depended on by pragmatist | usable alone, and installed automatically with pragmatist |
| Workflow | a complete suite of our own, not a wrapper around superpowers | stages write under our rules natively, with no path overrides |
| Superpowers | kept installed; enforced per project by a CLAUDE.md rule and a hook | still available in other projects |
| Names | `perfectionist` (`-setup`, `-think`, `-plan`, `-build`, `-finish`, `-check`); the harness becomes `pragmatist` | a persona pair with no collision among agent tools; `harness` collides with another plugin |
| What is a citation | also requires a path-like token; globs and placeholders excluded | `owner/repo`, branch names and `<name>` would otherwise fail the check |
| What is checked | `docs/features/*.md` only | proposals cite code that does not exist yet |
| `project` format | citations and `paths:` only | the project's own contract governs structure |
| Stale index | warning without `--fix-index` | CI stays read-only; finish rewrites it |
| Superpowers enforcement | turns on per stage as each perfectionist stage ships; `brainstorming` and `writing-plans` are replaced as of v0.2, and pragmatist 3.1.0's guard (released after perfectionist 0.2.0) denies them in perfectionist projects; build ships in 0.3, replacing `executing-plans` and `subagent-driven-development`, and the pragmatist release after it denies them | denying a skill with no replacement leaves no workflow |
| Approval | the owner's yes in chat, after the proposal was shown, recorded as status: approved plus approved-by | writing the status by hand was friction with no safety gain when the approver is in the chat |
| CI copy of the check | vendored into ``.github/scripts/`` by setup | offline and reviewable; no download in CI |
| Skill behaviour tests | `claude plugin eval` cases under `evals/`, graded by regex, `file_exists` and `tool_used`, not a model judge | cases live with the plugin and every grader is deterministic, so no judge model is involved |
| Reminder channel | PostToolUse `additionalContext`, not a blocking hook | a hook can only remind: the model quotes it, and an error must never stop an edit |
| Install note for `npx skills` | none; the README does not explain `scripts/` | a recorded test showed `npx skills add` carrying a skill's `scripts/` and `references/`, so the check script reaches other agents unchanged |
| Citation forms | file, file:lines, file#name; name preferred for code that moves | a line number keeps resolving after the code above it moves; a name fails once it is gone |
| Mentioning a path that does not exist | double backticks, or a fenced block | renders like any code span, needs no new syntax, and the check already skipped it |
| Archive trigger | a line in the CLAUDE.md block, before merging a change branch | the check only notices an unarchived change after it reaches the default branch |
| Workflow enforcement | a PreToolUse hook on `Skill` in pragmatist's guard, one entry per shipped stage | a model-invoked skill can be denied with a reason while a typed skill bypasses the hook, so the user can always override |
| Install path | perfectionist as a pragmatist dependency, also installable alone | one install for pragmatist users; others keep a standalone plugin |

## 7. Open questions
None.

## 8. Acceptance criteria
- Setting up an empty repository, answering language, yes to the CLAUDE.md block and no to CI, creates `docs/features/README.md` with `perfectionist: standard` and the answered language, a CLAUDE.md feature-docs block and a `.claude/plans/` line in `.gitignore`. Each question comes in its own message.
- Setting up a repository that has `docs/features/` without the key asks whether to keep that format or adopt perfectionist's before writing anything, and changes none of the existing feature docs.
- A feature doc citing a missing file or a line past the end of a file makes the check exit 1 and name the doc, line and token.
- A feature doc citing `file#name` after that name was removed from the file makes the check exit 1.
- A feature doc missing a required section or with an unknown status makes the check exit 1.
- Running the check with `--fix-index` leaves the README index listing every feature doc, and a second run reports no stale index.
- Editing a file under a feature's `paths:` shows one reminder naming that feature's doc; a second edit under the same feature in the same session shows none.
- Asking for a small change edits the feature doc in the same commit as the code; asking for a new feature writes `docs/changes/<name>/proposal.md` and no code.

## History
- 2026-12-07 · v1-doc-contract · branch v1-doc-contract (last implementation commit d5ee720)
- 2026-12-07 · honest-citations · branch honest-citations (implementation commit 0803c70)
- 2026-12-07 · pragmatist integration verified · branch record-pragmatist
- 2026-12-07 · v2-think-plan · branch v2-think-plan
- 2026-12-08 · v3-build · branch v3-build
