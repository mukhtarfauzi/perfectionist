---
name: perfectionist-think
description: Design a change against the living feature docs, in repositories set up with perfectionist (docs/features/README.md has a `perfectionist:` key). Use there, instead of brainstorming, before open-ended work, a new feature whose shape is undecided or a change with several plausible designs. Not for bug fixes, refactors or requests that are already specific. Does not apply in any other repository.
---

# perfectionist-think

Turns an idea into an approved design, written as a change to the feature docs the project keeps.
It reads those docs first, so the design starts from what exists and what was already decided.

Do not write code or scaffold anything until the design is approved. Follow the `perfectionist`
skill throughout: its language, citation and location rules apply to everything written here.

**Commits.** Think commits docs only. If a commit is due while you are on the default branch, a large
change first creates its branch `<name>`; any other commit asks the user whether to commit on the
default branch or on a new branch.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md`. If there is no file or no `perfectionist:` key:
when the user typed this skill, say the project is not set up and point to `/perfectionist-setup`;
otherwise stop, this skill does not apply.

## 2. Ground the work in the docs

1. Read the index in `docs/features/README.md`.
2. Find the affected features: by name, and by `paths:` globs that cover the files the work will
   touch.
3. Read each affected doc whole. Tell the user in a few lines what exists now (§2), which decisions
   (§6) constrain this work, and which open questions (§7) it may answer.
4. A design that contradicts a §6 decision says so and gives the reason. Never reverse one silently.

**A feature with no doc.** If the work changes a feature that has no doc, document it first. Write
`docs/features/<feature>.md` for its current behaviour, read from the code, in the feature-doc format
of the `perfectionist` skill, with every claim cited and `paths:` set. Run the check with `--fix-index`; it must exit 0.
Commit it on its own as `docs: document <feature> as it is`, then design against it.

## 3. Large or small

Say which it is, with the reason, using the four criteria in the `perfectionist` skill. The user can
override.

## 4. Discuss

- Ask one question per message, multiple choice where you can. Ask about purpose, constraints and
  what done looks like; do not ask what the docs or the code already answer.
- Propose two or three approaches with their trade-offs, your recommendation first, and why.
- Present the design in sections sized to their complexity and ask after each whether it is right.
  Phrase each section as changes to feature-doc sections ("§2: …", "§4: …", "§8: …"). A new feature
  is presented in the sections its doc will have.
- Cut anything the user did not ask for.

## 5. Write it down

**Large.** If you are on the default branch, create a branch named `<name>`. Write
`docs/changes/<name>/proposal.md` from the proposal template of the `perfectionist` skill, with
`status: draft`: one `###` per affected doc under Proposed changes, one line per section change
marked ADDED, CHANGED or REMOVED, and `## Draft feature doc` for a new feature. Self-review it (below),
commit it as `docs: propose <name>`, and ask the user to review it. Record approval only on a yes given after that, per the
`perfectionist` skill's approval rule, and commit it as `docs: approve <name>`.

**Small.** Edit the feature doc in place: the new work as §3 checkboxes, decisions in §6 with their
reasons. If the doc's status is `done`, set it to `in-progress` (§3 must be empty when done). Commit it as
`docs: plan <what> in <feature>`. There is no proposal.

**Self-review**, before showing it: no placeholders ("TBD", "later"); no contradiction between
sections or with a §6 decision left unexplained; no requirement that can be read two ways (pick one);
small enough for one plan, or split into several changes.

## 6. Hand off

Once the proposal is approved, or the small change's doc edit is committed, invoke the
`perfectionist-plan` skill if the user asked for the work to go on past the design (to a plan, or to
building it). It reads the files, not this conversation, so this also works after `/clear`.

Otherwise end your reply by naming `perfectionist-plan` as the next step, and stop. Do the same when
you stop earlier: while the proposal waits for approval, or a commit waits for the user's answer,
say what is left and that `perfectionist-plan` follows it. The user's scope wins over this workflow.
