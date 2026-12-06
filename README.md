# perfectionist

Coding agents write a new document for every discussion, and nothing keeps those documents true.
perfectionist keeps **one living document per feature** in `docs/features/`. It is corrected in place
when the code changes, every claim about code cites the file it describes, and a check script fails
when a citation stops resolving. Large changes are proposed in `docs/changes/<name>/` and merged into
the feature docs when done.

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
   (skills). It asks two questions at most and never moves existing documents.
2. Work as usual. The `perfectionist` skill decides whether a change is small (edit the feature doc)
   or large (write a proposal), and keeps the docs true.
3. Run the check, locally or in CI:

```bash
python3 skills/perfectionist-check/scripts/check.py --root . --fix-index
```

## Status

v0.1 ships the document contract: formats, setup, check, the archive procedure and the reminder hook.
The think, plan, build and finish workflow stages come next.

## License

MIT
