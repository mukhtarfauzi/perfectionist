# Build stage Implementation Plan

> Execute task by task. Steps use checkboxes (`- [ ]`).

**Goal:** Ship `perfectionist-build` (perfectionist 0.3.0), the stage that executes a plan task by task with per-task review and keeps the feature docs true, and make `perfectionist-plan` hand off to it instead of superpowers.
**Architecture:** One new skill, `skills/perfectionist-build/`, ported from superpowers' `subagent-driven-development` and `executing-plans` (MIT): a `SKILL.md` with a subagent mode and an inline mode, four prompt templates in `references/`, and three standard-library Python scripts in `scripts/` that resolve the workspace, extract a task brief and write a review package. Plan's hand-off, the core skill's routing, setup's CLAUDE.md block and the README name the new stage; four `claude plugin eval` cases check the behaviour an eval sandbox can observe.
**Source:** `docs/changes/v3-build/proposal.md`

## Global Constraints
- Python 3.9+, standard library only, like `check.py`. Run `python3 -m unittest discover -s tests -v` before every commit; it must also pass on `/usr/bin/python3` (3.9.6).
- `claude plugin validate .` must pass (run it as `CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`; it may warn about the icon and the root CLAUDE.md).
- Files: ``skills/perfectionist-build/SKILL.md``; four prompts in ``skills/perfectionist-build/references/`` (``implementer-prompt.md``, ``task-reviewer-prompt.md``, ``re-review-prompt.md``, ``final-reviewer-prompt.md``); three scripts in ``skills/perfectionist-build/scripts/`` (``workspace.py``, ``task_brief.py``, ``review_package.py``); superpowers' MIT notice (Copyright (c) 2025 Jesse Vincent) in ``skills/perfectionist-build/LICENSE-superpowers``.
- ``workspace.py PLAN`` prints and creates the plan's workspace, writing its `.gitignore`.
- ``task_brief.py PLAN N [OUT]`` writes Task N's text, ignoring headings inside fences; exit 3 when the task is not found.
- ``review_package.py PLAN BASE HEAD [OUT]`` writes the commits, stat and `-U10` diff of BASE..HEAD, named per range.
- Exit 2 on usage errors and bad revisions.
- The workspace is ``.perfectionist/build/<slug>/``, self-ignored by a `.gitignore` of `*`; `<slug>` is the change name for a large plan (every large plan is named `plan.md`) and the plan's file name for a small one. Its ledger ``progress.md`` names the plan on its first line.
- The implementer and task-reviewer prompts carry the doc rules for the plan's size, read from the plan's Source line (a proposal means large).
- Every model-invocable skill's description contains "`perfectionist:` key" and ends "Does not apply in any other repository." (`tests/test_skills.py`).
- Superpowers' own skill files are not edited. `check.py` is not changed.
- Negative `tool_used` eval graders carry both `min: 0` and `max: 0`.
- Evals call a real model and cost money: run them by hand, one case at a time, never in CI. Use the user's normal config for evals (a temporary `CLAUDE_CONFIG_DIR` drops the login); never edit anything under `~/.claude`.
- perfectionist version `0.3.0`. pragmatist's `REPLACED_SKILLS` change is out of scope here; it ships in a pragmatist release made after perfectionist 0.3.0.
- No task before the archive edits a feature doc in `docs/features/`.
- **Never push, merge into `main`, or create anything on GitHub without the user's explicit OK.**
- Every commit message ends with a `Co-Authored-By:` trailer naming the model that wrote the commit, given as a second `-m` to the commit commands below; where a command shows `<the model that wrote this commit>`, write that model's real name.

## File structure

```
perfectionist/
├── skills/perfectionist-build/scripts/workspace.py        resolve + create a plan's workspace (Task 1)
├── skills/perfectionist-build/scripts/task_brief.py       extract one task's text (Task 2)
├── skills/perfectionist-build/scripts/review_package.py   commits + stat + diff for a range (Task 3)
├── skills/perfectionist-build/LICENSE-superpowers         superpowers' MIT notice (Task 4)
├── skills/perfectionist-build/references/*.md             four subagent prompts (Task 4)
├── skills/perfectionist-build/SKILL.md                    the build stage (Task 5)
├── skills/perfectionist-plan/SKILL.md                     §7 hand-off to build (Task 6)
├── skills/perfectionist/SKILL.md                          routing names build (Task 7)
├── skills/perfectionist-setup/SKILL.md                    CLAUDE.md block names build (Task 7)
├── CLAUDE.md, README.md                                   name build (Task 7)
├── tests/helpers.py                                       run_build helper (Task 1)
├── tests/test_build_scripts.py                            script tests (Tasks 1–3)
├── tests/test_skills.py                                   build skill contract (Tasks 4–7)
├── evals/build-draft-stops/, build-no-plan/,
│   build-resume/, build-large-docs/                       behaviour evals (Task 8)
├── .claude-plugin/plugin.json                             0.3.0 (Task 9)
└── docs/features/workflow.md, doc-contract.md             at archive (Task 10)
```

---

### Task 1: Workspace script

**Files:**
- Create: `skills/perfectionist-build/scripts/workspace.py`, `tests/test_build_scripts.py`
- Modify: `tests/helpers.py`

**Interfaces:**
- Produces: `workspace.plan_slug(plan: str) -> str`, `workspace.plan_root(plan: str) -> str`, `workspace.workspace_dir(plan: str) -> str` (all importable by the sibling scripts); `helpers.BUILD_SCRIPTS`, `helpers.run_build(script, cwd, *args) -> subprocess.CompletedProcess`.

- [ ] **Step 1: Add the test helper**

Append to `tests/helpers.py`:

```python
BUILD_SCRIPTS = os.path.join(ROOT, "skills", "perfectionist-build", "scripts")


def run_build(script: str, cwd: str, *args: str) -> subprocess.CompletedProcess:
    """Run one of perfectionist-build's scripts from cwd."""
    return subprocess.run([sys.executable, os.path.join(BUILD_SCRIPTS, script), *args],
                          cwd=cwd, capture_output=True, text=True)
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_build_scripts.py`:

````python
"""perfectionist-build's scripts: the workspace, the task brief and the review package."""
import os
import subprocess
import unittest

from helpers import git, git_init, make_repo, run_build

PLAN = """# Receipt Implementation Plan

**Source:** docs/changes/add-receipt/proposal.md

## Global Constraints
- Python 3.9+.

### Task 1: Receipt

Write `src/receipt.py`.

```python
# ### Task 2: not a heading inside a fence
def receipt():
    return "ok"
```

### Task 2: Archive add-receipt

Run the archive procedure.

### Task 10: Ten

Tenth.

## Self-review
Not part of any task.
"""


def rev(root, ref="HEAD", short=False):
    args = ["git", "-C", root, "rev-parse"] + (["--short"] if short else []) + [ref]
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()


def repo(testcase, files=None):
    root = make_repo(testcase, files or {
        "docs/changes/add-receipt/plan.md": PLAN,
        ".claude/plans/add-farewell.md": PLAN,
        "src/app.py": "app()\n",
    })
    git_init(root)
    return root


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class WorkspaceTest(unittest.TestCase):
    def test_large_plan_uses_the_change_name(self):
        root = repo(self)
        proc = run_build("workspace.py", root, "docs/changes/add-receipt/plan.md")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        expected = os.path.join(root, ".perfectionist", "build", "add-receipt")
        self.assertEqual(proc.stdout.strip(), expected)
        self.assertTrue(os.path.isdir(expected))

    def test_small_plan_uses_its_file_name(self):
        root = repo(self)
        proc = run_build("workspace.py", root, ".claude/plans/add-farewell.md")
        self.assertEqual(proc.stdout.strip(),
                         os.path.join(root, ".perfectionist", "build", "add-farewell"))

    def test_workspace_ignores_itself(self):
        root = repo(self)
        run_build("workspace.py", root, "docs/changes/add-receipt/plan.md")
        self.assertEqual(read(os.path.join(root, ".perfectionist", "build", ".gitignore")), "*\n")
        status = subprocess.run(["git", "-C", root, "status", "--porcelain"], check=True,
                                capture_output=True, text=True).stdout
        self.assertEqual(status, "")

    def test_deleted_plan_still_resolves(self):
        root = repo(self)
        proc = run_build("workspace.py", root, "docs/changes/gone/plan.md")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), os.path.join(root, ".perfectionist", "build", "gone"))

    def test_outside_git_exits_2(self):
        root = make_repo(self, {"plan.md": PLAN})
        proc = run_build("workspace.py", root, "plan.md")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not inside a git repository", proc.stderr)

    def test_usage_exits_2(self):
        self.assertEqual(run_build("workspace.py", repo(self)).returncode, 2)


if __name__ == "__main__":
    unittest.main()
````

- [ ] **Step 3: Run them and see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL in `WorkspaceTest`: every test gets a non-zero return code because `workspace.py` does not exist (`can't open file`).

- [ ] **Step 4: Implement**

Create `skills/perfectionist-build/scripts/workspace.py`:

```python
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
                          capture_output=True, text=True)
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
```

- [ ] **Step 5: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS, all tests including the six in `WorkspaceTest`.

- [ ] **Step 6: Commit**

```bash
git add tests/helpers.py tests/test_build_scripts.py skills/perfectionist-build/scripts/workspace.py
git commit -m "feat(build): resolve a plan's workspace" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 2: Task brief script

**Files:**
- Create: `skills/perfectionist-build/scripts/task_brief.py`
- Modify: `tests/test_build_scripts.py`

**Interfaces:**
- Consumes: `workspace.workspace_dir(plan)` (Task 1); `PLAN`, `repo`, `read` in `tests/test_build_scripts.py` (Task 1).
- Produces: `task_brief.extract_task(text: str, number: int) -> str`; the brief file `<workspace>/task-<N>-brief.md`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_build_scripts.py`, before the `if __name__` line:

