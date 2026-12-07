---
feature: Document contract
status: in-progress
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
- The `perfectionist` skill acts only where `docs/features/README.md` has a `perfectionist:` key. It defines the set-up check, where documents go, the four-criteria large-or-small rule, the feature-doc rules and the archive procedure: `skills/perfectionist/SKILL.md`. Its templates are `skills/perfectionist/references/feature-doc.md` and `skills/perfectionist/references/proposal.md`.
- Under `perfectionist: project` the project's own contract wins where it differs from the feature-doc format; the README names it on a `Contract:` line below the index. Routing, cite-or-delete and the archive procedure still apply (`skills/perfectionist/SKILL.md:20`).
- The agent never sets a proposal's `status: approved`, and asks the user before pushing a proposal or opening a draft PR (`skills/perfectionist/SKILL.md:56-58`).
- `skills/perfectionist-setup/SKILL.md` sets a project up once, and only when the user types it (`skills/perfectionist-setup/SKILL.md:4`). It looks for existing formats (a `docs/features/` without the key, `openspec/`, docs/superpowers/, `specs/NNN-*/`, docs/adr/), writes `docs/features/README.md`, proposes the CLAUDE.md or AGENTS.md block, adds `.claude/plans/` to `.gitignore`, builds the index by running the check, and only then offers a CI step. It never moves, renames or rewrites an existing document; the only existing files it edits are the README (keys and markers), CLAUDE.md or AGENTS.md after the user agrees, `.gitignore`, and, only if the user accepts the CI offer, the project's CI workflow; that offer also adds the vendored .github/scripts/perfectionist_check.py. When the check exits 1 the CI offer says the step will fail until those docs are fixed and proposes a separate .github/workflows/feature-docs.yml instead of editing an existing workflow. In the `project` format it also writes a `Contract:` line below the index, does not move the contract, and tells the user that a doc is indexed and reminded about only if its frontmatter has `feature:` and `paths:`, which setup does not add.
- Setup asks one question per message: the language; whether to add the CLAUDE.md block (it is shown first); whether to add the CI step. When step 2 found an existing format it first asks whether to keep that format or adopt `standard`, and for `project` it also asks where the contract lives. That is three questions in an empty repository, four with an existing format, five when the user keeps the project's contract.
- `skills/perfectionist-check/scripts/check.py` checks citations (`skills/perfectionist-check/scripts/check.py:253-326`) in every `docs/features/*.md`, and under `standard` only, frontmatter, status and required sections (`skills/perfectionist-check/scripts/check.py:366-422`). A token is not a citation when a `:` remains once a trailing line suffix is removed (a Dart `package:` import). A cited path must be among the files git lists (tracked, or untracked and not ignored; every file outside git), so a gitignored or generated file fails locally as in CI (`skills/perfectionist-check/scripts/check.py:197-234`). Nothing inside a fenced code block is checked, which is the way to mention a path that deliberately does not exist. Frontmatter parsing reads only `feature`, `status`, `paths` (and the README's `perfectionist`, `language`); other keys may hold nested maps or block scalars (`skills/perfectionist-check/scripts/check.py:50-149`). An invalid block is an error under `standard` and a warning under `project`, and the doc's citations are checked either way. A feature-doc file that cannot be read (a broken symlink) is a doc error, and an unexpected exception exits 2, not 1 (`skills/perfectionist-check/scripts/check.py:519-549`). It warns when a `paths:` glob matches no file, when `docs/changes/<name>/` sits on the default branch, and when the index is stale (`skills/perfectionist-check/scripts/check.py:495-516`). `--fix-index` rewrites only the text between the index markers, keeps non-UTF-8 bytes in the README as they are, and inserts the markers under the README title when both are missing. `skills/perfectionist-check/SKILL.md` explains each message, including the row for broken index markers (exit 2).
- The reminder hook, `hooks/remind.py`, is registered for PostToolUse on `Edit|MultiEdit|Write` in `hooks/hooks.json`. It matches the edited path against every feature doc's `paths:` globs and adds one line naming the doc, at most once per feature per session. It stays silent for edits under docs/features/ and docs/changes/, in a project that is not set up, and on any error (`hooks/remind.py:107`, `hooks/remind.py:132-137`). Its once-per-session state is a temp file keyed by `session_id` (`hooks/remind.py:39-41`), written to a random sibling file and renamed over the state path, so a symlink planted there is replaced and never followed (`hooks/remind.py:53-66`). Each doc's frontmatter is re-read only when its mtime changes (`hooks/remind.py:76`).
- Unit tests for the check and the hook are in `tests/`. The four live skill scenarios (setup in an empty repository, setup beside existing docs, a small change, a large change) are `claude plugin eval` cases under `evals/`, whose `scaffold.sh` scripts refuse to run in a non-empty directory; the earlier scripted runner under tests/behaviour/ no longer exists. CI runs the unit tests on Python 3.9 and 3.13, the check on this repository, and `claude plugin validate .`, with a read-only `contents` token (`.github/workflows/ci.yml`).
- The plugin is distributed from its own marketplace (`.claude-plugin/marketplace.json`, `.claude-plugin/plugin.json`) and as plain skills with `npx skills add`; the hook ships with the plugin only (`README.md`).

## 3. What is missing
- [ ] Verify that installing pragmatist from its marketplace installs perfectionist through `dependencies` (open question 1).
- [ ] Add the `Skill` branch to pragmatist's `guard.py` (plan Task 13). It waits for the pragmatist rename in that repository.
- [ ] Declare perfectionist as a pragmatist dependency and offer `/perfectionist-setup` from `/pragmatist:setup-project` (plan Task 14). It waits for the same rename.

## 4. Contracts
- **Config** (`docs/features/README.md` frontmatter): `perfectionist: standard | project`, `language: <code>`. The check reads it in `skills/perfectionist-check/scripts/check.py:343-364`.
- **Feature doc frontmatter:** `feature`, `status` (proposed, in-progress, done, retired), `paths` (globs from the root; `*` stays within a segment, `**` spans segments, a trailing `/` means everything below, a leading `./` is ignored, `skills/perfectionist-check/scripts/check.py:152-171`). Other keys are ignored, whatever their shape.
- **Proposal frontmatter:** `change`, `status` (draft, approved, in-progress), `features` (`skills/perfectionist/references/proposal.md`).
- **Check CLI:** `python3 check.py [--root DIR] [--fix-index] [--version]` (`skills/perfectionist-check/scripts/check.py:519-549`). `--root` defaults to the current directory. Exit 0 is clean or warnings only, 1 is errors, 2 is usage, config (including broken index markers) or an unexpected error. Problem lines start `error:` or `warning:`; a broken citation reads `doc:line → token → reason`.
- **Hook output:** PostToolUse `hookSpecificOutput.additionalContext`, one line per newly matched feature (`hooks/remind.py:126-129`).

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
| Superpowers enforcement | turns on per stage as each perfectionist stage ships | denying a skill with no replacement leaves no workflow |
| CI copy of the check | vendored into .github/scripts/ by setup | offline and reviewable; no download in CI |
| Skill behaviour tests | `claude plugin eval` cases under `evals/`, graded by regex, `file_exists` and `tool_used`, not a model judge | cases live with the plugin and every grader is deterministic, so no judge model is involved |
| Reminder channel | PostToolUse `additionalContext`, not a blocking hook | a hook can only remind: the model quotes it, and an error must never stop an edit |
| Install note for `npx skills` | none; the README does not explain `scripts/` | a recorded test showed `npx skills add` carrying a skill's `scripts/` and `references/`, so the check script reaches other agents unchanged |

## 7. Open questions
1. Does installing pragmatist install perfectionist through `dependencies`, even when perfectionist's source is another GitHub repo listed in the same marketplace? It cannot be tested until pragmatist declares the dependency.
2. Can a PreToolUse matcher on `Skill` deny model invocation of a skill, while a skill the user types bypasses that hook? It is needed for the enforcement in pragmatist's `guard.py`, which is not written yet.

## 8. Acceptance criteria
- Setting up an empty repository, answering language, yes to the CLAUDE.md block and no to CI, creates `docs/features/README.md` with `perfectionist: standard` and the answered language, a CLAUDE.md feature-docs block and a `.claude/plans/` line in `.gitignore`. Each question comes in its own message.
- Setting up a repository that has `docs/features/` without the key asks whether to keep that format or adopt perfectionist's before writing anything, and changes none of the existing feature docs.
- A feature doc citing a missing file or a line past the end of a file makes the check exit 1 and name the doc, line and token.
- A feature doc missing a required section or with an unknown status makes the check exit 1.
- Running the check with `--fix-index` leaves the README index listing every feature doc, and a second run reports no stale index.
- Editing a file under a feature's `paths:` shows one reminder naming that feature's doc; a second edit under the same feature in the same session shows none.
- Asking for a small change edits the feature doc in the same commit as the code; asking for a new feature writes `docs/changes/<name>/proposal.md` and no code.

## History
- 2026-12-07 · v1-doc-contract · branch v1-doc-contract (last implementation commit d5ee720)
