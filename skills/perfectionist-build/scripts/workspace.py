#!/usr/bin/env python3
"""perfectionist-build workspace: resolve and create the scratch directory of one plan.

Usage: python3 workspace.py PLAN

Prints the absolute path of <repository root>/.perfectionist/build/<slug>/ after creating it, and
writes a `.gitignore` of `*` in .perfectionist/build/ so nothing there is ever tracked. <slug> is the
change name for docs/changes/<name>/plan.md, otherwise the plan's file name without `.md`. The plan
need not exist any more: after the archive deletes a large change's plan, its workspace still
resolves.

Exit codes: 0 printed · 2 usage error, or not inside a git repository.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import os
import subprocess
import sys
from typing import Optional

IGNORE_ALL = "*\n"


def plan_slug(plan: str) -> str:
    """The workspace name: the change name of a large plan, the file name of any other."""
    parts = os.path.normpath(plan).split(os.sep)
    if len(parts) >= 3 and parts[-1] == "plan.md" and parts[-3] == "changes":
        return parts[-2]
    name = os.path.basename(plan)
    return name[:-3] if name.endswith(".md") else name


def plan_root(plan: str) -> str:
    """The repository root, found from the plan's directory, or the current one if that is gone."""
    start = os.path.dirname(os.path.abspath(plan))
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                          cwd=start if os.path.isdir(start) else None,
                          capture_output=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError("not inside a git repository")
    return proc.stdout.strip()


def workspace_dir(plan: str) -> str:
    """Create the plan's workspace and its ignore file; return the workspace's absolute path."""
    slug = plan_slug(plan)
    if slug in ("", ".", ".."):
        raise ValueError(f"cannot derive a workspace name from: {plan}")
    base = os.path.join(plan_root(plan), ".perfectionist", "build")
    path = os.path.join(base, slug)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(base, ".gitignore"), "w", encoding="utf-8") as fh:
        fh.write(IGNORE_ALL)
    return path


def main(argv: Optional[list] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: workspace.py PLAN", file=sys.stderr)
        return 2
    try:
        print(workspace_dir(args[0]))
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