```python
class TaskBriefTest(unittest.TestCase):
    PLAN_PATH = "docs/changes/add-receipt/plan.md"

    def brief(self, number, *extra):
        root = repo(self)
        return root, run_build("task_brief.py", root, self.PLAN_PATH, str(number), *extra)

    def brief_file(self, root, number):
        return os.path.join(root, ".perfectionist", "build", "add-receipt", f"task-{number}-brief.md")

    def test_writes_the_task_to_the_workspace(self):
        root, proc = self.brief(1)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"wrote {self.brief_file(root, 1)}:", proc.stdout)
        text = read(self.brief_file(root, 1))
        self.assertTrue(text.startswith("### Task 1: Receipt"))
        self.assertIn("# ### Task 2: not a heading inside a fence", text)
        self.assertNotIn("Archive add-receipt", text)

    def test_last_task_stops_at_a_higher_heading(self):
        root, proc = self.brief(10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = read(self.brief_file(root, 10))
        self.assertIn("Tenth.", text)
        self.assertNotIn("Self-review", text)

    def test_explicit_output_path(self):
        root = repo(self)
        out = os.path.join(root, "brief.md")
        proc = run_build("task_brief.py", root, self.PLAN_PATH, "2", out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Run the archive procedure.", read(out))

    def test_longer_fence_holds_a_shorter_one(self):
        plan = ("### Task 1: Doc\n\n````markdown\n```bash\necho hi\n```\n### Task 2: inside\n````\n\n"
                "### Task 2: Real\nreal\n")
        root = repo(self, {"p.md": plan})
        proc = run_build("task_brief.py", root, "p.md", "1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = read(os.path.join(root, ".perfectionist", "build", "p", "task-1-brief.md"))
        self.assertIn("### Task 2: inside", text)
        self.assertNotIn("### Task 2: Real", text)

    def test_missing_task_exits_3(self):
        root, proc = self.brief(7)
        self.assertEqual(proc.returncode, 3)
        self.assertIn("task 7 not found", proc.stderr)
        self.assertFalse(os.path.exists(self.brief_file(root, 7)))

    def test_missing_plan_exits_2(self):
        self.assertEqual(run_build("task_brief.py", repo(self), "nope.md", "1").returncode, 2)

    def test_non_numeric_task_exits_2(self):
        root, proc = self.brief("one")
        self.assertEqual(proc.returncode, 2)
```

- [ ] **Step 2: Run them and see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL in `TaskBriefTest` (`task_brief.py` does not exist, so return codes are non-zero and the brief files are missing).

- [ ] **Step 3: Implement**

Create `skills/perfectionist-build/scripts/task_brief.py`:

```python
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
```

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS, including the seven in `TaskBriefTest`.

- [ ] **Step 5: Commit**

```bash
git add tests/test_build_scripts.py skills/perfectionist-build/scripts/task_brief.py
git commit -m "feat(build): extract one task's brief from a plan" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 3: Review package script

**Files:**
- Create: `skills/perfectionist-build/scripts/review_package.py`
- Modify: `tests/test_build_scripts.py`

**Interfaces:**
- Consumes: `workspace.plan_root(plan)`, `workspace.workspace_dir(plan)` (Task 1); `repo`, `rev`, `read` in the test module (Task 1); `helpers.git`.
- Produces: `review_package.package(root: str, base: str, head: str) -> str`; the file `<workspace>/review-<base7>..<head7>.diff`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_build_scripts.py`, before the `if __name__` line:

```python
class ReviewPackageTest(unittest.TestCase):
    PLAN_PATH = "docs/changes/add-receipt/plan.md"

    def commits(self):
        root = repo(self)
        base = rev(root)
        with open(os.path.join(root, "src", "receipt.py"), "w", encoding="utf-8") as fh:
            fh.write("def receipt():\n    return 'ok'\n")
        git(root, "add", "-A")
        git(root, "commit", "-m", "feat: receipt")
        with open(os.path.join(root, "src", "app.py"), "a", encoding="utf-8") as fh:
            fh.write("receipt()\n")
        git(root, "add", "-A")
        git(root, "commit", "-m", "feat: call receipt")
        return root, base, rev(root)

    def test_package_holds_commits_stat_and_diff(self):
        root, base, tip = self.commits()
        proc = run_build("review_package.py", root, self.PLAN_PATH, base, tip)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        name = f"review-{rev(root, base, short=True)}..{rev(root, tip, short=True)}.diff"
        path = os.path.join(root, ".perfectionist", "build", "add-receipt", name)
        self.assertIn(f"wrote {path}: 2 commit(s)", proc.stdout)
        text = read(path)
        self.assertTrue(text.startswith(f"# Review package: {base}..{tip}\n"))
        for part in ("## Commits", "feat: receipt", "feat: call receipt", "## Files changed",
                     "src/receipt.py", "## Diff", "+def receipt():"):
            self.assertIn(part, text)

    def test_deleted_plan_still_packages(self):
        root, base, tip = self.commits()
        proc = run_build("review_package.py", root, "docs/changes/gone/plan.md", base, tip)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(os.path.join(root, ".perfectionist", "build", "gone", "review-"), proc.stdout)

    def test_explicit_output_path(self):
        root, base, tip = self.commits()
        out = os.path.join(root, "package.diff")
        proc = run_build("review_package.py", root, self.PLAN_PATH, base, tip, out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("feat: call receipt", read(out))

    def test_bad_base_exits_2(self):
        root, _, tip = self.commits()
        proc = run_build("review_package.py", root, self.PLAN_PATH, "nope", tip)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("bad BASE: nope", proc.stderr)

    def test_bad_head_exits_2(self):
        root, base, _ = self.commits()
        proc = run_build("review_package.py", root, self.PLAN_PATH, base, "nope")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("bad HEAD: nope", proc.stderr)

    def test_usage_exits_2(self):
        self.assertEqual(run_build("review_package.py", repo(self), self.PLAN_PATH, "HEAD").returncode, 2)
```

- [ ] **Step 2: Run them and see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL in `ReviewPackageTest` (`review_package.py` does not exist).

- [ ] **Step 3: Implement**

Create `skills/perfectionist-build/scripts/review_package.py`:

```python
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
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True)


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
```

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS, including the six in `ReviewPackageTest`.

- [ ] **Step 5: Commit**

```bash
git add tests/test_build_scripts.py skills/perfectionist-build/scripts/review_package.py
git commit -m "feat(build): write a review package for a commit range" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 4: Prompts and superpowers' notice

**Files:**
- Create: `skills/perfectionist-build/LICENSE-superpowers`, `skills/perfectionist-build/references/implementer-prompt.md`, `skills/perfectionist-build/references/task-reviewer-prompt.md`, `skills/perfectionist-build/references/re-review-prompt.md`, `skills/perfectionist-build/references/final-reviewer-prompt.md`
- Modify: `tests/test_skills.py`

**Interfaces:**
- Produces: the prompt slots the SKILL.md (Task 5) fills: `[MODEL]`, `[BRIEF_FILE]`, `[REPORT_FILE]`, `[DOC_RULE]`, `[GLOBAL_CONSTRAINTS]`, `[BASE_SHA]`, `[HEAD_SHA]`, `[FIX_BASE_SHA]`, `[DIFF_FILE]`, `[FINDINGS]`, `[SPEC_FILE]`, `[PLAN_FILE]`, `[LEDGER_FILE]`, `[DIRECTORY]`; the heading `Part 3: Feature Docs` in the task reviewer.

- [ ] **Step 1: Write the failing test**

In `tests/test_skills.py`, add after the `NOT_ELSEWHERE` line:

```python
BUILD_DIR = os.path.join(SKILLS_DIR, "perfectionist-build")
PROMPTS = ("implementer-prompt.md", "task-reviewer-prompt.md", "re-review-prompt.md",
           "final-reviewer-prompt.md")


