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
