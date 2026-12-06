import json
import os
import subprocess
import sys
import unittest

from helpers import FEATURE_DOC, README_STANDARD, REMIND, make_repo


class RemindTest(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self, {
            "docs/features/README.md": README_STANDARD,
            "docs/features/checkout.md": FEATURE_DOC,
            "src/pay.py": "pay()\n",
            "lib/other.py": "",
        })
        self.state_dir = make_repo(self, {})

    def run_hook(self, rel=None, session="s1", raw=None, root=None):
        payload = raw if raw is not None else json.dumps({
            "session_id": session,
            "cwd": root or self.root,
            "hook_event_name": "PostToolUse",
            "tool_name": "Edit",
            "tool_input": {"file_path": os.path.join(root or self.root, rel)},
        })
        proc = subprocess.run([sys.executable, REMIND], input=payload, capture_output=True,
                              text=True, env=dict(os.environ, TMPDIR=self.state_dir))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        if not proc.stdout.strip():
            return None
        return json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_reminds_once_per_feature_per_session(self):
        self.assertEqual(
            self.run_hook("src/pay.py"),
            "`src/pay.py` belongs to feature `Checkout`; update `docs/features/checkout.md` "
            "in this commit if behaviour changed.",
        )
        self.assertIsNone(self.run_hook("src/pay.py"))
        self.assertIsNotNone(self.run_hook("src/pay.py", session="s2"))

    def test_unowned_file_is_silent(self):
        self.assertIsNone(self.run_hook("lib/other.py"))

    def test_editing_the_doc_itself_is_silent(self):
        # The doc's own paths cover docs/**, so only the guard in remind.py keeps this silent.
        root = make_repo(self, {
            "docs/features/README.md": README_STANDARD,
            "docs/features/checkout.md": FEATURE_DOC.replace("  - src/**", "  - src/**\n  - docs/**"),
            "docs/changes/x/proposal.md": "# x\n",
        })
        self.assertIsNone(self.run_hook("docs/features/checkout.md", root=root))
        self.assertIsNone(self.run_hook("docs/changes/x/proposal.md", root=root))

    def test_project_not_set_up_is_silent(self):
        other = make_repo(self, {"docs/features/README.md": "# Features\n", "src/pay.py": ""})
        self.assertIsNone(self.run_hook("src/pay.py", root=other))

    def test_bad_input_fails_open(self):
        self.assertIsNone(self.run_hook(raw="not json"))


if __name__ == "__main__":
    unittest.main()