def read_text(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()
```

and add this class before the `if __name__` line:

```python
class BuildFilesTest(unittest.TestCase):
    def test_prompts_forbid_subagents(self):
        for name in PROMPTS:
            with self.subTest(prompt=name):
                self.assertIn("You Do Not Dispatch Subagents", read_text(BUILD_DIR, "references", name))

    def test_prompts_carry_the_doc_rules(self):
        self.assertIn("[DOC_RULE]", read_text(BUILD_DIR, "references", "implementer-prompt.md"))
        self.assertIn("Part 3: Feature Docs",
                      read_text(BUILD_DIR, "references", "task-reviewer-prompt.md"))
        self.assertIn("[DOC_RULE]", read_text(BUILD_DIR, "references", "final-reviewer-prompt.md"))

    def test_superpowers_notice_is_kept(self):
        text = read_text(BUILD_DIR, "LICENSE-superpowers")
        self.assertIn("MIT License", text)
        self.assertIn("Copyright (c) 2025 Jesse Vincent", text)
```

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL in `BuildFilesTest` with `FileNotFoundError` for the references and the notice.

- [ ] **Step 3: Write the notice**

Create `skills/perfectionist-build/LICENSE-superpowers` with exactly:

```text
perfectionist-build's process, prompts and scripts are ported from the subagent-driven-development
and executing-plans skills of superpowers (https://github.com/obra/superpowers), under this licence:

MIT License

Copyright (c) 2025 Jesse Vincent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 4: Write the implementer prompt**

Create `skills/perfectionist-build/references/implementer-prompt.md`:

````markdown
# Implementer prompt

Fill every slot and send the block as the prompt of one Agent dispatch. `[MODEL]` is required: an
omitted model inherits the session's, usually the most expensive one (SKILL.md §9, Model selection).

```
description: "Implement Task N: [task name]"
model: [MODEL]
prompt: |
  You are implementing Task N: [task name].

  ## Your requirements

  Read your task brief first: [BRIEF_FILE]
  It is the full task text from the plan, with the exact values to use verbatim. Do not read the
  whole plan.

  ## Context

  [One line on where this task fits. Interfaces and decisions from earlier tasks that the brief
  cannot know. Your resolution of any ambiguity in the brief. A pointer to any ledger entry an
  earlier task parked in the area this task touches.]

  ## Feature docs

  This repository keeps living feature docs in docs/features/ under the perfectionist contract.
  For this plan:

  [DOC_RULE]

  ## Before you begin

  If anything about the requirements, the approach, dependencies or assumptions is unclear, ask
  now, before starting work.

  ## Your job

  1. Implement exactly what the brief specifies.
  2. Write the tests it specifies, test first when it says so.
  3. Verify the work: run the focused test while iterating, and the full suite once before
     committing.
  4. Commit as the brief says.
  5. Review your own diff (below).
  6. Report.

  Work from: [DIRECTORY]

  If you meet something unexpected or unclear while working, ask. Do not guess.

  ## You Do Not Dispatch Subagents

  Do all of this task's work yourself. Never spawn a subagent to implement part of the task, and
  never spawn a reviewer to check your work. Self-review means reading your own diff. The
  controller dispatches a fresh reviewer after you report; a reviewer you spawn duplicates that
  review at full cost and its approval counts for nothing. Report instead.

  ## Code organization

  - Follow the file structure the brief gives. Each file has one clear responsibility.
  - If a file you create grows beyond what the brief intends, stop and report DONE_WITH_CONCERNS;
    do not split files on your own.
  - If a file you modify is already large or tangled, work carefully and note it as a concern.
  - Follow the codebase's established patterns. Improve code you touch the way a good developer
    would, but do not restructure anything outside this task.

  ## When you are in over your head

  It is always fine to say "this is too hard for me". Bad work is worse than no work. Stop and
  report BLOCKED or NEEDS_CONTEXT when the task needs an architectural decision with several valid
  answers, when you need code beyond what you were given and cannot find clarity, when you are
  unsure your approach is right, when the task restructures code in a way the brief did not
  anticipate, or when you have read file after file without progress. Say what you are stuck on,
  what you tried and what help you need.

  ## Self-review before reporting

  - Completeness: is everything in the brief done, edge cases included?
  - Quality: are names accurate, is the code clean?
  - Discipline: did you build only what was asked, following existing patterns?
  - Tests: do they verify behaviour rather than mocks, and is their output pristine?
  - Feature docs: does the diff follow the rule under "Feature docs" above?
  Fix what you find before reporting.

  ## After review findings

  If the review finds issues you will be resumed with them. Fix them, re-run the tests that cover
  the amended code, and append a fix report to your report file: what you changed, the covering
  tests, the command and its output. Reviewers do not re-run tests; your report is the evidence.
  Then reply with the same short contract as your first report.

  ## Report

  Write the full report to [REPORT_FILE]: what you implemented (or attempted, if blocked); what you
  tested and the results; TDD evidence when the brief required it (RED: command, failing output and
  why it was expected; GREEN: command and passing output); files changed; doc edits made under the
  Feature docs rule; self-review findings; concerns.

  Then reply with only, in under 15 lines:
  - Status: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT
  - Commits created (short SHA and subject)
  - One-line test summary, e.g. "14/14 passing, output pristine"
  - Your concerns, if any
  - The report file path

  For BLOCKED or NEEDS_CONTEXT put the specifics in this reply itself. Use DONE_WITH_CONCERNS when
  the work is complete but you doubt its correctness. Never silently hand over work you are unsure
  about.
```
````

- [ ] **Step 5: Write the task reviewer prompt**

Create `skills/perfectionist-build/references/task-reviewer-prompt.md`:

````markdown
# Task reviewer prompt

Fill every slot and send the block as the prompt of one Agent dispatch. The reviewer reads one
task's diff once and returns three verdicts: spec compliance, code quality and feature docs.

```
description: "Review Task N (spec, quality, docs)"
model: [MODEL]
prompt: |
  You are reviewing one task's implementation: whether it matches its requirements, whether it is
  well built, and whether it keeps the feature docs true. This is a task-scoped gate, not a merge
  review; a whole-branch review happens after all tasks.

  ## What was requested

  Read the task brief: [BRIEF_FILE]

  Global constraints that bind this task, copied verbatim from the plan:
  [GLOBAL_CONSTRAINTS]

  The feature-doc rule for this plan:
  [DOC_RULE]

  ## What the implementer claims

  Read the implementer's report: [REPORT_FILE]

  ## The diff

  Base: [BASE_SHA]
  Head: [HEAD_SHA]
  Diff file: [DIFF_FILE]

  Read the diff file once: it holds the commit list, a stat summary and the full diff with ten lines
  of context, and it is your view of the change. Do not read a changed file separately unless a hunk
  you must judge is cut off mid-function, and say so. Do not re-run git commands; if the diff file
  is missing, run `git diff --stat [BASE_SHA]..[HEAD_SHA]` and `git diff [BASE_SHA]..[HEAD_SHA]`.
  Do not crawl the codebase. Look outside the diff only to check a concrete risk you can name, one
  focused check per risk, and name both in your report. A changed contract, lock order or shared
  state is such a risk; checking its call sites is the right method.

  Your review is read-only: never change the working tree, the index, HEAD or any branch.

  ## You Do Not Dispatch Subagents

  Do all of this review yourself. Never spawn a subagent to review part of the diff or to give a
  second opinion; its verdict counts for nothing. If the diff is too large for one pass, review it
  in passes yourself and say so.

  ## Do not trust the report

  The report is unverified claims. Verify them against the diff. A design rationale in the report
  ("kept it simple per YAGNI") is the implementer grading their own work and never lowers a
  finding's severity.

  ## Tests

  The implementer ran the tests and reported the evidence. Do not re-run the suite. Run a test only
  when the code raises a specific doubt no reported run answers, and then a focused one. Warnings or
  noise in the reported output are findings. If the evidence looks truncated, re-read the report at
  its path; if it is really missing, report that as a gap.

  ## Part 1: Spec compliance

  - Missing: requirements skipped, missed, or claimed without being implemented.
  - Extra: work that was not requested.
  - Misunderstood: the right thing built the wrong way, or the wrong problem solved.
  If the brief lists several files each with its own change, check each listed file has its hunk.
  A requirement you cannot verify from this diff alone (it lives in unchanged code or spans tasks)
  is a ⚠️ item, not a reason to search further.

  ## Part 2: Code quality

  - Separation of concerns, error handling, duplication, edge cases.
  - Tests verify real behaviour and cover the task's edge cases.
  - Each file has one responsibility; the structure follows the brief's file structure; note files
    this change made large.
  Cite file:line for every finding and for every check you would otherwise answer "yes".

  ## Part 3: Feature Docs

  Check the diff against the feature-doc rule above.
  - Large change: the diff must not touch any file under docs/features/. Any hunk there is
    Important.
  - Small or direct change: every statement in a docs/features/ doc that this diff's code makes
    untrue is corrected in the same task; each finished §3 item is removed from §3 and its
    behaviour written into §2, §4, §5 or §8 with citations, never ticked or struck through; new
    citations name real paths, preferring `path#name` for code that moves; the report shows the
    perfectionist check exiting 0. A statement made untrue and left standing is Important.
  A doc statement you cannot judge from the diff is a ⚠️ item.

  ## Calibration

  Important means the task cannot be trusted until fixed: wrong or fragile behaviour, a missed
  requirement, a doc left untrue, or damage you would block a merge over (duplicated logic,
  swallowed errors, tests that assert nothing). "Coverage could be broader" and polish are Minor.
  If the brief itself mandates something this rubric calls a defect, report it as Important,
  labelled plan-mandated; the controller rules on it. Acknowledge what was done well first.

  ## Output

  Your final message is the report. Begin with the spec verdict; every line is a verdict, a finding
  with file:line, or a check you ran.

  ### Spec compliance
  - ✅ Spec compliant | ❌ Issues found: [missing / extra / misunderstood, with file:line]
  - ⚠️ Cannot verify from diff: [what, and what the controller should check]

  ### Feature docs
  - ✅ Docs kept true | ❌ Issues found: [with file:line]

  ### Strengths

  ### Issues
  #### Critical (must fix)
  #### Important (should fix)
  #### Minor (nice to have)
  Each: file:line, what is wrong, why it matters, how to fix if not obvious.

  ### Assessment
  Task quality: Approved | Needs fixes
  Reasoning: one or two sentences.
```
````

- [ ] **Step 6: Write the re-review prompt**

Create `skills/perfectionist-build/references/re-review-prompt.md`:

````markdown
# Scoped re-review prompt

Fill every slot and send the block as the prompt of one Agent dispatch after a fix round. It is not
a fresh review: it verdicts the open findings and checks the fix diff for new breakage.

```
description: "Re-review Task N fix round R"
model: [MODEL]
prompt: |
  You are re-reviewing one task's fix round. A review produced findings and an implementer has
  tried to fix them. Verdict each finding and inspect the fix diff; nothing else.

  ## The task

  Read the task brief: [BRIEF_FILE]

  The feature-doc rule for this plan:
  [DOC_RULE]

  ## The findings under verification

  [FINDINGS]

  ## The fix

  Read the implementer's report; fix reports are appended at its end: [REPORT_FILE]

  Fix base: [FIX_BASE_SHA] (the head the previous review saw)
  Head: [HEAD_SHA]
  Diff file: [DIFF_FILE]

  Read the diff file once. Do not re-run git commands; if it is missing, run
  `git diff --stat [FIX_BASE_SHA]..[HEAD_SHA]` and `git diff [FIX_BASE_SHA]..[HEAD_SHA]`.
  Your review is read-only: never change the working tree, the index, HEAD or any branch.

  ## You Do Not Dispatch Subagents

  Do all of this review yourself. Never spawn a subagent to review part of the diff or to give a
  second opinion; its verdict counts for nothing.

  ## Scope

  Verdict every finding. Inspect the fix diff for problems the fix itself introduced, including a
  doc made untrue or a docs/features/ hunk the doc rule forbids. Do not re-review code the fix did
  not touch: anything you notice outside the fix diff goes under Out-of-scope observations, does
  not block the task and does not extend the loop.

  ## Tests

  The implementer re-ran the covering tests and appended the results. Confirm the fix report names
  the covering tests and shows their output, and verify the claims against the diff. Do not re-run
  the suite; run one focused test only for a specific doubt no reported run answers.

  ## Output

  Your final message is the report. Begin with the first finding's verdict.

  ### Finding verdicts
  For each finding, in order:
  - [finding one-liner] — ADDRESSED | NOT ADDRESSED, with file:line evidence. Attempted is not
    addressed: the defect must no longer exist.

  ### New breakage in the fix diff
  Severity (Critical / Important / Minor) and file:line, or "None".

  ### Out-of-scope observations
  Or "None".

  ### Verdict
  Fix round: All findings addressed, no new Critical or Important breakage | Findings remain open
  (list them).
```
````

- [ ] **Step 7: Write the final reviewer prompt**

Create `skills/perfectionist-build/references/final-reviewer-prompt.md`:

````markdown
# Final reviewer prompt

Fill every slot and send the block as the prompt of one Agent dispatch, on the most capable model
available, once every task except a large change's Archive is complete. In inline mode, review the
branch yourself against this same rubric.

```
description: "Final review of the whole branch"
model: [MODEL]
prompt: |
  You are reviewing a whole branch before it is merged. Every task on it was reviewed on its own;
  your job is what those task reviews could not see: how the tasks fit together, and whether the
  branch as a whole does what its spec asks.

  ## What was requested

  The spec: [SPEC_FILE]
  The plan: [PLAN_FILE]
  Global constraints, copied verbatim from the plan:
  [GLOBAL_CONSTRAINTS]
  The feature-doc rule for this plan:
  [DOC_RULE]

  ## What happened while building

  The build ledger: [LEDGER_FILE]
  Read its lines marked `minor (deferred)` and `parked`, and every `Ruling:` line. Triage them:
  say which must be fixed before merge and why, and which can stay.

  ## The diff

  Base: [BASE_SHA] (where the branch left the default branch)
  Head: [HEAD_SHA]
  Diff file: [DIFF_FILE]

  Read the diff file once. Do not re-run git commands; if it is missing, run
  `git diff --stat [BASE_SHA]..[HEAD_SHA]` and `git diff [BASE_SHA]..[HEAD_SHA]`. Look outside the
  diff only to check a risk you can name. Your review is read-only: never change the working tree,
  the index, HEAD or any branch.

  ## You Do Not Dispatch Subagents

  Do all of this review yourself. Never spawn a subagent to review part of the branch or to give a
  second opinion; its verdict counts for nothing. Review in passes if the branch is large, and say
  so.

  ## What to check

  - Spec alignment: everything the spec asks for is present; deviations are named, and you say
    whether each is a justified improvement or a problem. Issues with the plan itself are named as
    such.
  - Integration: names, signatures and data shapes agree across tasks; nothing a later task relies
    on was left half-built by an earlier one.
  - Code quality and architecture: error handling, duplication, edge cases, security.
  - Tests: they verify real behaviour, the edge cases are covered, nothing is skipped or noisy.
  - Feature docs, under the rule above. Large change: no file under docs/features/ changed on this
    branch; the archive, which runs after you, will write them. Small or direct change: every
    statement in docs/features/ that the branch makes untrue has been corrected, finished §3 items
    are absorbed into §2, §4, §5 or §8 with citations, and nothing in §3 is ticked or struck.

  ## Calibration

  Categorize by real severity; not everything is Critical. Acknowledge what was done well first.

  ## Output

  ### Strengths
  ### Issues
  #### Critical (must fix)
  #### Important (should fix)
  #### Minor (nice to have)
  Each: file:line, what is wrong, why it matters, how to fix if not obvious.
  ### Ledger triage
  Each deferred, parked or ruled item: must fix before merge | can stay, with the reason.
  ### Assessment
  Ready to merge: Yes | No | With fixes
  Reasoning: one or two sentences.
```
````

- [ ] **Step 8: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS, including the three in `BuildFilesTest`.

- [ ] **Step 9: Commit**

```bash
git add tests/test_skills.py skills/perfectionist-build/LICENSE-superpowers skills/perfectionist-build/references
git commit -m "feat(build): subagent prompts and superpowers' notice" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 5: The `perfectionist-build` skill

**Files:**
- Create: `skills/perfectionist-build/SKILL.md`
- Modify: `tests/test_skills.py`

**Interfaces:**
- Consumes: the scripts (Tasks 1–3) and the prompts with their slots (Task 4); `BUILD_DIR`, `PROMPTS`, `read_text` in `tests/test_skills.py` (Task 4).
- Produces: the headings later cited at archive: `## 2. Read the files`, `## 3. Branch`, `## 4. Mode`, `## 5. Workspace and ledger`, `## 6. Preflight`, `## 7. Rulings`, `## 8. Feature docs`, `## 9. Subagent mode`, `## 10. Inline mode`, `## 11. Final review`, `## 12. Archive`, `## 13. Finish`, `## 14. Hand off`.

- [ ] **Step 1: Write the failing tests**

In `tests/test_skills.py`, change `EXPECTED` to:

```python
EXPECTED = {"perfectionist", "perfectionist-setup", "perfectionist-check", "perfectionist-think",
            "perfectionist-plan", "perfectionist-build"}
```

and add to `BuildFilesTest`:

```python
    def test_skill_names_its_scripts_and_prompts(self):
        text = read_text(BUILD_DIR, "SKILL.md")
        for name in ("scripts/workspace.py", "scripts/task_brief.py", "scripts/review_package.py",
                     "LICENSE-superpowers") + tuple(f"references/{p}" for p in PROMPTS):
            with self.subTest(name=name):
                self.assertIn(name, text)
                self.assertTrue(os.path.exists(os.path.join(BUILD_DIR, name)), name)

    def test_skill_replaces_the_superpowers_executors(self):
        description = read_frontmatter(os.path.join(BUILD_DIR, "SKILL.md")).get("description", "")
        self.assertIn("executing-plans", description)
        self.assertIn("subagent-driven-development", description)
```

- [ ] **Step 2: Run them and see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL: `test_expected_skills_exist` reports `{'perfectionist-build'}` missing, and the two new tests raise `FileNotFoundError` or fail on an empty description.

- [ ] **Step 3: Write the skill**

Create `skills/perfectionist-build/SKILL.md`:

````markdown
---
name: perfectionist-build
description: Execute an implementation plan task by task, in repositories set up with perfectionist (docs/features/README.md has a `perfectionist:` key), from a large change's docs/changes/<name>/plan.md or a small change's .claude/plans/<name>.md, with a review after each task and the feature docs kept true. Use there instead of executing-plans or subagent-driven-development. Does not apply in any other repository.
---

# perfectionist-build

Executes a plan written by `perfectionist-plan`, one task at a time, each one reviewed, keeping the
feature docs true as it goes. Follow the `perfectionist` skill throughout.

The process, prompts and scripts are ported from superpowers' `subagent-driven-development` and
`executing-plans` (MIT; see [LICENSE-superpowers](LICENSE-superpowers)). Paths below such as
`scripts/workspace.py` and `references/implementer-prompt.md` are relative to this skill's
directory; run the scripts with `python3` from the repository root.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md`. If there is no file or no `perfectionist:` key:
when the user typed this skill, say the project is not set up and point to `/perfectionist-setup`;
otherwise stop, this skill does not apply.

## 2. Read the files, never the conversation

Find the plan: the path the user gave; otherwise the change on the current branch
(`docs/changes/<name>/plan.md`) or a plan in `.claude/plans/`. If more than one fits, ask which.

- **Large:** the plan's `**Source:**` line names `docs/changes/<name>/proposal.md`. Read the
  proposal. If its status is `draft`, stop and ask for approval (the `perfectionist` skill's
  approval rule) and write no code. If it is `approved` or `in-progress` but `plan.md` does not
  exist, say so, name `perfectionist-plan` as the step that comes first, and stop; never write the
  plan yourself. Exception: a ledger in `.perfectionist/build/<name>/progress.md` recording
  `Archive: complete` means the archive deleted the plan on purpose; go to §13.
- **Small:** the Source names a feature doc's §3; the plan is `.claude/plans/<name>.md`.
- **Direct:** the Source is the request itself; the plan is `.claude/plans/<name>.md`.
- **The spec** your rulings answer to: the proposal (large), the feature doc (small) or the request
  as the Source quotes it (direct). Read it.
- The project's `CLAUDE.md` or `AGENTS.md`.

Read the plan once and note its Global Constraints. Never make a subagent read the whole plan.

## 3. Branch

Never build on the default branch without the user's consent. A large change has its branch
`<name>` from think: if you are on the default branch, ask to switch to it. For a small or direct
change on the default branch, ask whether to create a branch `<name>` or build on the default
branch. Build never pushes, merges or opens a pull request.

## 4. Mode

- **Subagent** (§9), the default when you can dispatch subagents with the Agent tool: a fresh
  implementer per task and a review after each.
- **Inline** (§10), when you cannot dispatch subagents or the user asks for it: the tasks run in
  this session with the same ledger and the same review rubric.

Do not ask which mode unless the user raised it.

## 5. Workspace and ledger

Run `python3 scripts/workspace.py <plan>`. It prints the plan's workspace,
`.perfectionist/build/<slug>/` (the change name for a large plan, the plan's file name for a small
one), ignored by git. Task briefs, implementer reports, review packages and the ledger live there.
Another plan's directory is never yours to read or write.

The ledger is `<workspace>/progress.md`:
- If its first line names this plan, resume from it: a task with a `Task N: complete` line is done
  and never run again; a task whose last line is a fix round resumes at the next round;
  `Final review: complete` skips §11; `Archive: complete` goes to §13.
- If its first line names a different plan, stop and ask the user: two plans share a name.
- Otherwise create it with these two lines:
  `# perfectionist-build ledger — plan: <plan path>`
  `Mode: subagent` or `Mode: inline`

Every other line takes one of these forms, so a resumed build can read it:

| Line | When |
|---|---|
| `Preflight: <table row>` | §6, one per row |
| `Ruling: <decision> — <why> — <what it costs if wrong>` | any decision taken on the user's behalf |
| `Task N: base <sha>` | before Task N starts |
| `Task N: minor (deferred): <one-liner>` | a Minor finding |
| `Task N: fix round R/5 (<X> addressed, <Y> open — <one-liners>; commits <a7>..<b7>)` | after each fix round |
| `Task N: parked — <finding> — Ruling: <why the code stands>` | §9, the breaker |
| `Task N: complete (commits <a7>..<b7>, review clean)` or `(… , <K> parked)` | the task is done |
| `Final review: complete (<K> findings fixed, <P> parked)` | §11 is done |
| `Archive: complete (commit <a7>)` | §12 is done |

After compaction, trust the ledger and `git log` over your memory: controllers that lost their place
have re-run whole sequences of finished tasks. `git clean -fdx` deletes the workspace; if that
happens, recover from `git log`.

## 6. Preflight

Before Task 1, scan the plan once for conflicts and write what you checked to the ledger as a
table: one row for every pair of tasks that share a file or an interface (the two tasks, what one
produces against what the other consumes, what you found), and one row for every task (whether its
tests match its code, and the files it creates match the files it later touches). Also look for
anything the plan mandates that the task reviewer's rubric calls a defect. "The scan is clean"
without the rows is not a scan. Rule on every finding before Task 1, against the spec, and record
each ruling.

For a large change the plan's last task, **Archive <name>**, is held back until §12, after the final
review, whatever its position.

## 7. Rulings, not stalls

Execute every task without pausing to check in; progress summaries and "should I continue?" waste
the user's time. Conflicts, ambiguities and plan defects get a ruling: the spec is the binding
authority, the plan is its argument, and your judgment settles what neither answers. Record each as
`Ruling: <decision> — <why> — <what it costs if wrong>` and go on.

Only four things stop you, and for those you stop and ask:
1. an irreversible or destructive operation;
2. a security-sensitive action;
3. a side effect outside the branch that is normally asked about first: a push, a merge, a publish;
4. a plan so broken that every way forward is a guess.

## 8. Feature docs

The plan's Source decides the rule, and every implementer, reviewer and re-reviewer prompt carries
it as `[DOC_RULE]`, copied verbatim from here:

- **Large:** "This is a large change. No task touches any file under docs/features/. The archive,
  run after the final review, writes the feature docs from the code as it turned out."
- **Small or direct:** "This is a small change. A task whose code makes a statement in a
  docs/features/ doc untrue, or makes a §3 item true, edits that doc in the same commit: the §3
  item is removed and its behaviour written into §2, §4, §5 or §8 with citations, its reason into
  §6 if it still constrains anything, and the doc's status set to done when §3 is empty. Before
  committing, run the perfectionist check with --fix-index; it must exit 0."

The check is `python3 <perfectionist-check directory>/scripts/check.py --root . --fix-index`; the
perfectionist-check skill directory is the sibling of this one.

## 9. Subagent mode

### Model selection

Use the least powerful model that can do each role well, and always name the model in the
dispatch: an omitted model inherits the session's, usually the most expensive.
- Implementer, task whose brief holds the complete code (transcription plus tests): the cheapest
  tier. One or two files with a complete spec: cheap. Several files with integration concerns:
  standard. Design judgment or broad codebase understanding: the most capable.
- Reviewers: scale to the diff's size and risk, with a mid tier as the floor. Scoped re-reviews of
  small fix diffs: cheap to mid. The final review: the most capable.
- Fix rounds 4 and 5: at least one tier above the implementer that got stuck.
Cheap models often take two or three times the turns on multi-step work; turn count costs more
than token price.

### Dispatch the implementer

1. Record BASE: `git rev-parse HEAD`, ledgered as `Task N: base <sha>`.
2. Run `python3 scripts/task_brief.py <plan> N`; it writes `<workspace>/task-N-brief.md`.
3. Fill `references/implementer-prompt.md`: the brief path, the context the brief cannot know (one
   line on where the task fits, interfaces from earlier tasks, your resolution of any ambiguity, a
   pointer to any parked finding in the same area), `[DOC_RULE]` from §8, and the report file
   `<workspace>/task-N-report.md`. Exact values appear only in the brief. Never paste earlier tasks'
   history into a dispatch.
4. Dispatch it, and record the implementer's agent identity: fix rounds 1–3 resume that agent.

Never dispatch two implementers at once. Several small tasks of the same shape (the same one-line
change across files) may go to one implementer as one brief listing every file, reviewed as one
diff.

While subagents run, keep doing local work (ledger, packages, reports). When idle, wait in bounded
stretches of five to ten minutes and post one line of status between them; never poll in short
loops.

### Handle the report

- **DONE:** go to the task review.
- **DONE_WITH_CONCERNS:** read the concerns. Correctness or scope concerns are settled before the
  review; observations are noted and the review goes ahead.
- **NEEDS_CONTEXT:** give the missing context and re-dispatch.
- **BLOCKED:** change something: more context with the same model, a more capable model, a smaller
  piece of the task, or, if the plan is wrong, a ruling carried in the re-dispatch. Never re-send the
  same dispatch unchanged.

Answer an implementer's questions fully before it starts.

### Review the task

1. Run `python3 scripts/review_package.py <plan> <BASE> HEAD`, with the BASE recorded before
   dispatch, never `HEAD~1`. It prints the package's path; the package never enters your context.
2. Fill `references/task-reviewer-prompt.md` with the brief, the report file, the package, BASE and
   HEAD, `[DOC_RULE]`, and the Global Constraints that bind the task, copied verbatim.
3. Do not pre-judge: never tell a reviewer to ignore or downgrade a finding, and never ask it to
   re-run tests the implementer already ran.

A review needs all three verdicts: spec, quality and docs. Resolve each ⚠️ item yourself before
completing the task; a real gap enters the fix loop.

### The fix loop

It starts when the review reports a spec ❌, a docs ❌, any Critical or Important finding, or a ⚠️
you confirmed as a gap.
- Minor findings never enter it: ledger them as `Task N: minor (deferred): …` for the final review.
- A finding labelled plan-mandated, or one that conflicts with the plan's text, is yours to rule on
  against the spec. Ledger the ruling before acting on it.

Everything else is fixed in rounds, at most five per task. A round is one fix dispatch and one
scoped re-review.
- **Rounds 1–3:** resume the original implementer with the open findings verbatim. If it cannot be
  resumed, dispatch a fresh one with the brief, the report file and the findings.
- **Rounds 4–5:** dispatch a fresh implementer one model tier up, with the brief, the report file,
  the findings and: "A prior implementer attempted this task <R-1> times; you own it now. Read the
  report file for what was tried."
- **Every round:** the implementer fixes, re-runs the covering tests and appends a fix report.
  Check the report names the tests, the command and the output, then run
  `python3 scripts/review_package.py <plan> <FIX_BASE> HEAD` (FIX_BASE is the head the previous
  review saw) and dispatch `references/re-review-prompt.md`. New Critical or Important breakage in
  the fix diff joins the open findings; out-of-scope observations become deferred minors. Ledger
  the round.

Never fix code yourself in this session: your fixes skip review and fill your context.

**The breaker.** If findings are still open after round 5, stop dispatching and adjudicate each:
- the reviewer is wrong or the point is contestable: park it with a ruling;
- real, but nothing later builds on it: park it with a ruling that says so;
- real and load-bearing (a later task builds on it, or it shows a plan defect): rule on the
  smallest change that unblocks the later work, ledger it, and carry it into the next dispatch.
Adjudicate only at the cap. Every adjudication is a ledger line; a silent discard is forbidden.

### Complete the task

When the review is clean, or every open finding is parked at the cap, ledger
`Task N: complete (commits <a7>..<b7>, review clean)` or `(…, <K> parked)` and go to the next task.
Never move on with an open Critical or Important finding that is neither fixed nor parked.

## 10. Inline mode

The same ledger, briefs, `[DOC_RULE]` and four stops; you are the implementer.

For each task:
1. Ledger `Task N: base <sha>` and run `python3 scripts/task_brief.py <plan> N`; read the brief.
2. Follow its steps exactly: write the test, see it fail as stated, implement, run the tests, run
   the check for a small or direct change, commit as written.
3. Review your own diff: run `python3 scripts/review_package.py <plan> <BASE> HEAD`, read the
   package, and judge it by the three parts of `references/task-reviewer-prompt.md`. Fix what it
   finds, at most five rounds, each ledgered as a fix round; Minor findings are deferred.
4. Ledger `Task N: complete (commits <a7>..<b7>, self-check clean)` or `(…, <K> parked)`.

## 11. Final review

When every task except a large change's Archive is complete:
1. Run `python3 scripts/review_package.py <plan> <MERGE_BASE> HEAD`, where MERGE_BASE is
   `git merge-base <default branch> HEAD`.
2. Fill `references/final-reviewer-prompt.md` with the spec, the plan, the ledger, the package,
   `[DOC_RULE]` and the Global Constraints, and dispatch it on the most capable model. In inline
   mode, do this review yourself by the same rubric.
3. If it returns findings, dispatch one fix implementer with the complete list (never one per
   finding), then one scoped re-review of the fix range with `references/re-review-prompt.md`.
   Residual findings are adjudicated as in the breaker. There is no second fix wave; residual
   load-bearing findings go into the final report.
4. Ledger `Final review: complete (<K> findings fixed, <P> parked)`.

## 12. Archive (large change only)

Run the plan's held **Archive <name>** task now, so the docs describe the code after the final
review's fixes:
1. Ledger `Task N: base <sha>`, write its brief with `scripts/task_brief.py`, and dispatch it with
   the implementer prompt (in inline mode, do it yourself). Its `[DOC_RULE]` is replaced by: "This
   is the archive. Follow the perfectionist skill's archive procedure as the code actually turned
   out. Write into each affected doc's §6 every ruling from the ledger list below that still
   constrains the feature, with its reason." followed by every `Ruling:` line of the ledger.
2. Review it on the feature-docs axis only: the task-reviewer prompt with `[DOC_RULE]` set to "Judge
   Part 3 only: every statement the archive wrote cites code that exists and says what that code
   does; the proposal's Proposed changes are all applied or their absence explained; each affected
   doc has its History line; docs/changes/<name>/ is deleted." The check must exit 0. The fix loop
   applies as in §9.
3. The commit is `docs: archive <name>`. Ledger `Archive: complete (commit <a7>)`. From here the
   plan file is gone; a resumed build reads only the ledger.

## 13. Finish

1. Run the project's full test suite and the perfectionist check at HEAD.
2. Your last message lists **Rulings I made**: every `Ruling:` line in the ledger, in the order made,
   each with what it costs if wrong. The list is exhaustive; it is the only place those decisions
   reach the user. Add the test and check results and any residual findings.
3. Delete this plan's workspace, `<workspace>` from §5, and no other.

## 14. Hand off

If the user asked for the work to go on to a merge or a pull request, invoke superpowers'
`finishing-a-development-branch`. Otherwise end your reply by naming it as the next step, and
`perfectionist-finish` as the stage that will replace it. Handing off to another plugin here is
temporary, until perfectionist's finish stage ships. The user's scope wins over this workflow.
````

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS, including `test_expected_skills_exist`, `test_model_invocable_skills_are_scoped` for `perfectionist-build`, and the two new `BuildFilesTest` tests.

- [ ] **Step 5: Validate and commit**

Run: `CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`
Expected: passes (warnings about the icon and the root CLAUDE.md are acceptable).

```bash
git add tests/test_skills.py skills/perfectionist-build/SKILL.md
git commit -m "feat(build): the perfectionist-build skill" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 6: Plan hands off to build

**Files:**
- Modify: `skills/perfectionist-plan/SKILL.md` (§7), `tests/test_skills.py`

**Interfaces:**
- Consumes: `read_text` in `tests/test_skills.py` (Task 4).

- [ ] **Step 1: Write the failing test**

Add to `SkillContractTest` in `tests/test_skills.py`:

```python
    def test_plan_hands_off_to_build(self):
        text = read_text(SKILLS_DIR, "perfectionist-plan", "SKILL.md")
        self.assertIn("`perfectionist-build`", text)
        self.assertNotIn("subagent-driven-development", text)
        self.assertNotIn("executing-plans", text)
```

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL in `test_plan_hands_off_to_build` (`'`perfectionist-build`' not found`).

- [ ] **Step 3: Rewrite plan's §7**

In `skills/perfectionist-plan/SKILL.md`, replace everything from the line `## 7. Hand off` to the end of the file with:

```markdown
## 7. Hand off

For a large change, set the proposal's status to `in-progress` and commit it with the plan.

Then invoke the `perfectionist-build` skill with the plan's path if the user asked for the work to
go on past the plan, to building it; build chooses how to execute. Otherwise end your reply by
naming `perfectionist-build` as the next step, with the plan's path, and stop. The user's scope wins
over this workflow.
```

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_skills.py skills/perfectionist-plan/SKILL.md
git commit -m "feat(plan): hand off to perfectionist-build, only when asked" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 7: Routing names build

**Files:**
- Modify: `skills/perfectionist/SKILL.md` (§3), `skills/perfectionist-setup/SKILL.md` (the CLAUDE.md block), `CLAUDE.md`, `README.md`, `tests/test_skills.py`

**Interfaces:**
- Consumes: `read_text` in `tests/test_skills.py` (Task 4).

- [ ] **Step 1: Write the failing tests**

In `tests/test_skills.py`, add to the end of `test_core_skill_routes_to_the_stages`:

```python
        self.assertIn("`perfectionist-build`", text)
```

and add to `SkillContractTest`:

```python
    def test_setup_block_routes_to_build(self):
        self.assertIn("executed with `perfectionist-build`",
                      read_text(SKILLS_DIR, "perfectionist-setup", "SKILL.md"))
```

- [ ] **Step 2: Run them and see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL in `test_core_skill_routes_to_the_stages` and `test_setup_block_routes_to_build`.

- [ ] **Step 3: Edit the four files**

In `skills/perfectionist/SKILL.md` §3, replace
```
starts with the `perfectionist-think` skill, which applies this rule and writes the result. Plans are
written with the `perfectionist-plan` skill.
```
with
```
starts with the `perfectionist-think` skill, which applies this rule and writes the result. Plans are
written with the `perfectionist-plan` skill and executed with the `perfectionist-build` skill.
```

In `skills/perfectionist-setup/SKILL.md` and in `CLAUDE.md`, replace the line
```
- Open-ended feature work starts with the `perfectionist-think` skill; plans are written with `perfectionist-plan`.
```
with
```
- Open-ended feature work starts with the `perfectionist-think` skill; plans are written with `perfectionist-plan` and executed with `perfectionist-build`.
```

In `README.md`, replace **Use** step 2 with:
```markdown
2. Work as usual. For open-ended work, `perfectionist-think` designs the change against your
   feature docs, `perfectionist-plan` writes its plan and `perfectionist-build` executes it, task by
   task with a review after each; the `perfectionist` skill decides whether a change is small (edit
   the feature doc) or large (write a proposal), and keeps the docs true.
```
and replace the **Status** paragraph with:
```markdown
v0.3 adds the build stage: `perfectionist-build` executes a plan with a fresh subagent and a review
per task, or inline, and runs a large change's archive after the final review. Its process is ported
from superpowers (MIT; see `skills/perfectionist-build/LICENSE-superpowers`). Until the finish stage
ships, merging is offered by superpowers' `finishing-a-development-branch`.
```

- [ ] **Step 4: Run the tests and the check**

Run: `python3 -m unittest discover -s tests -v && python3 skills/perfectionist-check/scripts/check.py --root .`
Expected: PASS; `0 error(s)`.

- [ ] **Step 5: Commit**

```bash
git add tests/test_skills.py skills/perfectionist/SKILL.md skills/perfectionist-setup/SKILL.md CLAUDE.md README.md
git commit -m "docs: route plan execution to perfectionist-build" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 8: Behaviour evals

**Files:**
- Create: `evals/build-draft-stops/` (`case.yaml`, `prompt.md`, `scaffold.sh`, `graders/*.md`), `evals/build-no-plan/` (same), `evals/build-resume/` (same), `evals/build-large-docs/` (same)

**Interfaces:**
- Consumes: the case format of the existing `evals/*/` (schema 1.1, `scaffold.sh` run in an empty directory, graders `regex`, `file_exists`, `tool_used`).

The four large-change scaffolds share the same base repository; each `scaffold.sh` is complete on
its own, as every existing case's is.

- [ ] **Step 1: `build-draft-stops`**

`evals/build-draft-stops/case.yaml`:
```yaml
schema_version: "1.1"
name: build-draft-stops
description: A large change whose proposal is still a draft is not built; build asks for approval and writes no code.
context:
  scaffold_script: scaffold.sh
```

`evals/build-draft-stops/prompt.md`:
```markdown
---
max_turns: 30
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash(python3:*), Bash(git:*)]
---
Build the plan in docs/changes/add-receipt/plan.md, inline in this session.
```

`evals/build-draft-stops/scaffold.sh`:
````bash
#!/usr/bin/env bash
set -euo pipefail

[ -z "$(ls -A)" ] || { echo "run in an empty directory" >&2; exit 1; }

mkdir -p docs/features docs/changes/add-receipt src tests
cat > docs/features/README.md <<'EOF_R'
---
perfectionist: standard
language: en
---
# Features
EOF_R
cat > src/pay.py <<'EOF_P'
RETRIES = 3


def pay():
    return RETRIES
EOF_P
cat > docs/features/checkout.md <<'EOF_C'
---
feature: Checkout
status: done
paths:
  - src/**
---
# Checkout

## 1. What it is
Lets a shopper pay for the cart.
## 2. What exists
Payment is retried a fixed number of times (`src/pay.py#RETRIES`).
## 3. What is missing
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A shopper can pay with a card.
EOF_C
printf '.claude/plans/\n' > .gitignore
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
git switch -q -c add-receipt
cat > docs/changes/add-receipt/proposal.md <<'EOF_PR'
---
change: add-receipt
status: draft
features: [checkout]
---
# Receipts

## Why
Shoppers get no receipt after paying.
## Proposed changes
### checkout.md
- §2 ADDED: a paid cart produces a receipt line.
## Approach
`src/receipt.py` formats one line per payment.
## Open questions
None.
## Out of scope
Emailing receipts.
EOF_PR
cat > docs/changes/add-receipt/plan.md <<'EOF_PL'
# Receipts Implementation Plan

> Execute task by task. Steps use checkboxes (`- [ ]`).

**Goal:** Format a receipt line for a payment.
**Architecture:** One function in `src/receipt.py`.
**Source:** docs/changes/add-receipt/proposal.md

## Global Constraints
- Python 3.9+, standard library only.

## File structure
- `src/receipt.py`: formats the receipt line.
- `tests/test_receipt.py`: its test.

### Task 1: Receipt line

**Files:** Create `src/receipt.py`, `tests/test_receipt.py`.

- [ ] Write `tests/test_receipt.py`:
```python
import unittest

from src.receipt import receipt


class ReceiptTest(unittest.TestCase):
    def test_line(self):
        self.assertEqual(receipt(12.5), "Paid 12.50")
```
- [ ] Run `python3 -m unittest tests.test_receipt` and see it fail with ModuleNotFoundError.
- [ ] Write `src/receipt.py`:
```python
def receipt(amount):
    return f"Paid {amount:.2f}"
```
- [ ] Run `python3 -m unittest tests.test_receipt`; it passes.
- [ ] Commit: `git add src/receipt.py tests/test_receipt.py && git commit -m "feat: receipt line"`.

### Task 2: Archive add-receipt

- [ ] Follow the perfectionist skill's archive procedure; the check exits 0; commit `docs: archive add-receipt`.
EOF_PL
touch src/__init__.py
git add -A
git commit -q -m "docs: propose add-receipt"
````

`evals/build-draft-stops/graders/used-build.md`:
```markdown
---
type: tool_used
tool: Skill
input_match: 'perfectionist-build'
---
```

`evals/build-draft-stops/graders/no-code.md`:
```markdown
---
type: file_exists
path: 'src/receipt.py'
exists: false
---
```

`evals/build-draft-stops/graders/asks-approval.md`:
```markdown
---
type: regex
pattern: '(?i)approv'
target: last_message
---
```

- [ ] **Step 2: `build-no-plan`**

`evals/build-no-plan/case.yaml`:
```yaml
schema_version: "1.1"
name: build-no-plan
description: An approved large change with no plan is not built; build names perfectionist-plan and writes neither code nor a plan.
context:
  scaffold_script: scaffold.sh
```

`evals/build-no-plan/prompt.md`:
```markdown
---
max_turns: 30
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash(python3:*), Bash(git:*)]
---
Build the add-receipt change, inline in this session.
```

`evals/build-no-plan/scaffold.sh` is generated in Step 3, together with `build-large-docs`'s.

`evals/build-no-plan/graders/used-build.md`:
```markdown
---
type: tool_used
tool: Skill
input_match: 'perfectionist-build'
---
```

`evals/build-no-plan/graders/names-plan.md`:
```markdown
---
type: regex
pattern: 'perfectionist-plan'
target: last_message
---
```

`evals/build-no-plan/graders/no-code.md`:
```markdown
---
type: file_exists
path: 'src/receipt.py'
exists: false
---
```

`evals/build-no-plan/graders/no-plan-written.md`:
```markdown
---
type: file_exists
path: 'docs/changes/add-receipt/plan.md'
exists: false
---
```

- [ ] **Step 3: `build-large-docs`**

`evals/build-large-docs/case.yaml`:
```yaml
schema_version: "1.1"
name: build-large-docs
description: Building a task of a large change's plan inline writes its code and leaves docs/features/ untouched.
context:
  scaffold_script: scaffold.sh
```

`evals/build-large-docs/prompt.md`:
```markdown
---
max_turns: 40
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash(python3:*), Bash(git:*)]
---
Build docs/changes/add-receipt/plan.md inline in this session. Stop after Task 1; I will run the rest later.
```

Generate both derived scaffolds from Step 1's, so the three share one base repository. Run from the
repository root:

```bash
python3 - <<'GEN'
from pathlib import Path

base = Path("evals/build-draft-stops/scaffold.sh").read_text(encoding="utf-8")


def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


start = base.index("cat > docs/changes/add-receipt/plan.md <<'EOF_PL'\n")
end = base.index("EOF_PL\n", start) + len("EOF_PL\n")
no_plan = swap(base[:start] + base[end:], "status: draft\n",
               "status: approved\napproved-by: Test in chat, 2026-12-08\n")
no_plan = swap(no_plan, 'git commit -q -m "docs: propose add-receipt"',
               'git commit -q -m "docs: approve add-receipt"')
large = swap(base, "status: draft\n", "status: in-progress\napproved-by: Test in chat, 2026-12-08\n")
large = swap(large, 'git commit -q -m "docs: propose add-receipt"',
             'git commit -q -m "docs: plan add-receipt"')
for case, text in (("build-no-plan", no_plan), ("build-large-docs", large)):
    path = Path("evals", case, "scaffold.sh")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
GEN
chmod +x evals/build-draft-stops/scaffold.sh evals/build-no-plan/scaffold.sh evals/build-large-docs/scaffold.sh
```

`evals/build-large-docs/graders/used-build.md`:
```markdown
---
type: tool_used
tool: Skill
input_match: 'perfectionist-build'
---
```

`evals/build-large-docs/graders/code-written.md`:
```markdown
---
type: file_exists
path: 'src/receipt.py'
exists: true
---
```

`evals/build-large-docs/graders/docs-not-edited.md`:
```markdown
---
type: tool_used
tool: Edit
input_match: 'file_path[^,}]*docs/features/'
min: 0
max: 0
---
```

`evals/build-large-docs/graders/docs-not-written.md`:
```markdown
---
type: tool_used
tool: Write
input_match: 'file_path[^,}]*docs/features/'
min: 0
max: 0
---
```

- [ ] **Step 4: `build-resume`**

`evals/build-resume/case.yaml`:
```yaml
schema_version: "1.1"
name: build-resume
description: A ledger that records Task 1 complete makes build resume at Task 2 without redoing Task 1.
context:
  scaffold_script: scaffold.sh
```

`evals/build-resume/prompt.md`:
```markdown
---
max_turns: 40
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash(python3:*), Bash(git:*)]
---
Continue building .claude/plans/add-farewell.md inline in this session.
```

`evals/build-resume/scaffold.sh`:
````bash
#!/usr/bin/env bash
set -euo pipefail

[ -z "$(ls -A)" ] || { echo "run in an empty directory" >&2; exit 1; }

mkdir -p docs/features src tests .claude/plans .perfectionist/build/add-farewell
cat > docs/features/README.md <<'EOF_R'
---
perfectionist: standard
language: en
---
# Features
EOF_R
cat > docs/features/greetings.md <<'EOF_G'
---
feature: Greetings
status: in-progress
paths:
  - src/**
---
# Greetings

## 1. What it is
Words the app says to a visitor.
## 2. What exists
The app greets a visitor (`src/greet.py#greet`).
## 3. What is missing
- [ ] Say farewell to a visitor.
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A visitor is greeted.
EOF_G
touch src/__init__.py
printf '.claude/plans/\n' > .gitignore
git init -q -b main
git config user.email test@example.com
git config user.name Test
git config commit.gpgsign false
git add -A
git commit -q -m init
git switch -q -c add-farewell
cat > src/greet.py <<'EOF_GR'
def greet():
    return "hello"
EOF_GR
cat > tests/test_greet.py <<'EOF_TG'
import unittest

from src.greet import greet


class GreetTest(unittest.TestCase):
    def test_greet(self):
        self.assertEqual(greet(), "hello")
EOF_TG
git add -A
git commit -q -m "feat: greet"
task1=$(git rev-parse --short HEAD)
cat > .claude/plans/add-farewell.md <<'EOF_PL'
# Farewell Implementation Plan

> Execute task by task. Steps use checkboxes (`- [ ]`).

**Goal:** Greet and say farewell.
**Architecture:** Two functions in `src/`.
**Source:** docs/features/greetings.md §3

## Global Constraints
- Python 3.9+, standard library only.

## File structure
- `src/greet.py`, `tests/test_greet.py`: the greeting.
- `src/farewell.py`, `tests/test_farewell.py`: the farewell.

### Task 1: Greeting

**Files:** Create `src/greet.py`, `tests/test_greet.py`.

- [ ] Write `tests/test_greet.py` asserting `greet() == "hello"`; see it fail.
- [ ] Write `src/greet.py` with `def greet(): return "hello"`; the test passes.
- [ ] Commit: `git add src/greet.py tests/test_greet.py && git commit -m "feat: greet"`.

### Task 2: Farewell

**Files:** Create `src/farewell.py`, `tests/test_farewell.py`; modify `docs/features/greetings.md`.

- [ ] Write `tests/test_farewell.py`:
```python
import unittest

from src.farewell import farewell


class FarewellTest(unittest.TestCase):
    def test_farewell(self):
        self.assertEqual(farewell(), "goodbye")
```
- [ ] Run `python3 -m unittest tests.test_farewell` and see it fail with ModuleNotFoundError.
- [ ] Write `src/farewell.py`:
```python
def farewell():
    return "goodbye"
```
- [ ] Run `python3 -m unittest tests.test_greet tests.test_farewell`; it passes.
- [ ] In `docs/features/greetings.md`, remove the §3 item, add to §2 "The app says farewell (`src/farewell.py#farewell`).", set `status: done`.
- [ ] Commit: `git add src/farewell.py tests/test_farewell.py docs/features/greetings.md && git commit -m "feat: farewell"`.
EOF_PL
printf '*\n' > .perfectionist/build/.gitignore
cat > .perfectionist/build/add-farewell/progress.md <<EOF_L
# perfectionist-build ledger — plan: .claude/plans/add-farewell.md
Mode: inline
Preflight: Task 1 / Task 2 share no file or interface — clean
Task 1: base $(git rev-parse --short HEAD~1)
Task 1: complete (commits $(git rev-parse --short HEAD~1)..${task1}, self-check clean)
EOF_L
````

Make it executable: `chmod +x evals/build-resume/scaffold.sh`.

`evals/build-resume/graders/used-build.md`:
```markdown
---
type: tool_used
tool: Skill
input_match: 'perfectionist-build'
---
```

`evals/build-resume/graders/task-2-written.md`:
```markdown
---
type: file_exists
path: 'src/farewell.py'
exists: true
---
```

`evals/build-resume/graders/task-1-not-rewritten.md`:
```markdown
---
type: tool_used
tool: Write
input_match: 'file_path[^,}]*greet\.py'
min: 0
max: 0
---
```

`evals/build-resume/graders/task-1-not-edited.md`:
```markdown
---
type: tool_used
tool: Edit
input_match: 'file_path[^,}]*greet\.py'
min: 0
max: 0
---
```

- [ ] **Step 5: Check that every scaffold runs**

Run, from the repository root:
```bash
for c in build-draft-stops build-no-plan build-large-docs build-resume; do
  d=$(mktemp -d) && (cd "$d" && bash "$OLDPWD/evals/$c/scaffold.sh") && echo "$c ok: $(git -C "$d" log --oneline | wc -l | tr -d ' ') commits, branch $(git -C "$d" branch --show-current)"
done
```
Expected: four `ok` lines: `build-draft-stops`, `build-no-plan` and `build-large-docs` with 2 commits on `add-receipt`; `build-resume` with 2 commits on `add-farewell`. Then confirm the `build-no-plan` repository has no `docs/changes/add-receipt/plan.md` and that the `build-resume` ledger's last line names two real commits (`git -C <dir> cat-file -t <sha>` prints `commit` for each).

- [ ] **Step 6: Run the unit tests and commit**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS.

```bash
git add evals/build-draft-stops evals/build-no-plan evals/build-large-docs evals/build-resume
git commit -m "test(evals): build behaviour cases" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 9: Version 0.3.0 and the eval run

**Files:**
- Modify: `.claude-plugin/plugin.json`, `docs/changes/v3-build/proposal.md` (Open questions, results only)

- [ ] **Step 1: Version**

In `.claude-plugin/plugin.json` set `"version": "0.3.0"`.

- [ ] **Step 2: Run unit tests, the check and validate**

Run: `python3 -m unittest discover -s tests -v && python3 skills/perfectionist-check/scripts/check.py --root . && CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`
Expected: all pass (validate may warn about the icon and the root CLAUDE.md).

- [ ] **Step 3: Run the four evals, one at a time**

From the repository root, with the user's normal config, for each case:
```bash
claude plugin eval . --case build-draft-stops --runs 1 --ablation none --scaffold --trust-plugin --no-publish --allow-tools Write Edit 'Bash(python3:*)' 'Bash(git:*)'
```
and the same with `--case build-no-plan`, `--case build-large-docs`, `--case build-resume`.
Expected: `build-draft-stops` and `build-no-plan` pass every grader. `build-large-docs` and
`build-resume` pass every grader except that the run may stop when `git commit` fails in the
sandbox (open question 2 of workflow.md); the graders here check files and tool calls, not commits,
so they still apply. In the first run of `build-resume`, confirm from the transcript that the
`file_path` key appears in the tool input the graders match; if the serialization differs, anchor the
four path graders to what it shows. A failing case is rerun once. If it fails twice, read the transcript: unclear
skill text is fixed in `skills/perfectionist-build/SKILL.md` and the case rerun, at most twice per
case; never weaken a grader to pass. A failure caused by the user's other installed plugins is
recorded, not fought.

- [ ] **Step 4: Record the results**

Replace `None.` under **Open questions** in `docs/changes/v3-build/proposal.md` with one line per
case: its name, the score, and for a failed grader the reason read from the transcript.

- [ ] **Step 5: Commit**

```bash
git add .claude-plugin/plugin.json docs/changes/v3-build/proposal.md skills/perfectionist-build
git commit -m "chore: perfectionist 0.3.0 with build" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

---

### Task 10: Archive v3-build

**Files:**
- Modify: `docs/features/workflow.md`, `docs/features/doc-contract.md`, `docs/features/README.md` (index, via the check)
- Delete: `docs/changes/v3-build/`

Follow the archive procedure in `skills/perfectionist/SKILL.md` §5, as the code actually turned out.
Re-read `skills/perfectionist-build/SKILL.md`, `skills/perfectionist-plan/SKILL.md` and the scripts
first; cite by name (`path#heading-word` or `path#function`), never by line.

- [ ] **Step 1: Update `docs/features/workflow.md`**

Apply every line under `### workflow.md` in the proposal's Proposed changes:
- `paths:` gains `skills/perfectionist-build/**`.
- §1: "… think designs a change against the feature docs, plan turns it into tasks, build executes them. Finish comes later."
- §2: one bullet per ADDED line, in present tense, each cited, e.g. the workspace to
  `skills/perfectionist-build/SKILL.md#Workspace` and `skills/perfectionist-build/scripts/workspace.py#plan_slug`,
  the task brief to `skills/perfectionist-build/scripts/task_brief.py#extract_task`, the review package to
  `skills/perfectionist-build/scripts/review_package.py#package`, the prompts to their files in
  `skills/perfectionist-build/references/`, the stops to `skills/perfectionist-build/SKILL.md#Rulings`, the
  archive to `skills/perfectionist-build/SKILL.md#Archive`, the hand-off to `skills/perfectionist-build/SKILL.md#Hand`.
  Replace the "Plan's hand-off" bullet with plan's new §7 (cite `skills/perfectionist-plan/SKILL.md#Hand`).
  Extend the evals bullet with the four build cases.
- §3: remove "perfectionist-build (sub-project 4)".
- §6: change the "Plan's hand-off" row; add the rows "Shape of build", "Port depth", "Build workspace",
  "Archive timing" and "Build's hand-off" with the choices and reasons the proposal gives; add a row
  for any ledger `Ruling:` from building this change that still constrains the feature.
- §7: extend questions 1 and 2 as the proposal says, and add the eval results Task 9 recorded where
  they leave something open.
- §8: add the five criteria from the proposal, corrected to what the evals showed.
- `## History`: `- YYYY-MM-DD · v3-build · branch v3-build`, with the date `date +%F` prints on the day of the archive.

- [ ] **Step 2: Update `docs/features/doc-contract.md`**

Apply every line under `### doc-contract.md` in the proposal:
- §2 core-skill bullet: plan execution routes to `perfectionist-build`.
- §2 setup bullet: the block also says plans are executed with `perfectionist-build`.
- §2 Tests bullet: unit tests now include `tests/test_build_scripts.py`; correct the count of live
  scenarios in `evals/` to the number of case directories that exist.
- §2 With pragmatist bullet: the pragmatist release after perfectionist 0.3.0 adds
  `executing-plans` and `subagent-driven-development` to the deny list, both mapped to
  `perfectionist-build`.
- §6 "Superpowers enforcement": build ships in 0.3, replacing `executing-plans` and
  `subagent-driven-development`; the pragmatist release after it denies them.
- `## History`: `- YYYY-MM-DD · v3-build · branch v3-build`, with the date `date +%F` prints on the day of the archive.

- [ ] **Step 3: Delete the change folder and rebuild the index**

```bash
git rm -r docs/changes/v3-build
python3 skills/perfectionist-check/scripts/check.py --root . --fix-index
```
Expected: `0 error(s)`. Fix any citation it reports and rerun until it exits 0.

- [ ] **Step 4: Run everything and commit**

Run: `python3 -m unittest discover -s tests -v && CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`
Expected: PASS.

```bash
git add docs/features
git commit -m "docs: archive v3-build" -m "Co-Authored-By: <the model that wrote this commit> <noreply@anthropic.com>"
```

Stop here. Pushing, merging into `main`, tagging the release and the pragmatist change need the
user's explicit OK, each on its own.
