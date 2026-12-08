# perfectionist

Coding agents write a new document for every discussion, and nothing keeps those documents true.
perfectionist keeps **one living document per feature** in `docs/features/`. It is corrected in place
when the code changes, every claim about code cites the file it describes, and a check script fails
when a cited file, line or name is gone. It cannot tell that a line number now points at different
code, so docs cite `file#name` for code that moves. Large changes are proposed in
`docs/changes/<name>/` and merged into the feature docs when done.

## Install

As a Claude Code plugin:

```
/plugin marketplace add mukhtarfauzi/perfectionist
/plugin install perfectionist@perfectionist
```

As plain skills, for Claude Code or other agents:

```bash
npx skills add mukhtarfauzi/perfectionist
```

The reminder hook comes with the plugin only.

## Use

1. In a project, type `/perfectionist:perfectionist-setup` (plugin) or `/perfectionist-setup`
   (skills). It asks one question at a time (three in an empty repository, up to five beside
   existing docs) and never moves existing documents.
2. Work as usual. For open-ended work, `perfectionist-think` designs the change against your
   feature docs, `perfectionist-plan` writes its plan and `perfectionist-build` executes it, task by
   task with a review after each; the `perfectionist` skill decides whether a change is small (edit
   the feature doc) or large (write a proposal), and keeps the docs true.
3. Run the check, locally or in CI. In your project, ask Claude to run the `perfectionist-check`
   skill, which runs its `scripts/check.py`. If setup added the CI step, the same script is vendored
   at `.github/scripts/perfectionist_check.py`:

```bash
python3 .github/scripts/perfectionist_check.py --root . --fix-index
```

## Status

v0.3 adds the build stage: `perfectionist-build` executes a plan with a fresh subagent and a review
per task, or inline, and runs a large change's archive after the final review. Its process is ported
from superpowers (MIT; see `skills/perfectionist-build/LICENSE-superpowers`). Until the finish stage
ships, merging is offered by superpowers' `finishing-a-development-branch`.

## License

MIT
