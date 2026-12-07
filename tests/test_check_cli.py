import contextlib
import io
import os
import shutil
import unittest
from unittest import mock

from helpers import (FEATURE_DOC, README_STANDARD, git, git_init, load_check, make_repo,
                     run_check)

check = load_check()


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


class RichFrontmatterTest(unittest.TestCase):
    RICH = ("author:\n  name: Ann\ndescription: >\n  A long\n  description: with a colon\n"
            "tags:\n  - a\n  - b\n")

    def test_feature_doc_with_nested_and_block_values_is_checked_normally(self):
        doc = FEATURE_DOC.replace("---\nfeature:", f"---\n{self.RICH}feature:", 1)
        proc = run_check(repo(self, doc=doc))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        # and its citations are still checked
        proc = run_check(repo(self, doc=doc.replace("src/pay.py:1", "src/gone.py")))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("src/gone.py → no such file", proc.stdout)

    def test_readme_with_rich_frontmatter_is_a_valid_config(self):
        readme = README_STANDARD.replace("language: en\n", f"language: en\n{self.RICH}")
        proc = run_check(repo(self, readme=readme))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_project_format_parse_failure_warns_and_still_checks_citations(self):
        doc = "---\nfeature:\n  name: x\n---\n# Checkout\n\nSee `src/gone.py`.\n"
        proc = run_check(repo(self, doc=doc, readme=README_STANDARD.replace("standard", "project")))
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("warning: docs/features/checkout.md → invalid frontmatter →", proc.stdout)
        self.assertNotIn("error: docs/features/checkout.md → invalid frontmatter", proc.stdout)
        self.assertIn("error: docs/features/checkout.md:7 → src/gone.py → no such file", proc.stdout)

    def test_project_format_parse_failure_alone_exits_0(self):
        doc = "---\nfeature:\n  name: x\n---\n# Checkout\n"
        proc = run_check(repo(self, doc=doc, readme=README_STANDARD.replace("standard", "project")))
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_standard_format_parse_failure_is_an_error_and_citations_are_still_checked(self):
        doc = FEATURE_DOC.replace("feature: Checkout", "feature:\n  name: Checkout").replace(
            "src/pay.py:1", "src/gone.py")
        proc = run_check(repo(self, doc=doc))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("error: docs/features/checkout.md → invalid frontmatter →", proc.stdout)
        self.assertIn("src/gone.py → no such file", proc.stdout)


class CitationFalsePositiveTest(unittest.TestCase):
    def test_dart_import_uri_is_not_a_citation(self):
        doc = FEATURE_DOC.replace("`src/pay.py:1`", "`src/pay.py:1` and `package:gvo/app/x.dart`")
        proc = run_check(repo(self, doc=doc))
        self.assertEqual(proc.returncode, 0, proc.stdout)


class UnexpectedFailureTest(unittest.TestCase):
    def test_non_utf8_readme_is_not_a_crash_and_survives_fix_index(self):
        root = repo(self)
        path = os.path.join(root, "docs", "features", "README.md")
        with open(path, "ab") as fh:
            fh.write(b"\nCaf\xe9 notes\n")
        proc = run_check(root, "--fix-index")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        with open(path, "rb") as fh:
            self.assertIn(b"Caf\xe9 notes", fh.read())

    def test_broken_symlink_in_features_dir_is_a_doc_error(self):
        root = repo(self)
        os.symlink("nowhere.md", os.path.join(root, "docs", "features", "dangling.md"))
        proc = run_check(root)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("error: docs/features/dangling.md → cannot read → broken symlink", proc.stdout)

    def test_any_other_exception_prints_one_line_and_exits_2(self):
        root = repo(self)
        stderr = io.StringIO()
        with mock.patch.object(check, "run_checks", side_effect=RuntimeError("boom")), \
                contextlib.redirect_stderr(stderr):
            code = check.main(["--root", root])
        self.assertEqual(code, 2)
        self.assertEqual(stderr.getvalue().strip(), "check.py: unexpected error: RuntimeError: boom")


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
