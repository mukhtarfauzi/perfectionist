---
change: v1-doc-contract
status: approved
features: [doc-contract (new)]
---
# perfectionist v1: the living-spec workflow and its document contract

## Why

Coding agents write a new document for every discussion. Superpowers saves each design to
`docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` and each plan to `docs/superpowers/plans/`, so
documents accumulate and never get updated. One real project collected 112 of them.

A second project shows what happens next. Its plans recorded intent and nothing recorded state, and
the checkboxes stopped matching the code. An audit then found plans describing files a migration had
removed.

perfectionist keeps **one living document per feature**. It is updated in place, never appended to,
and it stays after the feature ships as the feature's reference. The workflow skills (think, plan,
build, finish) follow the shape that works well in superpowers, but every stage writes under these
documentation rules.

The model borrows from OpenSpec (MIT): changes are proposed against living specs and merged in when
done. The document format generalizes a contract already proven on about 105 feature specs in a
production project.

## Scope

perfectionist is a suite of skills, too large for one design. It is split into sub-projects, each
with its own proposal, plan and build:

| # | Sub-project | Depends on |
|---|---|---|
| 1 | **Document contract**: formats, setup, check, archive procedure, reminder hook, pragmatist integration | – |
| 2 | Think stage (`perfectionist-think`) | 1 |
| 3 | Plan stage (`perfectionist-plan`) | 1, 2 |
| 4 | Build stage (`perfectionist-build`) | 3 |
| 5 | Finish stage (`perfectionist-finish`) | 1, 4 |

This proposal fixes the architecture of the whole suite and specifies **sub-project 1** in full.
Sub-projects 2–5 get their own proposals.

## Suite architecture

### Skills

| Skill | Stage | Invocation |
|---|---|---|
| `perfectionist` | core: formats, rules, routing, archive procedure | model-invoked, acts only in a set-up project |
| `perfectionist-setup` | once per project | user only (`disable-model-invocation: true`) |
| `perfectionist-think` | think | model-invoked when the user wants to add or change a feature; or typed |
| `perfectionist-plan` | plan | called by think after the design is approved |
| `perfectionist-build` | build | called by plan after the user chooses to execute |
| `perfectionist-finish` | finish | called by build, or typed |
| `perfectionist-check` | citations and index | called by finish and by CI, or typed |

### Stage handoff

```
think ──▶ plan ──▶ build ──▶ finish
  │         │        │          │
proposal  plan.md  code + doc   archive: merge into docs/features/,
or doc              in the same delete docs/changes/<name>/, history
edit                commit      line, check, merge or PR
```

- Each stage calls only the next stage of this suite. It never hands off to another plugin's skills.
- Each stage reads only the files the previous stage wrote, never the conversation. Any stage can
  therefore start in a fresh session after `/clear`.

### Distribution

- **Repository:** `mukhtarfauzi/perfectionist`, license MIT.
- **Installed as:**
  - a Claude Code plugin, from its own marketplace or through pragmatist's;
  - plain skills, with `npx skills add mukhtarfauzi/perfectionist`.
- Everything that matters is a skill, so it works in other agents. Hooks are a Claude Code extra.
- **Skill names:** a Claude Code plugin shows them namespaced, e.g. `perfectionist:perfectionist-think`;
  `npx skills` shows them bare, e.g. `/perfectionist-think`.

### Relationship to pragmatist (formerly claude-harness)

- **pragmatist governs how the agent works:** token discipline, guard and format hooks, cheap
  subagents, handoff and pickup, parent/worker sessions.
- **perfectionist governs what gets documented and where.**
- **pragmatist depends on perfectionist**, so installing pragmatist installs perfectionist.
  perfectionist does not need pragmatist.
- **Execution boundary:**
  - `perfectionist-build` runs a plan with subagents inside one session.
  - When a plan holds 2–4 large independent streams, build suggests `/pragmatist:orchestrate`.

### Coexistence with superpowers

Superpowers stays installed for other projects. In a project set up for perfectionist,
pragmatist enforces the suite at two levels:

1. **A rule in the project's CLAUDE.md**, written by setup.
2. **A PreToolUse hook in pragmatist** that denies model invocation of these skills, naming the
   perfectionist replacement in the reason:
   - `brainstorming`
   - `writing-plans`
   - `executing-plans`
   - `subagent-driven-development`
   - `finishing-a-development-branch`

A skill the user types explicitly is left alone.

