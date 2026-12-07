import os
import shutil
import unittest

from helpers import git, git_init, load_check, make_repo

check = load_check()


class ParseCitationTest(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self, {"src/app.py": "a\nb\nc\n", "package.json": "{}\n"})

    def parse(self, token):
        return check.parse_citation(token, self.root)

    def test_paths_and_line_ranges(self):
        self.assertEqual(self.parse("src/app.py"), ("src/app.py", None, None))
        self.assertEqual(self.parse("src/app.py:2"), ("src/app.py", 2, 2))
        self.assertEqual(self.parse("src/app.py:1-3"), ("src/app.py", 1, 3))
        self.assertEqual(self.parse("package.json:1"), ("package.json", 1, 1))

    def test_missing_path_that_looks_like_a_file_is_still_a_citation(self):
        self.assertEqual(self.parse("legacy/old.ts"), ("legacy/old.ts", None, None))

    def test_tokens_that_are_not_citations(self):
        for token in [
            "mukhtarfauzi/perfectionist",   # owner/repo
            "origin/main",                  # branch
            "docs/changes/<name>/",         # placeholder
            "src/**",                       # glob
            "https://example.com/a.py",     # URL
            "/etc/hosts",                   # absolute path
            "two words/x.py",               # spaces
            "api.example.com:443",          # host:port
            "plain",                        # no slash, no line
            "package:gvo/app/x.dart",       # Dart import URI
            "package:gvo/app/x.dart:12",    # ... with a line suffix
        ]:
            with self.subTest(token=token):
                self.assertIsNone(self.parse(token))


class RepoIndexTest(unittest.TestCase):
    def test_files_directories_and_missing(self):
        index = check.RepoIndex(make_repo(self, {"src/a/b.py": "x\n", "top.txt": ""}))
        for rel in ("src/a/b.py", "src/a", "src", "top.txt", ".", "./src"):
            with self.subTest(rel=rel):
                self.assertTrue(index.exists(rel))
        for rel in ("src/a/c.py", "sr", "src/a/b.py/x"):
            with self.subTest(rel=rel):
                self.assertFalse(index.exists(rel))

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_ignored_file_does_not_count_in_a_git_repository(self):
        root = make_repo(self, {".gitignore": "gen/\n", "gen/out.py": "x\n", "src/a.py": "x\n"})
        git_init(root)
        index = check.RepoIndex(root)
        self.assertTrue(os.path.exists(os.path.join(root, "gen", "out.py")))
        self.assertFalse(index.exists("gen/out.py"))
        self.assertFalse(index.exists("gen"))
        self.assertTrue(index.exists("src/a.py"))

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_file_deleted_from_the_worktree_but_still_tracked_does_not_resolve(self):
        root = make_repo(self, {"src/a.py": "x\n"})
        git_init(root)
        os.remove(os.path.join(root, "src", "a.py"))
        self.assertEqual(check.check_citation(root, "src/a.py", None, None), "no such file")


class CheckCitationTest(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self, {"src/app.py": "a\nb\nc\n"})

    def test_resolving_citations(self):
        self.assertIsNone(check.check_citation(self.root, "src/app.py", None, None))
        self.assertIsNone(check.check_citation(self.root, "src/app.py", 1, 3))
        self.assertIsNone(check.check_citation(self.root, "src", None, None))

    def test_broken_citations(self):
        cases = [
            (("src/gone.py", None, None), "no such file"),
            (("src/app.py", 2, 9), "line 9 is past the end (3 lines)"),
            (("src/app.py", 3, 2), "invalid line range 3-2"),
            (("../outside.py", None, None), "points outside the repository"),
            (("src", 1, 1), "is a directory, so it has no lines"),
        ]
        for args, reason in cases:
            with self.subTest(args=args):
                self.assertEqual(check.check_citation(self.root, *args), reason)


class CitationErrorsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_ignored_generated_file_is_a_broken_citation(self):
        root = make_repo(self, {".gitignore": "gen/\n", "gen/out.py": "x\n"})
        git_init(root)
        self.assertEqual(
            check.citation_errors(root, "docs/features/x.md", ["See `gen/out.py`."], 0),
            ["docs/features/x.md:1 → gen/out.py → no such file"],
        )

    def test_fenced_blocks_are_the_escape_hatch(self):
        root = make_repo(self, {"src/app.py": "a\n"})
        lines = ["```text", "`user/project/gone.py`", "```", "~~~", "`also/gone.py`", "~~~",
                 "In prose: `src/app.py`."]
        self.assertEqual(check.citation_errors(root, "docs/features/x.md", lines, 0), [])


    def test_reports_doc_line_token_reason_and_skips_fences(self):
        root = make_repo(self, {"src/app.py": "a\nb\n"})
        lines = [
            "# Doc",
            "Gone: `src/gone.py`.",
            "```",
            "`src/also-gone.py`",
            "```",
            "Fine: `src/app.py:2`.",
        ]
        self.assertEqual(
            check.citation_errors(root, "docs/features/x.md", lines, 0),
            ["docs/features/x.md:2 → src/gone.py → no such file"],
        )


class SymbolCitationTest(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self, {
            "src/pay.py": "RETRIES = 3\n\n\nclass Gateway:\n    def charge(self):\n        pass\n",
            "docs/guide.md": "# Guide\n\n## Install\n",
        })

    def errors(self, *lines):
        return check.citation_errors(self.root, "docs/features/x.md", list(lines), 0)

    def test_symbol_present_resolves(self):
        self.assertEqual(self.errors("`src/pay.py#RETRIES`", "`src/pay.py#Gateway.charge`"), [])

    def test_symbol_gone_is_an_error(self):
        self.assertEqual(
            self.errors("`src/pay.py#refund`"),
            ["docs/features/x.md:1 → src/pay.py#refund → no 'refund' in the file"],
        )

    def test_symbol_is_a_whole_word(self):
        self.assertEqual(
            self.errors("`src/pay.py#RETRIE`"),
            ["docs/features/x.md:1 → src/pay.py#RETRIE → no 'RETRIE' in the file"],
        )

    def test_every_dotted_part_must_appear(self):
        self.assertEqual(
            self.errors("`src/pay.py#Gateway.refund`"),
            ["docs/features/x.md:1 → src/pay.py#Gateway.refund → no 'refund' in the file"],
        )

    def test_markdown_heading_word_is_case_insensitive(self):
        self.assertEqual(self.errors("`docs/guide.md#install`"), [])

    def test_symbol_on_a_missing_file_is_no_such_file(self):
        self.assertEqual(
            self.errors("`src/gone.py#pay`"),
            ["docs/features/x.md:1 → src/gone.py#pay → no such file"],
        )

    def test_non_identifier_anchor_checks_the_path_only(self):
        self.assertEqual(self.errors("`docs/guide.md#2-install`"), [])
        self.assertEqual(
            self.errors("`docs/gone.md#2-install`"),
            ["docs/features/x.md:1 → docs/gone.md#2-install → no such file"],
        )

    def test_symbol_with_line_suffix_is_not_a_citation(self):
        self.assertEqual(self.errors("`src/gone.py#pay:3`"), [])


class DoubleBacktickTest(unittest.TestCase):
    def test_double_backtick_span_is_never_a_citation(self):
        root = make_repo(self, {"src/app.py": "a\n"})
        lines = ["Setup adds ``.github/scripts/check.py`` and ``src/new.py``; `src/app.py` is real."]
        self.assertEqual(check.citation_errors(root, "docs/features/x.md", lines, 0), [])


if __name__ == "__main__":
    unittest.main()
