import shutil
import unittest

from helpers import FEATURE_DOC, README_STANDARD, git, git_init, make_repo, run_check


def repo(testcase, doc=FEATURE_DOC, readme=README_STANDARD, extra=None):
    files = {
        "docs/features/README.md": readme,
        "docs/features/checkout.md": doc,
        "src/pay.py": "pay()\n",
    }
    files.update(extra or {})
    return make_repo(testcase, files)


class ExitCodeTest(unittest.TestCase):
    def test_clean_repo_exits_0(self):
        proc = run_check(repo(self))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("0 error(s)", proc.stdout)

    def test_not_set_up_exits_2(self):
        proc = run_check(make_repo(self, {"src/pay.py": "pay()\n"}))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("perfectionist-setup", proc.stderr)

    def test_readme_without_key_exits_2(self):
        self.assertEqual(run_check(repo(self, readme="# Features\n")).returncode, 2)

    def test_unknown_format_exits_2(self):
        readme = README_STANDARD.replace("standard", "strict")
        self.assertEqual(run_check(repo(self, readme=readme)).returncode, 2)

    def test_unknown_argument_exits_2(self):
        self.assertEqual(run_check(repo(self), "--bogus").returncode, 2)


class FeatureDocTest(unittest.TestCase):
    def assertError(self, doc, expected, readme=README_STANDARD):
        proc = run_check(repo(self, doc=doc, readme=readme))
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn(expected, proc.stdout)
        return proc

    def test_broken_citation(self):
        self.assertError(
            FEATURE_DOC.replace("src/pay.py:1", "src/pay.py:5"),
            "error: docs/features/checkout.md:12 → src/pay.py:5 → line 5 is past the end (1 line)",
        )

    def test_missing_section(self):
        self.assertError(FEATURE_DOC.replace("## 7. Open questions\n", ""), "missing section(s) §7")

    def test_unknown_status(self):
        self.assertError(FEATURE_DOC.replace("status: done", "status: shipped"),
                         "status 'shipped' is not one of")

    def test_invalid_frontmatter(self):
        self.assertError(FEATURE_DOC.replace("---\n# Checkout", "# Checkout"), "invalid frontmatter")

    def test_project_format_checks_citations_only(self):
        proc = self.assertError(
            "# Checkout\n\nSee `src/gone.py`.\n",
            "src/gone.py → no such file",
            readme=README_STANDARD.replace("standard", "project"),
        )
        self.assertNotIn("missing section", proc.stdout)
        self.assertNotIn("frontmatter", proc.stdout)


class WarningTest(unittest.TestCase):
    def test_unmatched_glob_warns_and_passes(self):
        proc = run_check(repo(self, doc=FEATURE_DOC.replace("  - src/**", "  - lib/**")))
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("warning: docs/features/checkout.md → paths: lib/** matches no file", proc.stdout)

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_change_folder_on_default_branch_warns(self):
        root = repo(self, extra={"docs/changes/add-x/proposal.md": "# Add x\n"})
        git_init(root)
        proc = run_check(root)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn(
            "warning: docs/changes/add-x/ is on the default branch 'main' (0 days old)", proc.stdout
        )

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_change_folder_on_its_own_branch_is_quiet(self):
        root = repo(self, extra={"docs/changes/add-x/proposal.md": "# Add x\n"})
        git_init(root)
        git(root, "switch", "-c", "add-x")
        self.assertNotIn("docs/changes", run_check(root).stdout)


if __name__ == "__main__":
    unittest.main()
