"""Every skill's frontmatter keeps the contract: its name, and a description that scopes it."""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(ROOT, "skills")
EXPECTED = {"perfectionist", "perfectionist-setup", "perfectionist-check", "perfectionist-think",
            "perfectionist-plan"}
SCOPE = "`perfectionist:` key"
NOT_ELSEWHERE = "Does not apply in any other repository."


def read_frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    block = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not block:
        return {}
    out = {}
    for line in block.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            out[key.strip()] = value.strip()
    return out


class SkillContractTest(unittest.TestCase):
    def skills(self):
        return sorted(d for d in os.listdir(SKILLS_DIR)
                      if os.path.isfile(os.path.join(SKILLS_DIR, d, "SKILL.md")))

    def test_expected_skills_exist(self):
        self.assertTrue(EXPECTED <= set(self.skills()), EXPECTED - set(self.skills()))

    def test_name_matches_directory(self):
        for skill in self.skills():
            with self.subTest(skill=skill):
                meta = read_frontmatter(os.path.join(SKILLS_DIR, skill, "SKILL.md"))
                self.assertEqual(meta.get("name"), skill)

    def test_model_invocable_skills_are_scoped(self):
        for skill in self.skills():
            meta = read_frontmatter(os.path.join(SKILLS_DIR, skill, "SKILL.md"))
            if meta.get("disable-model-invocation") == "true":
                continue
            with self.subTest(skill=skill):
                self.assertIn(SCOPE, meta.get("description", ""))
                self.assertTrue(meta.get("description", "").endswith(NOT_ELSEWHERE), skill)

    def test_core_skill_routes_to_the_stages(self):
        with open(os.path.join(SKILLS_DIR, "perfectionist", "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("`perfectionist-think`", text)
        self.assertIn("`perfectionist-plan`", text)
        self.assertIn("approved-by:", text)


if __name__ == "__main__":
    unittest.main()
