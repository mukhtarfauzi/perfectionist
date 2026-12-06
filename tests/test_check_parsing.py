import unittest

from helpers import load_check

check = load_check()


class FrontmatterTest(unittest.TestCase):
    def test_text_without_frontmatter(self):
        self.assertEqual(check.parse_frontmatter("# Title\n"), (None, 0))

    def test_scalars_comments_and_lists(self):
        text = (
            "---\n"
            "feature: Checkout\n"
            "status: done   # proposed · done\n"
            "# a whole-line comment\n"
            "paths:\n"
            "  - apps/web/**\n"
            "  - 'api/**'\n"
            "features: [checkout, auth (new)]\n"
            "---\n"
            "# Checkout\n"
        )
        meta, body_start = check.parse_frontmatter(text)
        self.assertEqual(meta, {
            "feature": "Checkout",
            "status": "done",
            "paths": ["apps/web/**", "api/**"],
            "features": ["checkout", "auth (new)"],
        })
        self.assertEqual(text.split("\n")[body_start], "# Checkout")

    def test_hash_inside_double_quoted_value_is_kept(self):
        meta, _ = check.parse_frontmatter('---\nfeature: "Issue #12 tracker"\n---\n')
        self.assertEqual(meta, {"feature": "Issue #12 tracker"})

    def test_hash_inside_single_quoted_list_item_is_kept(self):
        meta, _ = check.parse_frontmatter("---\npaths:\n  - 'a #b/**'\n---\n")
        self.assertEqual(meta, {"paths": ["a #b/**"]})

    def test_unquoted_trailing_comment_is_stripped(self):
        meta, _ = check.parse_frontmatter("---\nstatus: done   # note\nfeature: Fix #42\n---\n")
        self.assertEqual(meta, {"status": "done", "feature": "Fix"})

    def test_unclosed_block(self):
        with self.assertRaises(check.FrontmatterError):
            check.parse_frontmatter("---\nfeature: x\n")

    def test_nested_mapping_is_rejected(self):
        with self.assertRaises(check.FrontmatterError):
            check.parse_frontmatter("---\nfeature:\n  name: x\n---\n")

    def test_list_item_without_key(self):
        with self.assertRaises(check.FrontmatterError):
            check.parse_frontmatter("---\n- x\n---\n")


class GlobTest(unittest.TestCase):
    def match(self, pattern, path):
        return bool(check.glob_to_regex(pattern).match(path))

    def test_star_stays_within_a_segment(self):
        self.assertTrue(self.match("src/*.py", "src/a.py"))
        self.assertFalse(self.match("src/*.py", "src/x/a.py"))

    def test_double_star_spans_segments(self):
        self.assertTrue(self.match("src/**", "src/a/b/c.py"))
        self.assertTrue(self.match("src/**/test.py", "src/test.py"))
        self.assertTrue(self.match("src/**/test.py", "src/a/b/test.py"))
        self.assertTrue(self.match("**/*.py", "a.py"))
        self.assertFalse(self.match("src/**", "lib/a.py"))

    def test_other_characters_are_literal(self):
        self.assertTrue(self.match("a+b/c.py", "a+b/c.py"))
        self.assertFalse(self.match("a.py", "axpy"))


if __name__ == "__main__":
    unittest.main()
