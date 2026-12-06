import os
import unittest

from helpers import FEATURE_DOC, README_STANDARD, make_repo, run_check

INDEX = (
    "<!-- perfectionist-index:start -->\n"
    "| Feature | Doc | Status | Code |\n"
    "|---|---|---|---|\n"
    "| Checkout | checkout.md | done | src/** |\n"
    "<!-- perfectionist-index:end -->"
)


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self, {
            "docs/features/README.md": README_STANDARD + "\nIntro text.\n",
            "docs/features/checkout.md": FEATURE_DOC,
            "src/pay.py": "pay()\n",
        })
        self.readme = os.path.join(self.root, "docs", "features", "README.md")

    def read(self, path=None):
        with open(path or self.readme, encoding="utf-8") as fh:
            return fh.read()

    def test_missing_index_warns_and_changes_nothing(self):
        proc = run_check(self.root)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("index is out of date; run with --fix-index", proc.stdout)
        self.assertNotIn("perfectionist-index", self.read())

    def test_fix_index_inserts_under_the_title_and_keeps_text(self):
        run_check(self.root, "--fix-index")
        self.assertEqual(
            self.read(),
            "---\nperfectionist: standard\nlanguage: en\n---\n# Features\n\n"
            + INDEX + "\n\nIntro text.\n",
        )
        self.assertNotIn("index is out of date", run_check(self.root).stdout)

    def test_fix_index_rewrites_only_between_markers(self):
        run_check(self.root, "--fix-index")
        doc = os.path.join(self.root, "docs", "features", "checkout.md")
        with open(doc, "w", encoding="utf-8") as fh:
            fh.write(FEATURE_DOC.replace("status: done", "status: retired"))
        self.assertIn("index is out of date", run_check(self.root).stdout)
        run_check(self.root, "--fix-index")
        self.assertIn("| Checkout | checkout.md | retired | src/** |", self.read())
        self.assertTrue(self.read().endswith("\n\nIntro text.\n"))


    def test_lone_start_marker_is_a_config_error_and_nothing_is_rewritten(self):
        broken = README_STANDARD + "<!-- perfectionist-index:start -->\nold\n"
        with open(self.readme, "w", encoding="utf-8") as fh:
            fh.write(broken)
        proc = run_check(self.root, "--fix-index")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("index markers are broken", proc.stderr)
        self.assertEqual(self.read(), broken)

    def test_end_marker_before_start_marker_is_a_config_error(self):
        broken = (README_STANDARD + "<!-- perfectionist-index:end -->\n"
                  "<!-- perfectionist-index:start -->\n")
        with open(self.readme, "w", encoding="utf-8") as fh:
            fh.write(broken)
        proc = run_check(self.root, "--fix-index")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("index markers are broken", proc.stderr)
        self.assertEqual(self.read(), broken)


if __name__ == "__main__":
    unittest.main()