**Enforcement follows the stages.** A skill is denied only once its perfectionist replacement has
shipped: `brainstorming` with sub-project 2, `writing-plans` with 3, `executing-plans` and
`subagent-driven-development` with 4, `finishing-a-development-branch` with 5. Denying a skill with no
replacement would leave no workflow. Until then the CLAUDE.md rule routes those skills' output into
perfectionist's locations instead; superpowers lets a user preference override its default paths.

## Sub-project 1: document contract

### Files in a project

```
docs/
├── features/
│   ├── README.md              config + generated index (+ project contract if format: project)
│   └── <feature>.md           one living document per feature
└── changes/
    └── <change-name>/         only for large changes; lives only on the change's branch
        ├── proposal.md        output of think
        └── plan.md            output of plan; deleted at archive
.claude/
└── plans/                     plans for small changes; gitignored, personal
```

### `docs/features/README.md`

```markdown
---
perfectionist: standard        # standard = this contract · project = the contract below this index
language: en                   # language of feature docs and proposals
---
# Features

<!-- perfectionist-index:start -->
| Feature | Doc | Status | Code |
|---|---|---|---|
| Checkout | checkout.md | done | apps/web/src/checkout/** |
<!-- perfectionist-index:end -->
```

- The config is committed, so the whole team works under the same rules.
- `perfectionist-check` rewrites only the text between the index markers.

### Feature document format (`perfectionist: standard`)

```markdown
---
feature: Checkout
status: done                   # proposed · in-progress · done · retired
paths:                         # code this feature owns; feeds the reminder hook and the index
  - apps/web/src/checkout/**
  - apps/api/src/modules/orders/**
---
# Checkout

## 1. What it is
## 2. What exists
## 3. What is missing
## 4. Contracts          (optional)
## 5. Screens            (optional)
## 6. Decisions
## 7. Open questions
## 8. Acceptance criteria

## History
- 2026-12-06 · add-guest-checkout · #123
```

**What each section holds:**

- Headings may be in the project's language. The check recognises sections by their **number**, so
  the format works in any language.
- **Section 1** is two sentences a PM or QA can read.
- **Section 2** describes current behaviour in the present tense.
- **Section 3** is the only impermanent section. It is empty when the feature is done.
- **Section 8** must be checkable without reading code.
- **`status`, `paths` and History** are machine-read, so their keys and values stay in English.

**Rules:**

- **Cite or delete.**
  - **What counts as a citation:** a backticked token, outside code fences, that
    - has no spaces, does not start with `/`, has no `://`, and contains none of
      `* ? < > { } [ ] $ |`, so globs and placeholders are not citations;
    - contains `/` or ends in `:<line>` or `:<start>-<end>`;
    - looks like a repository path: its first segment exists under the root, or it contains `/`
      and ends in a file extension. This keeps `owner/repo`, branch names and `host:port` out.
  - **What it must point to:** a file or directory under the repository root. With a line or range,
    a file whose lines exist.
  - **If the path stops resolving,** the claim is wrong. Fix it or delete it.
- **Checkboxes only in section 3.** Everything else is present-tense prose.
- **Absorb, don't strike.** A section-3 item leaves by moving into sections 2/4/5/8 as behaviour the
  feature now has. Its reason moves into section 6 if it still constrains anything.
- **Correct in place, in the same commit.**
  - If a code change makes a statement in a feature doc untrue, the doc change rides with that code
    commit.
  - Writing a new doc, or tidying existing docs, is a commit of its own.
- **Retired features keep their doc,** with `status: retired` and the reason in section 6, so the
  decision is not reopened unknowingly.

### Proposal format (`docs/changes/<name>/proposal.md`)

```markdown
---
change: add-guest-checkout
status: draft                  # draft · approved · in-progress
features: [checkout, auth]     # affected docs; a new feature is written "name (new)"
---
# <title>

## Why
## Proposed changes
### checkout.md
- §2 ADDED: …
- §6 CHANGED: …
- §8 REMOVED: …
## Approach
## Open questions
## Out of scope
```

- **A new feature:** the proposal also carries a `## Draft feature doc` section. It holds the full
  document as it should read after archive, or an outline pointing at proposal sections that
  already contain that content.
- **Who sets the status:** `approved` is set by the person who approves the proposal, never by the
  agent.
- **A change that needs approval:** the proposal is the first commit on the feature branch, and the agent asks the user before pushing it or opening a draft PR.

### Large or small: the routing rule

A change is **large** if any one of these holds:

1. It touches more than one feature document.
2. It changes a contract: an API, a data schema, an event or a file format.
3. It creates a new feature.
4. It needs someone else's approval before work starts.

Otherwise it is **small**.

