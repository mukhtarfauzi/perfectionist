import unittest

from helpers import load_check, make_repo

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
        ]:
            with self.subTest(token=token):
                self.assertIsNone(self.parse(token))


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


if __name__ == "__main__":
    unittest.main()
