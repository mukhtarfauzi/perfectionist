#!/usr/bin/env python3
"""perfectionist-build review package: one file a reviewer reads instead of running git.

Usage: python3 review_package.py PLAN BASE HEAD [OUT]

Writes the commit list, the stat summary and the diff with ten lines of context for BASE..HEAD.
BASE is the commit recorded before the task started, never HEAD~1, so a task of several commits is
reviewed whole. PLAN only locates the workspace and may already be deleted. Default OUT:
<workspace>/review-<base7>..<head7>.diff, so a re-review after a fix gets a fresh file.

Exit codes: 0 written · 2 usage error, bad revision, or not inside a git repository.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import os
import subprocess
import sys
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workspace import plan_root, workspace_dir  # noqa: E402


def git(root: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", root, *args], capture_output=True,
                          encoding="utf-8", errors="replace")


def is_commit(root: str, revision: str) -> bool:
    return git(root, "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}").returncode == 0


def package(root: str, base: str, head: str) -> str:
    span = f"{base}..{head}"
    return "".join([
        f"# Review package: {span}\n\n",
        "## Commits\n", git(root, "log", "--oneline", span).stdout, "\n",
        "## Files changed\n", git(root, "diff", "--stat", span).stdout, "\n",
        "## Diff\n", git(root, "diff", "-U10", span).stdout,
    ])


def main(argv: Optional[list] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (3, 4):
        print("usage: review_package.py PLAN BASE HEAD [OUT]", file=sys.stderr)
        return 2
    plan, base, head = args[:3]
    try:
        root = plan_root(plan)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    for label, revision in (("BASE", base), ("HEAD", head)):
        if not is_commit(root, revision):
            print(f"bad {label}: {revision}", file=sys.stderr)
            return 2
    if len(args) == 4:
        out = args[3]
    else:
        short_base = git(root, "rev-parse", "--short", base).stdout.strip()
        short_head = git(root, "rev-parse", "--short", head).stdout.strip()
        out = os.path.join(workspace_dir(plan), f"review-{short_base}..{short_head}.diff")
    text = package(root, base, head)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    count = git(root, "rev-list", "--count", f"{base}..{head}").stdout.strip()
    print(f"wrote {out}: {count} commit(s), {len(text.encode('utf-8'))} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