- The agent states its classification and reason before writing anything. The user can override it.
- **Large changes** go through `docs/changes/<name>/`, with the plan at
  `docs/changes/<name>/plan.md`.
- **Small changes** edit `docs/features/<feature>.md` directly: new work goes into section 3, and
  decisions into section 6. The plan goes to `.claude/plans/`.

### Archive procedure

The `perfectionist` skill defines this procedure, and `perfectionist-finish` will run it. It runs on
the feature branch **before** merge, so `main` never holds new code with an old doc.

1. For each feature document the proposal names, apply the proposed changes **as the code actually
   turned out**, not as planned:
   - re-read the code;
   - cite real paths;
   - move finished section-3 items into their permanent sections.
2. Create the documents for new features from `## Draft feature doc`, corrected the same way.
3. Append one History line to each affected document: date, change name, and PR or commit.
4. Delete `docs/changes/<name>/`, including `plan.md`. The proposal remains in git history.
5. Run `perfectionist-check`. Archive is not complete until it passes.

### `perfectionist-setup`

1. **If `docs/features/README.md` already has a `perfectionist:` key,** report the current config and
   stop.
2. **Detect existing formats** and report each one found:
   - `docs/features/` without our key;
   - `openspec/`;
   - `docs/superpowers/specs/` or `docs/superpowers/plans/`;
   - `specs/NNN-*/`;
   - `docs/adr/`.
3. **Ask, one question at a time:**
   1. **Format:** asked only if an existing format was found. Keep the project's own contract
      (`project`) or adopt ours (`standard`).
   2. **Language:** the default is the language of the existing docs, or `en` if the project has none.
4. **Write `docs/features/README.md`:** the frontmatter and the index markers. For a `project` format,
   a `Contract:` line below the index names where the project's contract lives; setup links it and never moves it.
5. **Propose a block for the project's CLAUDE.md** (or AGENTS.md, whichever the project uses).
   Show it and wait for OK.

   ```markdown
   ## Feature docs (perfectionist)
   - Feature docs live in `docs/features/`; follow the `perfectionist` skill for format, routing and archive.
   - Large changes go through `docs/changes/<name>/` (proposal.md, plan.md); plans for small changes go to `.claude/plans/`.
   - Workflow skills from other plugins write their designs and plans to those locations, not to their own default paths.
   ```

   Each stage sub-project adds a line naming its stage when it ships.
6. **Add `.claude/plans/` to `.gitignore`.**
7. **Offer a CI step** that runs the check script. Setup copies `check.py` into
   `.github/scripts/perfectionist_check.py` and reports its version, so CI runs offline and the
   script is reviewable in the project.
8. **Run `perfectionist-check`** once to build the index.

Setup never rewrites or moves existing documents. Migrating old docs is a separate future task.

### `perfectionist-check` and `scripts/check.py`

- **Requirements:** Python 3.9+, standard library only. It parses its own small YAML subset (scalars
  and lists), with no dependency.
- **Usage:** `python3 scripts/check.py [--root DIR] [--fix-index]`

**What it checks:**

| Situation | Result |
|---|---|
| A citation points to a missing file, a line past the end, or a path outside the root | **error**: `doc:line → token → reason` |
| A required section (1, 2, 3, 6, 7, 8) is missing, under the `standard` format | **error** |
| Frontmatter is invalid, or `status` has an unknown value | **error** |
| A glob in `paths:` matches no file | **warning**: the feature may be unbuilt |
| `docs/changes/<name>/` exists on the default branch | **warning**, with its age in days |
| The index is out of date | **warning**; rewritten with `--fix-index` |
| The index markers are missing | inserted under the README title, with `--fix-index` |

- Only feature documents (`docs/features/*.md`, not the README) are checked. Proposals cite code
  that does not exist yet.
- Under `project`, frontmatter is optional and sections and status are not checked; citations and
  `paths:` globs are.
- Citations inside code fences are not checked.
- **Globs in `paths:`** are relative to the repository root. `*` matches within one path segment, and
  `**` matches any number of segments.
- Exit code `0` means clean or warnings only, `1` means errors, `2` means usage or config error.

### Reminder hook (Claude Code only)

- **When it runs:** PostToolUse, on `Edit|Write|MultiEdit`.
- **What it does:** it matches the edited path against every feature document's `paths:` globs. On a
  match it adds one line of context: "`<path>` belongs to feature `<name>`; update
  `docs/features/<doc>` in this commit if behaviour changed."
- **How often:** at most once per feature per session. State is kept in a temp file keyed by
  `session_id`. Frontmatter is cached by mtime.
