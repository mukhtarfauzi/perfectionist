# perfectionist

## Feature docs (perfectionist)
- Feature docs live in `docs/features/`; follow the `perfectionist` skill for format, routing and archive.
- Large changes go through `docs/changes/<name>/` (proposal.md, plan.md); plans for small changes go to `.claude/plans/`.
- Open-ended feature work starts with the `perfectionist-think` skill; plans are written with `perfectionist-plan` and executed with `perfectionist-build`.
- Workflow skills from other plugins write their designs and plans to those locations, not to their own default paths.
- Before merging a branch that has `docs/changes/<name>/`, run the perfectionist archive procedure; it is done when the check exits 0.

## Development
- Python 3.9+, standard library only. Run `python3 -m unittest discover -s tests -v` before every commit.
- `claude plugin validate .` must pass.
