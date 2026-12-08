#!/usr/bin/env python3
"""perfectionist-build task brief: copy one task's full text out of a plan into its own file.

Usage: python3 task_brief.py PLAN N [OUT]

A task starts at a heading whose text begins `Task N` and ends at the next `Task` heading, or at a
heading of the same or a higher level. Headings inside fenced blocks are ignored; a fence closes only
on a line of the same character, at least as long as the one that opened it. Default OUT:
<workspace>/task-N-brief.md (see workspace.py).

Exit codes: 0 written · 2 usage error · 3 task not found.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import os
import re
import sys
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workspace import workspace_dir  # noqa: E402

HEADING = re.compile(r"^(#+)[ \t]+(.*)$")
TASK = re.compile(r"Task[ \t]+(\d+)")
FENCE = re.compile(r"^(`{3,}|~{3,})")


def extract_task(text: str, number: int) -> str:
    """Return Task `number`'s lines, heading included, or "" when the plan has no such task."""
    out: List[str] = []
    fence = ""
    level = 0  # heading level of the task being copied; 0 while not copying
    for line in text.splitlines(keepends=True):
        opener = FENCE.match(line)
        if fence:
            marker = opener.group(1) if opener else ""
            if (marker and marker[0] == fence[0] and len(marker) >= len(fence)
                    and not line.strip().lstrip(fence[0])):
                fence = ""
        elif opener:
            fence = opener.group(1)
        else:
            heading = HEADING.match(line)
            if heading:
                depth = len(heading.group(1))
                task = TASK.match(heading.group(2))
                if task:
                    level = depth if int(task.group(1)) == number else 0
                elif level and depth <= level:
                    level = 0
        if level:
            out.append(line)
    return "".join(out)


def main(argv: Optional[list] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (2, 3) or not args[1].isdigit():
        print("usage: task_brief.py PLAN N [OUT]", file=sys.stderr)
        return 2
    plan, number = args[0], int(args[1])
    if not os.path.isfile(plan):
        print(f"no such plan file: {plan}", file=sys.stderr)
        return 2
    with open(plan, encoding="utf-8") as fh:
        brief = extract_task(fh.read(), number)
    if not brief:
        print(f"task {number} not found in {plan} (no heading 'Task {number}')", file=sys.stderr)
        return 3
    try:
        out = args[2] if len(args) == 3 else os.path.join(workspace_dir(plan),
                                                          f"task-{number}-brief.md")
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(brief)
    print(f"wrote {out}: {len(brief.splitlines())} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
