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

    def test_non_utf8_diff_still_packages(self):
        root, base, _ = self.commits()
        with open(os.path.join(root, "src", "latin.txt"), "wb") as fh:
            fh.write(b"caf\xe9\n")
        git(root, "add", "-A")
        git(root, "commit", "-m", "feat: latin-1 file")
        out = os.path.join(root, "package.diff")
        proc = run_build("review_package.py", root, self.PLAN_PATH, base, rev(root), out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(os.path.exists(out))
        self.assertIn("feat: latin-1 file", read(out))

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


if __name__ == "__main__":
    unittest.main()
