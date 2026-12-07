---
name: perfectionist-check
description: Check the feature docs in docs/features/ against the code they cite, and regenerate the feature index, in a repository set up with perfectionist (docs/features/README.md has a `perfectionist:` key). Use there after editing feature docs, when archiving a change, or when asked to check perfectionist docs. Does not apply in any other repository.
---

# perfectionist-check

Run it only in a repository set up with perfectionist: `docs/features/README.md` has a `perfectionist:` key in its frontmatter. Anywhere else, do not run it; setup is `/perfectionist-setup`, which only the user runs.

Run from the repository root:

```bash
python3 <this skill's directory>/scripts/check.py --root . --fix-index
```

Without `--fix-index` it changes nothing, which is what CI wants. It needs Python 3.9+ and nothing
else. `--version` prints its version.

## Reading the output

One line per problem, starting `error:` or `warning:`, then a count. Exit code `0` means clean or
warnings only, `1` means errors, `2` means the check could not run: the project is not set up, the
README config is invalid or its index markers are broken, the arguments are wrong, or the script hit an unexpected error.

| Message | Fix |
|---|---|
| `<doc>:<line> → <token> → no such file` | The cited code moved or is gone. Find where the behaviour lives now and cite that. If it no longer exists, delete the statement. Never delete the citation and keep the claim. |
| `… → line N is past the end` | Re-read the file and cite the lines that hold the behaviour now. |
| `… → invalid line range` | Write the range low-high, such as `:40-58`. |
| `… → points outside the repository` | Cite a path inside the repository, or delete the statement. |
| `… → is a directory, so it has no lines` | Cite a file for a line reference, or drop the line number. |
| `… → no 'name' in the file` | The named function, class or heading was renamed or removed. Cite its new name, or delete the statement if the behaviour is gone. |
| `… → is a directory, so it has no names` | Cite the file that defines the name. |
| `missing section(s) §n` | Add the heading (`## n. …`). An empty §3, or "None." under §7, is fine. |
| `status '…' is not one of …` | Use proposed, in-progress, done or retired. |
| `invalid frontmatter` / `missing frontmatter` | Fix the block between the `---` lines: `key: value`, lists as `[a, b]` or `- item` lines. Only `feature`, `status`, `paths` (and the README's `perfectionist`, `language`) are read; other keys may be nested maps or block scalars. Under `project` an invalid block is a warning, and the doc's citations are still checked. |
| `… → cannot read → …` | A file in `docs/features/` cannot be opened (a broken symlink, for example). Fix or remove it. |
| `docs/features/README.md: index markers are broken` (exit 2) | Restore both index markers in order, or delete both; the next `--fix-index` run inserts them under the title. |
| `paths: <glob> matches no file` (warning) | Expected while a feature is unbuilt. Otherwise the code moved: update `paths:`. A trailing `/` means everything below. |
| `docs/changes/<name>/ is on the default branch` (warning) | A change was merged without being archived. Run the archive procedure in the perfectionist skill. |
| `index is out of date` (warning) | Run again with `--fix-index` and commit the README. |

The check never edits a feature doc. With `--fix-index` it rewrites only the text between the index
markers in `docs/features/README.md`, adding the markers under the title if they are missing.

## What counts as a citation

A backticked token outside code fences, when all of these hold:
- no spaces; does not start with `/`; no `://`; none of `* ? < > { } [ ] $ |`;
- contains `/`, or ends in `:<line>` or `:<start>-<end>`;
- no `:` remains once a trailing `:<line>` is removed, so a Dart import such as `package:gvo/app/x.dart` is not one;
- its first path segment exists in the repository, or it contains `/` and ends in a file extension.

A citation may end in `#name` instead of a line: `src/pay.py#charge`, `src/pay.py#Gateway.charge`.
It resolves when every dotted part of the name appears in the file as a whole word (in a Markdown
file, case-insensitively, so a heading word works). A `#` followed by anything else is an anchor,
and only the path is checked.

What the check cannot see: a line citation still resolves after code above it moves, as long as
the file is long enough. Prefer `#name` for code that changes; it fails when the name is gone.
Neither form proves the statement is true; that is the reader's job.

"Exists" means among the files git lists (tracked, or untracked and not ignored); outside a git
repository, every file. A gitignored or generated file is therefore "no such file", locally as in CI.

To mention a path that deliberately does not exist, such as a path in a user's project or a file
§3 plans to add, write it in double backticks (` ``src/new.py`` `), which render the same as single
ones, or put it in a fenced code block. Neither is checked.

Only `docs/features/*.md` are checked, not the README and not proposals. Under
`perfectionist: project`, sections and status are not checked; citations and `paths:` are.
