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

    def test_nested_mapping_under_a_key_it_uses_is_rejected(self):
        with self.assertRaises(check.FrontmatterError):
            check.parse_frontmatter("---\nfeature:\n  name: x\n---\n")

    def test_paths_that_is_neither_list_nor_string_is_rejected(self):
        for block in ("paths:\n  a: b\n", "paths: {a: b}\n", "paths: >\n  src/**\n", "paths: |\n  src/**\n"):
            with self.subTest(block=block):
                with self.assertRaises(check.FrontmatterError):
                    check.parse_frontmatter(f"---\nfeature: x\n{block}---\n")

    def test_paths_as_a_plain_string_is_accepted(self):
        meta, _ = check.parse_frontmatter("---\npaths: src/**\n---\n")
        self.assertEqual(meta["paths"], "src/**")

    def test_nested_map_under_an_unknown_key_is_skipped(self):
        text = "---\nauthor:\n  name: Ann\n  feature: not-this-one\nfeature: Checkout\nstatus: done\n---\nbody\n"
        meta, body_start = check.parse_frontmatter(text)
        self.assertEqual(meta["feature"], "Checkout")
        self.assertEqual(meta["status"], "done")
        self.assertNotIn("name", meta)
        self.assertEqual(text.split("\n")[body_start], "body")

    def test_block_scalars_under_an_unknown_key_are_skipped(self):
        for indicator in (">", "|", ">-", "|+"):
            with self.subTest(indicator=indicator):
                text = (f"---\ndescription: {indicator}\n  Line one: with a colon\n"
                        "  - looks like an item\n\n  paths: nope\nfeature: X\npaths:\n  - a/**\n---\n")
                meta, _ = check.parse_frontmatter(text)
                self.assertEqual(meta["feature"], "X")
                self.assertEqual(meta["paths"], ["a/**"])

    def test_list_under_an_unknown_key_is_skipped(self):
        meta, _ = check.parse_frontmatter(
            "---\ntags:\n  - a\n  - b\nlinks:\n- c\nfeature: X\n---\n")
        self.assertEqual(meta["feature"], "X")
        self.assertNotIn("paths", meta)

    def test_multiline_flow_list_under_an_unknown_key_is_skipped(self):
        meta, _ = check.parse_frontmatter("---\ntags: [a,\n  b]\nfeature: X\n---\n")
        self.assertEqual(meta["feature"], "X")

    def test_error_carries_where_the_body_starts(self):
        text = "---\nfeature:\n  name: x\n---\nbody\n"
        with self.assertRaises(check.FrontmatterError) as ctx:
            check.parse_frontmatter(text)
        self.assertEqual(text.split("\n")[ctx.exception.body_start], "body")
        with self.assertRaises(check.FrontmatterError) as ctx:
            check.parse_frontmatter("---\nfeature: x\n")
        self.assertEqual(ctx.exception.body_start, 0)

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

    def test_trailing_slash_means_everything_below(self):
        self.assertTrue(self.match("src/checkout/", "src/checkout/a.py"))
        self.assertTrue(self.match("src/checkout/", "src/checkout/deep/b.py"))
        self.assertFalse(self.match("src/checkout/", "src/checkout2/a.py"))

    def test_leading_dot_slash_is_ignored(self):
        self.assertTrue(self.match("./src/a.py", "src/a.py"))
        self.assertTrue(self.match("./src/", "src/x/a.py"))

    def test_other_characters_are_literal(self):
        self.assertTrue(self.match("a+b/c.py", "a+b/c.py"))
        self.assertFalse(self.match("a.py", "axpy"))


if __name__ == "__main__":
    unittest.main()
