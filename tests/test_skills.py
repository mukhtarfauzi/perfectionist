"""Every skill's frontmatter keeps the contract: its name, and a description that scopes it."""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(ROOT, "skills")
EXPECTED = {"perfectionist", "perfectionist-setup", "perfectionist-check", "perfectionist-think",
            "perfectionist-plan", "perfectionist-build"}
SCOPE = "`perfectionist:` key"
NOT_ELSEWHERE = "Does not apply in any other repository."
BUILD_DIR = os.path.join(SKILLS_DIR, "perfectionist-build")
PROMPTS = ("implementer-prompt.md", "task-reviewer-prompt.md", "re-review-prompt.md",
           "final-reviewer-prompt.md")


def read_text(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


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
        self.assertIn("`perfectionist-build`", text)

    def test_setup_block_routes_to_build(self):
        self.assertIn("executed with `perfectionist-build`",
                      read_text(SKILLS_DIR, "perfectionist-setup", "SKILL.md"))

    def test_plan_hands_off_to_build(self):
        text = read_text(SKILLS_DIR, "perfectionist-plan", "SKILL.md")
        self.assertIn("`perfectionist-build`", text)
        self.assertNotIn("subagent-driven-development", text)
        self.assertNotIn("executing-plans", text)


class BuildFilesTest(unittest.TestCase):
    def test_prompts_forbid_subagents(self):
        for name in PROMPTS:
            with self.subTest(prompt=name):
                self.assertIn("You Do Not Dispatch Subagents", read_text(BUILD_DIR, "references", name))

    def test_prompts_carry_the_doc_rules(self):
        self.assertIn("[DOC_RULE]", read_text(BUILD_DIR, "references", "implementer-prompt.md"))
        self.assertIn("Part 3: Feature Docs",
                      read_text(BUILD_DIR, "references", "task-reviewer-prompt.md"))
        self.assertIn("[DOC_RULE]", read_text(BUILD_DIR, "references", "final-reviewer-prompt.md"))
        self.assertIn("[DOC_RULE]", read_text(BUILD_DIR, "references", "re-review-prompt.md"))
        self.assertIn("[DOC_RULE]", read_text(BUILD_DIR, "references", "task-reviewer-prompt.md"))

    def test_prompts_carry_the_global_constraints(self):
        for name in PROMPTS:
            with self.subTest(prompt=name):
                self.assertIn("[GLOBAL_CONSTRAINTS]", read_text(BUILD_DIR, "references", name))

    def test_superpowers_notice_is_kept(self):
        text = read_text(BUILD_DIR, "LICENSE-superpowers")
        self.assertIn("MIT License", text)
        self.assertIn("Copyright (c) 2025 Jesse Vincent", text)

    def test_skill_names_its_scripts_and_prompts(self):
        text = read_text(BUILD_DIR, "SKILL.md")
        for name in ("scripts/workspace.py", "scripts/task_brief.py", "scripts/review_package.py",
                     "LICENSE-superpowers") + tuple(f"references/{p}" for p in PROMPTS):
            with self.subTest(name=name):
                self.assertIn(name, text)
                self.assertTrue(os.path.exists(os.path.join(BUILD_DIR, name)), name)

    def test_skill_replaces_the_superpowers_executors(self):
        description = read_frontmatter(os.path.join(BUILD_DIR, "SKILL.md")).get("description", "")
        self.assertIn("executing-plans", description)
        self.assertIn("subagent-driven-development", description)


if __name__ == "__main__":
    unittest.main()