- **When it stays silent:** when there is no match, when the project is not set up, and on any error.
  It fails open: it is a reminder, never a gate.

### Changes in pragmatist

The rename from claude-harness to pragmatist happens separately, before this work.

- **`marketplace.json`:** a `perfectionist` entry with
  `"source": {"source": "github", "repo": "mukhtarfauzi/perfectionist"}`.
- **`plugin.json`:** `"dependencies": ["perfectionist"]`.
- **`guard.py`:** a `Skill` branch implementing the enforcement described under *Coexistence with
  superpowers*. It is active only when the project's README has a `perfectionist:` key, and denies
  only skills whose replacement has shipped: none in v1.
- **`/pragmatist:setup-project`:** offers `/perfectionist-setup` as its last step.

## Decisions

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

## Open questions

These need verification during sub-project 1, against the Claude Code version in use:

1. **Plugin `dependencies`** auto-install the dependent plugin, even when the dependency's source is
   another GitHub repo listed in the same marketplace.
2. **A PreToolUse matcher on `Skill`** can deny model invocation of a skill, and a skill the user types
   bypasses that hook.
3. **PostToolUse hooks** can return `additionalContext` that the model sees.
   Verified on Claude Code 2.1.322: a live `claude -p` Edit of a file matched by a feature doc made the model quote the hook's reminder word for word.
4. **`npx skills add`** installs a skill's `scripts/` folder alongside its `SKILL.md`, so the check
   script reaches agents outside Claude Code.
   Verified with `skills` (npx, 2026-12-07): `npx skills add <this repo> --all --copy -y` in a
   throwaway project (project scope, no `-g`) installed all three skills into `.agents/skills/` and
   `.claude/skills/`, and `perfectionist-check/scripts/check.py` and `perfectionist/references/`
   came with them, identical to the source (`diff -r` clean). The README needs no extra install note.
5. **`claude plugin eval`** fits behaviour tests for skills. If it doesn't, the fallback is scripted
   `claude -p` runs against fixture repos.
   Verified on Claude Code 2.1.322: it fits. A case is a directory under `evals/` with `prompt.md`,
   `case.yaml` (`context.scaffold_script` builds the fixture repository, run with `--scaffold`) and
   `graders/*.md`. The `regex` grader reads a written file (`target: {source: file, path: ...}`),
   `file_exists` and `tool_used` cover the rest, so no model judge is needed. The four scenarios are
   ported to `evals/` and all pass; `tests/behaviour/run.py` is removed. Run them with
   `claude plugin eval . --scaffold --allow-tools Write Edit "Bash(python3:*)" --runs 1 --ablation none --no-publish --trust-plugin`.
   Caveats: each run is isolated, so the user's own `CLAUDE.md`, skills and hooks do not load (a
   cleaner test than `claude -p`); `file_exists` sees only files created during the run, so
   untouched files are graded by content instead; reports publish to claude.ai unless `--no-publish`.
   One scenario premise changed: "guest checkout" is the skill's own example of a change to an
   existing feature (`features: [checkout, auth]`), so it correctly gets no `## Draft feature doc`;
   the large-change scenario now asks for a separate new feature (wishlists).

## Testing

- **`check.py`:** `unittest` with fixture repositories, one fixture per row of the check table.
- **Hooks:** feed JSON on stdin and assert on the exit code and output, both for a set-up fixture
  project and for one that is not set up.
- **Skill behaviour:**
  1. Setup in an empty repo.
  2. Setup in a repo that already has `docs/features/` without our key: the keep-or-adopt question
     must appear.
  3. A small change edits the feature doc.
  4. A large change creates `docs/changes/<name>/proposal.md`.
- **CI:** GitHub Actions runs the unit tests and `claude plugin validate`.

## Out of scope

- The think, plan, build and finish stages, which are sub-projects 2–5.
- Migrating existing documents (`docs/superpowers/*`, OpenSpec, spec-kit) into feature docs.
- Cross-repository specs, such as OpenSpec "stores".
- Renaming claude-harness to pragmatist, which is a separate task in that repository.

## Draft feature doc

At archive, this proposal becomes `docs/features/doc-contract.md` in this repository. Its sections 2
and 4 will cite the shipped files:
- `skills/perfectionist/SKILL.md`
- `skills/perfectionist-setup/SKILL.md`
- `skills/perfectionist-check/SKILL.md`
- `skills/perfectionist-check/scripts/check.py`
- the reminder hook

Its section 6 will carry the Decisions table above.
