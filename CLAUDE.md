# perfectionist

## Feature docs (perfectionist)
- Feature docs live in `docs/features/`; follow the `perfectionist` skill for format, routing and archive.
- Large changes go through `docs/changes/<name>/` (proposal.md, plan.md); plans for small changes go to `.claude/plans/`.
- Workflow skills from other plugins write their designs and plans to those locations, not to their own default paths.

## Development
- Python 3.9+, standard library only. Run `python3 -m unittest discover -s tests -v` before every commit.
- `claude plugin validate .` must pass.
