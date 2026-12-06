# perfectionist v1 — document contract: Implementation Plan

> **For agentic workers:** Execute task by task, in order. Each task ends with a commit. Steps use
> checkbox (`- [ ]`) syntax for tracking. perfectionist's own build stage does not exist yet
> (sub-project 4), so this plan is run with an ordinary subagent-per-task loop or inline.

**Goal:** Ship sub-project 1 of `proposal.md`: the `perfectionist`, `perfectionist-setup` and
`perfectionist-check` skills, `check.py`, the reminder hook, and the pragmatist integration, as an
installable Claude Code plugin and `npx skills` package.

**Architecture:** Everything that matters is a skill (Markdown) plus one standard-library Python
script, `skills/perfectionist-check/scripts/check.py`, which holds all parsing logic (frontmatter,
globs, citations, index). The PostToolUse hook `hooks/remind.py` imports `check.py` by file path
instead of duplicating that logic. pragmatist gains a `Skill` branch in its existing `guard.py` and a
dependency on this plugin.

**Tech Stack:** Python 3.9+ standard library (`unittest`, `argparse`, `subprocess`, `re`), Claude
Code plugin manifests, GitHub Actions.

## Global Constraints

- Python **3.9+**, **standard library only**, for `check.py`, `remind.py` and every test. No `pip install`.
- All repository content is in English (`language: en`).
- v1 ships three skills, named exactly `perfectionist`, `perfectionist-setup`, `perfectionist-check`.
  `-think`, `-plan`, `-build`, `-finish` are sub-projects 2–5: do not create them.
- `perfectionist-setup` carries `disable-model-invocation: true`.
- `check.py` exit codes: `0` clean or warnings only · `1` errors · `2` usage or config error.
  Problem lines read `doc:line → token → reason`.
- The hook fails open: it always exits 0 and prints nothing on any error.
- License MIT. Repository `mukhtarfauzi/perfectionist`.
- **Never create the GitHub repository, push, or merge into `main` without the user's explicit OK.**
- Never set `status: approved` in `proposal.md`; only the user does.
- Never edit third-party skills (superpowers and others).
- Every commit message ends with the trailer
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (shown in each commit step as a second `-m`).
- Run the unit tests from the repository root with `python3 -m unittest discover -s tests -v`.

## Refinements to the proposal (already applied to `proposal.md`)

Writing this plan surfaced six gaps. `proposal.md` has been corrected in place to match:

1. **Citation detection.** A token must also *look like a repository path* (first segment exists, or
   it has `/` and a file extension), and tokens containing `* ? < > { } [ ] $ |` are not citations.
   Otherwise `owner/repo`, branch names, globs and `<placeholders>` fail the check. A directory is a
   valid target when no line is given.
2. **What is checked.** Only `docs/features/*.md` except the README. Proposals cite code that does
   not exist yet.
3. **`project` format.** Frontmatter is optional and sections and status are not checked; citations
   and `paths:` globs are.
4. **Stale index** is a warning without `--fix-index`.
5. **Superpowers enforcement follows the stages.** Denying `brainstorming` before `perfectionist-think`
   exists would leave no workflow. v1 ships the guard mechanism with an empty deny list; each stage
   sub-project adds its entry. Until then the CLAUDE.md block routes other workflow skills' output
   into perfectionist's locations (superpowers lets a user preference override its paths).
6. **CI step offered by setup** copies `check.py` into the project (`.github/scripts/`), so CI runs
   offline and reviewable instead of downloading it.

## File structure

```
perfectionist/
├── .claude-plugin/
│   ├── plugin.json                    plugin manifest (Task 1)
│   └── marketplace.json               single-plugin marketplace (Task 1)
├── .github/workflows/ci.yml           unit tests on 3.9 and 3.13, plugin validate (Task 11)
├── .gitignore                         (Task 1)
├── CLAUDE.md                          dogfood block (Task 12)
├── LICENSE                            MIT (Task 1)
├── README.md                          install and quick start (Task 1)
├── docs/features/README.md            dogfood config + index (Task 12)
├── hooks/
│   ├── hooks.json                     PostToolUse registration (Task 7)
│   └── remind.py                      reminder hook (Task 7)
├── skills/
│   ├── perfectionist/
│   │   ├── SKILL.md                   core: setup check, routing, rules, archive (Task 8)
│   │   └── references/
│   │       ├── feature-doc.md         feature doc template + section guide (Task 8)
│   │       └── proposal.md            proposal template + guide (Task 8)
│   ├── perfectionist-check/
│   │   ├── SKILL.md                   how to run and fix (Task 9)
│   │   └── scripts/check.py           the checker (Tasks 2–6)
│   └── perfectionist-setup/
│       └── SKILL.md                   once-per-project setup (Task 10)
└── tests/
    ├── helpers.py                     temp repos, fixtures, script loaders (Task 2)
    ├── test_check_parsing.py          frontmatter + globs (Task 2)
    ├── test_check_citations.py        citations (Task 3)
    ├── test_check_cli.py              doc checks, exit codes, warnings (Tasks 4–5)
    ├── test_check_index.py            index (Task 6)
    ├── test_remind.py                 hook (Task 7)
    └── behaviour/run.py               live skill scenarios, run by hand (Task 12)
```

Part B changes the pragmatist repository (Tasks 13–14). Part C archives this change (Task 15) and
publishes (Task 16).

---

# Part A — the perfectionist repository

### Task 1: Plugin scaffold

**Files:**
- Create: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.gitignore`, `LICENSE`, `README.md`

**Interfaces:**
- Produces: a plugin named `perfectionist` that `claude plugin validate .` accepts.

- [ ] **Step 1: Confirm the branch and the proposal status**

Run: `cd ~/perfectionist && git branch --show-current && head -4 docs/changes/v1-doc-contract/proposal.md`
Expected: branch `v1-doc-contract`; `status: approved`. If the status is still `draft`, stop and ask
the user to approve it (they set it, not you).

- [ ] **Step 2: Write `.claude-plugin/plugin.json`**

```json
{
  "$schema": "https://json.schemastore.org/claude-code-plugin-manifest.json",
  "name": "perfectionist",
  "version": "0.1.0",
  "description": "Living per-feature documentation: one doc per feature, corrected in place, cited against the code, with proposals for large changes.",
  "author": {
    "name": "Mukhtar Fauzi",
    "url": "https://github.com/mukhtarfauzi"
  },
  "homepage": "https://github.com/mukhtarfauzi/perfectionist",
  "repository": "https://github.com/mukhtarfauzi/perfectionist",
  "license": "MIT",
  "keywords": ["documentation", "specs", "feature-docs", "workflow"]
}
```

- [ ] **Step 3: Write `.claude-plugin/marketplace.json`**

```json
{
  "$schema": "https://json.schemastore.org/claude-code-marketplace.json",
  "name": "perfectionist",
  "description": "perfectionist: living per-feature documentation for coding agents.",
  "owner": {
    "name": "Mukhtar Fauzi",
    "url": "https://github.com/mukhtarfauzi"
  },
  "plugins": [
    {
      "name": "perfectionist",
      "source": "./",
      "description": "Living per-feature documentation: one doc per feature, corrected in place, cited against the code.",
      "category": "productivity"
    }
  ]
}
```

- [ ] **Step 4: Write `.gitignore` and copy the license**

`.gitignore`:
```
__pycache__/
*.pyc
.claude/plans/
```

Run: `cp ~/claude-harness/LICENSE LICENSE && head -3 LICENSE`
Expected: `MIT License` and a `Copyright (c) 2026 Mukhtar Fauzi` line.

- [ ] **Step 5: Write `README.md`**

````markdown
# perfectionist

Coding agents write a new document for every discussion, and nothing keeps those documents true.
perfectionist keeps **one living document per feature** in `docs/features/`. It is corrected in place
when the code changes, every claim about code cites the file it describes, and a check script fails
when a citation stops resolving. Large changes are proposed in `docs/changes/<name>/` and merged into
the feature docs when done.

## Install

As a Claude Code plugin:

```
/plugin marketplace add mukhtarfauzi/perfectionist
/plugin install perfectionist@perfectionist
```

As plain skills, for Claude Code or other agents:

```bash
npx skills add mukhtarfauzi/perfectionist
```

The reminder hook comes with the plugin only.

## Use

1. In a project, type `/perfectionist:perfectionist-setup` (plugin) or `/perfectionist-setup`
   (skills). It asks two questions at most and never moves existing documents.
2. Work as usual. The `perfectionist` skill decides whether a change is small (edit the feature doc)
   or large (write a proposal), and keeps the docs true.
3. Run the check, locally or in CI:

```bash
python3 skills/perfectionist-check/scripts/check.py --root . --fix-index
```

## Status

v0.1 ships the document contract: formats, setup, check, the archive procedure and the reminder hook.
The think, plan, build and finish workflow stages come next.

## License

MIT
````

- [ ] **Step 6: Validate**

Run: `claude plugin validate .`
Expected: passes. A warning that the plugin has no skills yet is fine.

- [ ] **Step 7: Commit**

```bash
git add .claude-plugin .gitignore LICENSE README.md
git commit -m "chore: scaffold the perfectionist plugin" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: `check.py` — frontmatter and globs

**Files:**
- Create: `skills/perfectionist-check/scripts/check.py`
- Create: `tests/helpers.py`
- Test: `tests/test_check_parsing.py`

**Interfaces:**
- Produces in `check.py`:
  - constants `README`, `FEATURES_DIR`, `CHANGES_DIR`, `FORMATS`, `STATUSES`, `REQUIRED_SECTIONS`, `INDEX_START`, `INDEX_END`
  - `class FrontmatterError(ValueError)`, `class ConfigError(ValueError)`
  - `parse_frontmatter(text: str) -> tuple[Optional[dict], int]` — `(None, 0)` without frontmatter; else `(data, body_start)` with `body_start` the 0-based index of the first body line. Values are `str` or `list[str]`. Raises `FrontmatterError`.
  - `glob_to_regex(pattern: str) -> re.Pattern`
- Produces in `tests/helpers.py`: `ROOT`, `CHECK`, `REMIND`, `README_STANDARD`, `FEATURE_DOC`, `write_files(root, files)`, `make_repo(testcase, files) -> str`, `git(root, *args)`, `git_init(root, branch="main")`, `load_check()`, `run_check(root, *args) -> CompletedProcess`.

- [ ] **Step 1: Write `tests/helpers.py`**

```python
"""Shared test helpers: throwaway repositories and the scripts under test."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = os.path.join(ROOT, "skills", "perfectionist-check", "scripts", "check.py")
REMIND = os.path.join(ROOT, "hooks", "remind.py")

README_STANDARD = """---
perfectionist: standard
language: en
---
# Features
"""

# Line 12 is "Payment lives in `src/pay.py:1`." — tests rely on that number.
FEATURE_DOC = """---
feature: Checkout
status: done
paths:
  - src/**
---
# Checkout

## 1. What it is
Lets a shopper pay for the cart.
## 2. What exists
Payment lives in `src/pay.py:1`.
## 3. What is missing
## 6. Decisions
## 7. Open questions
None.
## 8. Acceptance criteria
- A shopper can pay with a card.
"""


def write_files(root: str, files: dict) -> None:
    for rel, content in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)


def make_repo(testcase: unittest.TestCase, files: dict) -> str:
    """Create a temp directory holding files ({relative path: content}); removed after the test."""
    tmp = tempfile.TemporaryDirectory()
    testcase.addCleanup(tmp.cleanup)
    write_files(tmp.name, files)
    return os.path.realpath(tmp.name)


def git(root: str, *args: str) -> None:
    subprocess.run(["git", "-C", root, "-c", "core.hooksPath=/dev/null", *args],
                   check=True, capture_output=True)


def git_init(root: str, branch: str = "main") -> None:
    git(root, "init", "-b", branch)
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "config", "commit.gpgsign", "false")
    git(root, "add", "-A")
    git(root, "commit", "-m", "init")


def load_check():
    """Import check.py as a module; it is a script, not a package."""
    spec = importlib.util.spec_from_file_location("perfectionist_check", CHECK)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run_check(root: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, CHECK, "--root", root, *args],
                          capture_output=True, text=True)
```

- [ ] **Step 2: Write the failing tests `tests/test_check_parsing.py`**

```python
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
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: ERROR — `FileNotFoundError` for `check.py` while loading.

- [ ] **Step 4: Create `skills/perfectionist-check/scripts/check.py`**

```python
#!/usr/bin/env python3
"""perfectionist-check: verify feature docs against the code they cite, and keep the index current.

Usage: python3 check.py [--root DIR] [--fix-index]

Exit codes: 0 clean or warnings only · 1 errors · 2 usage or configuration error.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from typing import Iterator, Optional

__version__ = "0.1.0"

README = "docs/features/README.md"
FEATURES_DIR = "docs/features"
CHANGES_DIR = "docs/changes"
FORMATS = ("standard", "project")
STATUSES = ("proposed", "in-progress", "done", "retired")
REQUIRED_SECTIONS = (1, 2, 3, 6, 7, 8)
INDEX_START = "<!-- perfectionist-index:start -->"
INDEX_END = "<!-- perfectionist-index:end -->"


class FrontmatterError(ValueError):
    """A frontmatter block exists but is malformed."""


class ConfigError(ValueError):
    """The project is not set up, or its config is invalid."""


# --- frontmatter: a small YAML subset (scalars, [flow, lists], "- block" lists) ---

def _scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[Optional[dict], int]:
    """Return (data, body_start); body_start is the 0-based index of the first body line.

    data is None when the text does not open with a frontmatter block.
    """
    lines = text.split("\n")
    if lines[0].strip() != "---":
        return None, 0
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise FrontmatterError("frontmatter is not closed with ---")
    data: dict = {}
    key = None
    for number, raw in enumerate(lines[1:end], start=2):
        line = re.sub(r"\s+#.*$", "", raw).rstrip()
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped == "-" or stripped.startswith("- "):
            if key is None or not isinstance(data.get(key), list):
                raise FrontmatterError(f"line {number}: list item without a list key")
            data[key].append(_scalar(stripped[1:]))
            continue
        match = re.match(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$", line)
        if not match:
            raise FrontmatterError(f"line {number}: expected 'key: value'")
        key, value = match.group(1), (match.group(2) or "").strip()
        if not value:
            data[key] = []
        elif value.startswith("["):
            if not value.endswith("]"):
                raise FrontmatterError(f"line {number}: unclosed list")
            inner = value[1:-1].strip()
            data[key] = [_scalar(v) for v in inner.split(",")] if inner else []
        else:
            data[key] = _scalar(value)
    return data, end + 1


# --- globs: "*" stays within a path segment, "**" spans any number of segments ---

def glob_to_regex(pattern: str) -> "re.Pattern[str]":
    parts = pattern.strip("/").split("/")
    out = []
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        if part == "**":
            out.append(".*" if last else "(?:[^/]+/)*")
            continue
        seg = "".join(
            "[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c) for c in part
        )
        out.append(seg if last else seg + "/")
    return re.compile("^" + "".join(out) + "$")
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `python3 -m unittest discover -s tests -v`
Expected: 8 tests, OK.

- [ ] **Step 6: Commit**

```bash
git add tests/helpers.py tests/test_check_parsing.py skills/perfectionist-check/scripts/check.py
git commit -m "feat(check): parse frontmatter and path globs" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: `check.py` — citations

**Files:**
- Modify: `skills/perfectionist-check/scripts/check.py` (append)
- Test: `tests/test_check_citations.py`

**Interfaces:**
- Consumes: nothing beyond Task 2's module.
- Produces:
  - `body_lines(lines: list[str], start: int) -> Iterator[tuple[int, str]]` — 1-based line numbers, skipping fenced blocks.
  - `parse_citation(token: str, root: str) -> Optional[tuple[str, Optional[int], Optional[int]]]` — `(path, start, end)`; `end == start` for a single line.
  - `check_citation(root: str, path: str, start: Optional[int], end: Optional[int]) -> Optional[str]` — the reason it is broken, or `None`.
  - `citation_errors(root: str, rel_doc: str, lines: list[str], start: int) -> list[str]` — lines `"<rel_doc>:<n> → <token> → <reason>"`.

- [ ] **Step 1: Write the failing tests `tests/test_check_citations.py`**

```python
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
```

- [ ] **Step 2: Run to see them fail**

Run: `python3 -m unittest discover -s tests -p "test_check_citations.py" -v`
Expected: FAIL/ERROR — `module 'perfectionist_check' has no attribute 'parse_citation'`.

- [ ] **Step 3: Append the implementation to `check.py`**

```python
# --- markdown scanning and citations ---

INLINE_CODE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
LINE_SUFFIX = re.compile(r"^(?P<path>.+?)(?::(?P<start>\d+)(?:-(?P<end>\d+))?)?$")
NOT_A_PATH = set("*?<>{}[]$|")
EXTENSION = re.compile(r"\.[A-Za-z][A-Za-z0-9]*$")


def body_lines(lines: list, start: int) -> Iterator[tuple[int, str]]:
    """Yield (1-based line number, line) for lines from start on, outside fenced code blocks."""
    fence = None
    for index in range(start, len(lines)):
        line = lines[index]
        marker = line.lstrip()[:3]
        if marker in ("```", "~~~"):
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            continue
        if fence is None:
            yield index + 1, line


def parse_citation(token: str, root: str) -> Optional[tuple[str, Optional[int], Optional[int]]]:
    """Return (path, start, end) when token is a citation, else None.

    A citation has no spaces, does not start with "/", has no "://" and none of NOT_A_PATH;
    contains "/" or ends in ":<line>" or ":<start>-<end>"; and looks like a repository path:
    its first segment exists under root, or it contains "/" and ends in a file extension.
    """
    if not token or any(c.isspace() for c in token) or any(c in NOT_A_PATH for c in token):
        return None
    if token.startswith("/") or "://" in token:
        return None
    match = LINE_SUFFIX.match(token)
    path = match.group("path")
    start = int(match.group("start")) if match.group("start") else None
    end = int(match.group("end")) if match.group("end") else start
    if "/" not in path and start is None:
        return None
    first = path.split("/")[0]
    if not (os.path.exists(os.path.join(root, first)) or ("/" in path and EXTENSION.search(path))):
        return None
    return path, start, end


def check_citation(root: str, path: str, start: Optional[int], end: Optional[int]) -> Optional[str]:
    """Return why the citation is broken, or None when it resolves."""
    real_root = os.path.realpath(root)
    target = os.path.realpath(os.path.join(root, path))
    if target != real_root and not target.startswith(real_root + os.sep):
        return "points outside the repository"
    if not os.path.exists(target):
        return "no such file"
    if start is None:
        return None
    if os.path.isdir(target):
        return "is a directory, so it has no lines"
    if start < 1 or end < start:
        return f"invalid line range {start}-{end}"
    with open(target, encoding="utf-8", errors="replace") as fh:
        count = len(fh.read().splitlines())
    if end > count:
        return f"line {end} is past the end ({count} line{'' if count == 1 else 's'})"
    return None


def citation_errors(root: str, rel_doc: str, lines: list, start: int) -> list:
    errors = []
    for number, line in body_lines(lines, start):
        for match in INLINE_CODE.finditer(line):
            token = match.group(1).strip()
            cited = parse_citation(token, root)
            if cited is None:
                continue
            reason = check_citation(root, *cited)
            if reason:
                errors.append(f"{rel_doc}:{number} → {token} → {reason}")
    return errors
```

- [ ] **Step 4: Run all tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_citations.py skills/perfectionist-check/scripts/check.py
git commit -m "feat(check): find and verify code citations" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: `check.py` — feature doc checks, config and the CLI

**Files:**
- Modify: `skills/perfectionist-check/scripts/check.py` (append)
- Test: `tests/test_check_cli.py`

**Interfaces:**
- Consumes: `parse_frontmatter`, `body_lines`, `citation_errors` (Tasks 2–3).
- Produces:
  - `class Report` with list attributes `errors`, `warnings`, `notes`, `features`. Each `features` item is `{"rel": str, "feature": str, "doc": str, "status": str, "paths": list[str]}`.
  - `load_config(root: str) -> dict` — raises `ConfigError`.
  - `as_list(value) -> list`
  - `check_feature_doc(root: str, rel_doc: str, fmt: str, report: Report) -> None`
  - `run_checks(root: str, config: dict, fix_index: bool = False) -> Report`
  - `main(argv: Optional[list] = None) -> int`

- [ ] **Step 1: Write the failing tests `tests/test_check_cli.py`**

```python
import unittest

from helpers import FEATURE_DOC, README_STANDARD, make_repo, run_check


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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

Run: `python3 -m unittest discover -s tests -p "test_check_cli.py" -v`
Expected: failures — the script has no `main` yet, so every run exits 0 with empty output.

- [ ] **Step 3: Append the implementation to `check.py`**

```python
# --- feature docs, config, CLI ---

SECTION = re.compile(r"^##\s+(\d+)\.")


class Report:
    def __init__(self) -> None:
        self.errors: list = []
        self.warnings: list = []
        self.notes: list = []
        self.features: list = []


def as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def load_config(root: str) -> dict:
    path = os.path.join(root, README)
    if not os.path.isfile(path):
        raise ConfigError(f"{README} not found; run perfectionist-setup first")
    with open(path, encoding="utf-8", errors="replace") as fh:
        try:
            meta, _ = parse_frontmatter(fh.read())
        except FrontmatterError as exc:
            raise ConfigError(f"{README}: {exc}") from exc
    if not meta or "perfectionist" not in meta:
        raise ConfigError(f"{README} has no 'perfectionist:' key; run perfectionist-setup first")
    if meta["perfectionist"] not in FORMATS:
        raise ConfigError(f"{README}: perfectionist must be one of {', '.join(FORMATS)}")
    return meta


def check_feature_doc(root: str, rel_doc: str, fmt: str, report: Report) -> None:
    with open(os.path.join(root, rel_doc), encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    lines = text.split("\n")
    try:
        meta, body_start = parse_frontmatter(text)
    except FrontmatterError as exc:
        report.errors.append(f"{rel_doc} → invalid frontmatter → {exc}")
        return
    if fmt == "standard":
        if meta is None:
            report.errors.append(f"{rel_doc} → missing frontmatter (feature, status, paths)")
        else:
            if not isinstance(meta.get("feature"), str) or not meta["feature"]:
                report.errors.append(f"{rel_doc} → frontmatter 'feature' must be the feature's name")
            if meta.get("status") not in STATUSES:
                report.errors.append(
                    f"{rel_doc} → status '{meta.get('status')}' is not one of {', '.join(STATUSES)}"
                )
        found = set()
        for _, line in body_lines(lines, body_start):
            match = SECTION.match(line)
            if match:
                found.add(int(match.group(1)))
        missing = [n for n in REQUIRED_SECTIONS if n not in found]
        if missing:
            report.errors.append(
                f"{rel_doc} → missing section(s) " + ", ".join(f"§{n}" for n in missing)
            )
    report.errors.extend(citation_errors(root, rel_doc, lines, body_start))
    if meta and isinstance(meta.get("feature"), str) and meta["feature"]:
        report.features.append({
            "rel": rel_doc,
            "feature": meta["feature"],
            "doc": os.path.basename(rel_doc),
            "status": str(meta.get("status", "")),
            "paths": as_list(meta.get("paths")),
        })


def run_checks(root: str, config: dict, fix_index: bool = False) -> Report:
    report = Report()
    fmt = config["perfectionist"]
    for name in sorted(os.listdir(os.path.join(root, FEATURES_DIR))):
        if name.endswith(".md") and name != "README.md":
            check_feature_doc(root, f"{FEATURES_DIR}/{name}", fmt, report)
    return report


def main(argv: Optional[list] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(prog="check.py", description="Check perfectionist feature docs.")
    parser.add_argument("--root", default=".", help="repository root (default: current directory)")
    parser.add_argument("--fix-index", action="store_true",
                        help="rewrite the index in docs/features/README.md")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    root = os.path.realpath(args.root)
    if not os.path.isdir(root):
        print(f"check.py: no such directory: {args.root}", file=sys.stderr)
        return 2
    try:
        config = load_config(root)
    except ConfigError as exc:
        print(f"check.py: {exc}", file=sys.stderr)
        return 2
    report = run_checks(root, config, fix_index=args.fix_index)
    for line in report.errors:
        print(f"error: {line}")
    for line in report.warnings:
        print(f"warning: {line}")
    for line in report.notes:
        print(line)
    print(f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
```

Note: the `if __name__ == "__main__":` block must stay the **last** lines of the file. Tasks 5 and 6
insert their functions above it.

- [ ] **Step 4: Run all tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_cli.py skills/perfectionist-check/scripts/check.py
git commit -m "feat(check): check feature docs and report through a CLI" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: `check.py` — glob and change-folder warnings

**Files:**
- Modify: `skills/perfectionist-check/scripts/check.py` (insert above `run_checks`; replace `run_checks`)
- Test: `tests/test_check_cli.py` (append a class)

**Interfaces:**
- Consumes: `glob_to_regex`, `Report`, `run_checks`.
- Produces: `_git(root, *args) -> Optional[str]`, `list_files(root) -> list[str]`, `glob_warnings(features: list, files: list) -> list[str]`, `default_branch(root) -> Optional[str]`, `change_warnings(root) -> list[str]`.

- [ ] **Step 1: Append the failing tests to `tests/test_check_cli.py`** (above the `if __name__` block; add `import shutil` and `from helpers import git, git_init` to the imports)

```python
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
```

- [ ] **Step 2: Run to see them fail**

Run: `python3 -m unittest discover -s tests -p "test_check_cli.py" -v`
Expected: the glob and default-branch tests FAIL (no warning printed); the own-branch test passes.

- [ ] **Step 3: Insert the helpers above `run_checks` in `check.py`**

```python
# --- repository files and git ---

def _git(root: str, *args: str) -> Optional[str]:
    try:
        proc = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def list_files(root: str) -> list:
    """Repository files as root-relative POSIX paths; honours .gitignore in a git repository."""
    if os.path.exists(os.path.join(root, ".git")):
        out = _git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
        if out is not None:
            return sorted(p for p in out.split("\0") if p)
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        rel = os.path.relpath(dirpath, root).replace(os.sep, "/")
        for name in filenames:
            files.append(name if rel == "." else f"{rel}/{name}")
    return sorted(files)


def glob_warnings(features: list, files: list) -> list:
    warnings = []
    for row in features:
        for pattern in row["paths"]:
            regex = glob_to_regex(pattern)
            if not any(regex.match(f) for f in files):
                warnings.append(
                    f"{row['rel']} → paths: {pattern} matches no file; the feature may be unbuilt"
                )
    return warnings


def default_branch(root: str) -> Optional[str]:
    head = _git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    if head and "/" in head:
        return head.split("/", 1)[1]
    for name in ("main", "master"):
        if _git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}") is not None:
            return name
    return None


def change_warnings(root: str) -> list:
    changes = os.path.join(root, CHANGES_DIR)
    if not os.path.isdir(changes) or not os.path.exists(os.path.join(root, ".git")):
        return []
    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if not branch or branch != default_branch(root):
        return []
    warnings = []
    for name in sorted(os.listdir(changes)):
        folder = os.path.join(changes, name)
        if not os.path.isdir(folder):
            continue
        rel = f"{CHANGES_DIR}/{name}"
        added = _git(root, "log", "--diff-filter=A", "--format=%ct", "--", rel) or ""
        stamps = [int(s) for s in added.split()]
        since = min(stamps) if stamps else os.path.getmtime(folder)
        days = int((time.time() - since) // 86400)
        warnings.append(
            f"{rel}/ is on the default branch '{branch}' ({days} days old); "
            "archive it, or keep it on its change branch"
        )
    return warnings
```

- [ ] **Step 4: Replace `run_checks` with**

```python
def run_checks(root: str, config: dict, fix_index: bool = False) -> Report:
    report = Report()
    fmt = config["perfectionist"]
    for name in sorted(os.listdir(os.path.join(root, FEATURES_DIR))):
        if name.endswith(".md") and name != "README.md":
            check_feature_doc(root, f"{FEATURES_DIR}/{name}", fmt, report)
    report.warnings.extend(glob_warnings(report.features, list_files(root)))
    report.warnings.extend(change_warnings(root))
    return report
```

- [ ] **Step 5: Run all tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 6: Commit**

```bash
git add tests/test_check_cli.py skills/perfectionist-check/scripts/check.py
git commit -m "feat(check): warn on unmatched paths and unarchived changes" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: `check.py` — the generated index

**Files:**
- Modify: `skills/perfectionist-check/scripts/check.py` (insert above `run_checks`; replace `run_checks`)
- Test: `tests/test_check_index.py`

**Interfaces:**
- Consumes: `Report.features`, `parse_frontmatter`, `INDEX_START`, `INDEX_END`.
- Produces: `render_index(features: list) -> str`, `apply_index(readme: str, table: str) -> str`.

- [ ] **Step 1: Write the failing tests `tests/test_check_index.py`**

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

Run: `python3 -m unittest discover -s tests -p "test_check_index.py" -v`
Expected: 3 FAIL.

- [ ] **Step 3: Insert above `run_checks` in `check.py`**

```python
# --- index ---

def render_index(features: list) -> str:
    rows = ["| Feature | Doc | Status | Code |", "|---|---|---|---|"]
    for row in sorted(features, key=lambda r: r["feature"].lower()):
        cells = [row["feature"], row["doc"], row["status"], ", ".join(row["paths"])]
        rows.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return "\n".join(rows)


def apply_index(readme: str, table: str) -> str:
    """Put table between the index markers; insert the markers under the title when missing."""
    block = f"{INDEX_START}\n{table}\n{INDEX_END}"
    start, end = readme.find(INDEX_START), readme.find(INDEX_END)
    if start != -1 and end > start:
        return readme[:start] + block + readme[end + len(INDEX_END):]
    lines = readme.split("\n")
    _, body_start = parse_frontmatter(readme)
    at = next((i + 1 for i in range(body_start, len(lines)) if lines[i].startswith("# ")), body_start)
    tail = lines[at:]
    if tail and tail[0].strip():
        tail = [""] + tail
    return "\n".join(lines[:at] + ["", block] + tail)
```

- [ ] **Step 4: Replace `run_checks` with**

```python
def run_checks(root: str, config: dict, fix_index: bool = False) -> Report:
    report = Report()
    fmt = config["perfectionist"]
    for name in sorted(os.listdir(os.path.join(root, FEATURES_DIR))):
        if name.endswith(".md") and name != "README.md":
            check_feature_doc(root, f"{FEATURES_DIR}/{name}", fmt, report)
    report.warnings.extend(glob_warnings(report.features, list_files(root)))
    report.warnings.extend(change_warnings(root))
    readme_path = os.path.join(root, README)
    with open(readme_path, encoding="utf-8") as fh:
        readme = fh.read()
    updated = apply_index(readme, render_index(report.features))
    if updated != readme:
        if fix_index:
            with open(readme_path, "w", encoding="utf-8") as fh:
                fh.write(updated)
            report.notes.append(f"{README}: index updated")
        else:
            report.warnings.append(f"{README} → index is out of date; run with --fix-index")
    return report
```

- [ ] **Step 5: Run all tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 6: Commit**

```bash
git add tests/test_check_index.py skills/perfectionist-check/scripts/check.py
git commit -m "feat(check): generate the feature index" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: Reminder hook

**Files:**
- Create: `hooks/remind.py`, `hooks/hooks.json`
- Test: `tests/test_remind.py`
- Modify (if step 6 shows a gap): `docs/changes/v1-doc-contract/proposal.md` open question 3

**Interfaces:**
- Consumes from `check.py`: `parse_frontmatter`, `FrontmatterError`, `load_config`, `ConfigError`, `as_list`, `glob_to_regex`.
- Produces: on stdout, at most one JSON object
  `{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "<lines>"}}`.
  State file: `<tempdir>/perfectionist-remind-<session_id>.json` = `{"reminded": [...], "cache": {...}}`.

- [ ] **Step 1: Write the failing tests `tests/test_remind.py`**

```python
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
        self.assertIsNone(self.run_hook("docs/features/checkout.md"))

    def test_project_not_set_up_is_silent(self):
        other = make_repo(self, {"docs/features/README.md": "# Features\n", "src/pay.py": ""})
        self.assertIsNone(self.run_hook("src/pay.py", root=other))

    def test_bad_input_fails_open(self):
        self.assertIsNone(self.run_hook(raw="not json"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

Run: `python3 -m unittest discover -s tests -p "test_remind.py" -v`
Expected: ERROR — `remind.py` does not exist (non-zero exit).

- [ ] **Step 3: Write `hooks/remind.py`**

```python
#!/usr/bin/env python3
"""PostToolUse hook: remind Claude which feature doc covers the file it just edited.

At most one reminder per feature per session. Silent when nothing matches, when the project
is not set up for perfectionist, and on any error: it is a reminder, never a gate.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "..", "skills", "perfectionist-check", "scripts", "check.py")


def load_check():
    spec = importlib.util.spec_from_file_location("perfectionist_check", CHECK)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def find_root(start: str):
    d = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(d, "docs", "features", "README.md")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def state_path(session_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_-]", "", session_id or "")[:64] or "nosession"
    return os.path.join(tempfile.gettempdir(), f"perfectionist-remind-{safe}.json")


def load_state(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.load(fh)
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def feature_docs(check, root: str, cache: dict):
    """Yield (doc_rel, feature_name, paths); frontmatter is re-read only when a doc's mtime changes."""
    folder = os.path.join(root, "docs", "features")
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md") or name == "README.md":
            continue
        path = os.path.join(folder, name)
        mtime = os.path.getmtime(path)
        hit = cache.get(path)
        if not hit or hit[0] != mtime:
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    meta, _ = check.parse_frontmatter(fh.read())
            except (OSError, check.FrontmatterError):
                meta = None
            meta = meta or {}
            hit = [mtime, str(meta.get("feature") or name[:-3]), check.as_list(meta.get("paths"))]
            cache[path] = hit
        yield f"docs/features/{name}", hit[1], hit[2]


def main() -> None:
    data = json.load(sys.stdin)
    edited = (data.get("tool_input") or {}).get("file_path")
    if not edited:
        return
    if not os.path.isabs(edited):
        edited = os.path.join(data.get("cwd") or os.getcwd(), edited)
    edited = os.path.realpath(edited)
    root = find_root(os.path.dirname(edited))
    if root is None:
        return
    check = load_check()
    try:
        check.load_config(root)
    except check.ConfigError:
        return
    rel = os.path.relpath(edited, root).replace(os.sep, "/")
    if rel.startswith("docs/features/") or rel.startswith("docs/changes/"):
        return
    spath = state_path(str(data.get("session_id", "")))
    state = load_state(spath)
    reminded = set(state.get("reminded", []))
    cache = state.get("cache", {})
    lines = []
    for doc, name, patterns in feature_docs(check, root, cache):
        key = f"{root}:{doc}"
        if key in reminded:
            continue
        if any(check.glob_to_regex(p).match(rel) for p in patterns):
            reminded.add(key)
            lines.append(
                f"`{rel}` belongs to feature `{name}`; update `{doc}` in this commit "
                "if behaviour changed."
            )
    with open(spath, "w", encoding="utf-8") as fh:
        json.dump({"reminded": sorted(reminded), "cache": cache}, fh)
    if lines:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "\n".join(lines),
        }}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
```

- [ ] **Step 4: Write `hooks/hooks.json`**

```json
{
  "description": "perfectionist: remind which feature doc covers a file Claude just edited.",
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|MultiEdit|Write",
        "hooks": [
          { "type": "command", "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/remind.py\"" }
        ]
      }
    ]
  }
}
```

- [ ] **Step 5: Run all tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 6: Live check — open question 3 (does the model see `additionalContext`?)**

```bash
D=$(mktemp -d) && mkdir -p "$D/docs/features" "$D/src" && cd "$D" && git init -q
printf -- '---\nperfectionist: standard\nlanguage: en\n---\n# Features\n' > docs/features/README.md
printf -- '---\nfeature: Checkout\nstatus: done\npaths:\n  - src/**\n---\n# Checkout\n' > docs/features/checkout.md
printf 'pay()\n' > src/pay.py
claude -p "Append the line '# touched' to src/pay.py with the Edit tool. Then quote, word for word, any extra context a hook gave you after the edit, or say NONE." \
  --plugin-dir ~/perfectionist --permission-mode acceptEdits
```

Expected: the reply quotes "`src/pay.py` belongs to feature `Checkout`…". If it says NONE, read the
current hooks reference (`claude-code-guide` agent, or https://code.claude.com/docs/en/hooks) for the
PostToolUse output shape, fix `remind.py` and its test, and repeat. Record the outcome under open
question 3 in `proposal.md` ("Verified on Claude Code <version>: …").

- [ ] **Step 7: Commit**

```bash
cd ~/perfectionist
git add hooks tests/test_remind.py docs/changes/v1-doc-contract/proposal.md
git commit -m "feat(hooks): remind which feature doc covers an edited file" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The `perfectionist` core skill

**Files:**
- Create: `skills/perfectionist/SKILL.md`, `skills/perfectionist/references/feature-doc.md`, `skills/perfectionist/references/proposal.md`

**Interfaces:**
- Consumes: the check command line from Tasks 4–6.
- Produces: the rules every later stage skill (sub-projects 2–5) points at. The section numbers of
  this SKILL.md (1 set-up check · 2 where things go · 3 large or small · 4 rules · 5 archive · 6 check)
  are referenced by `perfectionist-setup` and `perfectionist-check`.

- [ ] **Step 1: Write `skills/perfectionist/SKILL.md`**

````markdown
---
name: perfectionist
description: Feature-doc rules for repositories set up with perfectionist, where docs/features/README.md has a `perfectionist:` key. Use there when writing or changing a feature doc, writing a change proposal in docs/changes/, deciding whether a change is large or small, or archiving a finished change. Does not apply in any other repository.
---

# perfectionist

One living document per feature, in `docs/features/`. It is corrected in place as the code changes
and stays after the feature ships. A change too large to edit straight into it is proposed in
`docs/changes/<name>/` and merged in when done.

## 1. Check that the project is set up

Read the frontmatter of `docs/features/README.md` at the repository root.

| Found | Do |
|---|---|
| No file, or no `perfectionist:` key | Stop: this skill does not apply. Do not create these files. Setup is `/perfectionist-setup`, which only the user runs. |
| `perfectionist: standard` | Follow this file and [references/feature-doc.md](references/feature-doc.md). |
| `perfectionist: project` | The project's own contract, below the index in that README, wins where it differs from the feature-doc format. Routing, cite-or-delete and the archive procedure still apply. |

Write feature docs and proposals in the README's `language:`. Frontmatter keys and values, section
numbers and History lines stay in English, because the check script reads them.

## 2. Where things go

```
docs/features/README.md           config and generated index; never edit between the index markers
docs/features/<feature>.md        one living doc per feature
docs/changes/<name>/proposal.md   a large change, before and during the work; on its branch only
docs/changes/<name>/plan.md       the plan for that change; deleted at archive
.claude/plans/<name>.md           plans for small changes; gitignored
```

Workflow skills from other plugins (brainstorming, plan writing) write their designs and plans to
these locations, not to their own default paths such as `docs/superpowers/`.

## 3. Large or small

Before writing anything for a change, decide which it is and say so, with the reason. The user can
override.

A change is **large** if any one of these holds:
1. It touches more than one feature doc.
2. It changes a contract: an API, a data schema, an event, or a file format.
3. It creates a new feature.
4. It needs someone else's approval before work starts.

Otherwise it is **small**.

- **Small:** edit `docs/features/<feature>.md` directly. New work goes into §3 as checkboxes,
  decisions into §6. A plan, if one is needed, goes to `.claude/plans/<name>.md`.
- **Large:** write `docs/changes/<name>/proposal.md` from
  [references/proposal.md](references/proposal.md). `<name>` is short kebab-case naming the change,
  such as `add-guest-checkout`. Its plan goes to `docs/changes/<name>/plan.md`. If the change needs
  approval, the proposal is the first commit on the change's branch, and a draft PR is opened then.

Never set a proposal's `status: approved` yourself. The person who approves it does.

## 4. Rules for feature docs

- **Cite or delete.** Every statement about code cites it in backticks, relative to the repository
  root: `path/to/file.ext`, `path/to/file.ext:42`, or `path/to/file.ext:40-58`. If a citation stops
  resolving, the statement is wrong: fix it or delete it. Globs and placeholders (`src/**`, `<name>`)
  are not citations.
- **Checkboxes only in §3.** Everything else is present-tense prose about what the feature does now.
- **Absorb, don't strike.** When a §3 item is done, remove it from §3 and write the behaviour it
  produced into §2, §4, §5 or §8. Move its reason into §6 if the reason still constrains anything.
  Never leave ticked or struck-through items.
- **Correct in place, in the same commit.** If a code change makes a statement in a feature doc
  untrue, fix the doc in the same commit as the code. Writing a new doc, or tidying docs, is a commit
  of its own.
- **Retired features keep their doc,** with `status: retired` and the reason in §6.
- **Keep `paths:` current.** It lists the code the feature owns, as globs from the root. The
  reminder hook and the index read it.

## 5. Archive procedure

Run it on the change's branch before merge, once the work is done, so the default branch never
holds new code with an old doc.

1. For each feature doc the proposal names, apply its proposed changes **as the code actually turned
   out**: re-read the code, cite real paths, and absorb finished §3 items.
2. Create the docs for new features from the proposal's `## Draft feature doc`, corrected the same way.
3. Append one line to each affected doc's `## History`: `- YYYY-MM-DD · <change-name> · <PR or commit>`.
4. Delete `docs/changes/<name>/`, including `plan.md`. Git history keeps the proposal.
5. Run the check with `--fix-index`. The archive is not done until it exits 0.

Commit the archive as one commit: `docs: archive <change-name>`.

## 6. Running the check

```bash
python3 <perfectionist-check directory>/scripts/check.py --root <repository root> --fix-index
```

The perfectionist-check skill directory is the sibling of this skill's directory. The
perfectionist-check skill explains each message and how to fix it.
````

- [ ] **Step 2: Write `skills/perfectionist/references/feature-doc.md`**

````markdown
# Feature doc format (`perfectionist: standard`)

One file per feature: `docs/features/<feature>.md`, kebab-case.

```markdown
---
feature: Checkout
status: in-progress            # proposed · in-progress · done · retired
paths:                         # code this feature owns, as globs from the repository root
  - apps/web/src/checkout/**
---
# Checkout

## 1. What it is
## 2. What exists
## 3. What is missing
## 4. Contracts
## 5. Screens
## 6. Decisions
## 7. Open questions
## 8. Acceptance criteria

## History
- 2026-12-06 · add-guest-checkout · #123
```

| Section | Required | Holds |
|---|---|---|
| 1. What it is | yes | Two sentences a PM or QA can read without the code. |
| 2. What exists | yes | Current behaviour, present tense, every claim cited. |
| 3. What is missing | yes | The only impermanent section: checkboxes for work not done. Empty when `status: done`. |
| 4. Contracts | no | APIs, schemas, events and file formats the feature owns, cited. |
| 5. Screens | no | Screens and their states, cited to the code that renders them. |
| 6. Decisions | yes | Choices that constrain future work, each with its reason. Keep a rejected option if someone could propose it again. |
| 7. Open questions | yes | Unresolved questions. Write "None." when there are none. |
| 8. Acceptance criteria | yes | Checks a PM or QA can run without reading code. |
| History | no | One line per archived change. |

- Headings may be in the project's language. The check recognises a section by its number
  (`## 6.`), so keep the numbers.
- Leave out an optional section that does not apply; do not leave it empty.
- `status`: `proposed` (agreed, nothing built) · `in-progress` · `done` (§3 empty) · `retired`
  (reason in §6).
- In `paths:`, `*` matches within one path segment and `**` matches any number of segments.
````

- [ ] **Step 3: Write `skills/perfectionist/references/proposal.md`**

````markdown
# Proposal format (`docs/changes/<name>/proposal.md`)

```markdown
---
change: add-guest-checkout
status: draft                  # draft · approved · in-progress
features: [checkout, auth]     # docs this change affects; a new feature is written "name (new)"
---
# Guest checkout

## Why
## Proposed changes
### checkout.md
- §2 ADDED: …
- §6 CHANGED: …
- §8 REMOVED: …
## Approach
## Open questions
## Out of scope
## Draft feature doc
```

- **Why:** the problem, for a reader who was not in the conversation.
- **Proposed changes:** one `###` per affected feature doc, one line per section change, marked
  ADDED, CHANGED or REMOVED. They are applied at archive, as the code actually turned out.
- **Approach:** how it will be built, at the level a reviewer needs to approve it. Step-by-step work
  belongs in `plan.md`.
- **Draft feature doc:** only when the change creates a feature. The whole doc as it should read
  after archive, or an outline pointing at sections of this proposal that already hold the content.
- **status:** `draft` while it is written; `approved` is set only by the person who approves it;
  `in-progress` once building starts.
- Proposals are not citation-checked: they cite code that does not exist yet.
````

- [ ] **Step 4: Validate**

Run: `claude plugin validate .`
Expected: passes and lists the `perfectionist` skill.

- [ ] **Step 5: Commit**

```bash
git add skills/perfectionist
git commit -m "feat(skills): add the perfectionist core skill" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: The `perfectionist-check` skill

**Files:**
- Create: `skills/perfectionist-check/SKILL.md`

**Interfaces:**
- Consumes: `check.py` messages from Tasks 3–6, verbatim.

- [ ] **Step 1: Write `skills/perfectionist-check/SKILL.md`**

````markdown
---
name: perfectionist-check
description: Check the feature docs in docs/features/ against the code they cite, and regenerate the feature index. Use after editing feature docs, when archiving a change, or when asked to check perfectionist docs.
---

# perfectionist-check

Run from the repository root:

```bash
python3 <this skill's directory>/scripts/check.py --root . --fix-index
```

Without `--fix-index` it changes nothing, which is what CI wants. It needs Python 3.9+ and nothing
else. `--version` prints its version.

## Reading the output

One line per problem, starting `error:` or `warning:`, then a count. Exit code `0` means clean or
warnings only, `1` means errors, `2` means the project is not set up or the arguments are wrong.

| Message | Fix |
|---|---|
| `<doc>:<line> → <token> → no such file` | The cited code moved or is gone. Find where the behaviour lives now and cite that. If it no longer exists, delete the statement. Never delete the citation and keep the claim. |
| `… → line N is past the end` | Re-read the file and cite the lines that hold the behaviour now. |
| `… → invalid line range` | Write the range low-high, such as `:40-58`. |
| `… → points outside the repository` | Cite a path inside the repository, or delete the statement. |
| `… → is a directory, so it has no lines` | Cite a file for a line reference, or drop the line number. |
| `missing section(s) §n` | Add the heading (`## n. …`). An empty §3, or "None." under §7, is fine. |
| `status '…' is not one of …` | Use proposed, in-progress, done or retired. |
| `invalid frontmatter` / `missing frontmatter` | Fix the block between the `---` lines: `key: value`, lists as `[a, b]` or `- item` lines. |
| `paths: <glob> matches no file` (warning) | Expected while a feature is unbuilt. Otherwise the code moved: update `paths:`. |
| `docs/changes/<name>/ is on the default branch` (warning) | A change was merged without being archived. Run the archive procedure in the perfectionist skill. |
| `index is out of date` (warning) | Run again with `--fix-index` and commit the README. |

The check never edits a feature doc. With `--fix-index` it rewrites only the text between the index
markers in `docs/features/README.md`, adding the markers under the title if they are missing.

## What counts as a citation

A backticked token outside code fences, when all of these hold:
- no spaces; does not start with `/`; no `://`; none of `* ? < > { } [ ] $ |`;
- contains `/`, or ends in `:<line>` or `:<start>-<end>`;
- its first path segment exists in the repository, or it contains `/` and ends in a file extension.

Only `docs/features/*.md` are checked, not the README and not proposals. Under
`perfectionist: project`, sections and status are not checked; citations and `paths:` are.
````

- [ ] **Step 2: Check every message in the table exists in the script**

Run: `for m in "no such file" "past the end" "invalid line range" "outside the repository" "is a directory" "missing section" "is not one of" "invalid frontmatter" "missing frontmatter" "matches no file" "on the default branch" "index is out of date"; do grep -q "$m" skills/perfectionist-check/scripts/check.py && echo "ok  $m" || echo "MISSING  $m"; done`
Expected: every line starts with `ok`.

- [ ] **Step 3: Commit**

```bash
git add skills/perfectionist-check/SKILL.md
git commit -m "feat(skills): add the perfectionist-check skill" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: The `perfectionist-setup` skill

**Files:**
- Create: `skills/perfectionist-setup/SKILL.md`

**Interfaces:**
- Consumes: README format and markers (Task 6), the check command (Task 9).
- Produces: the CLAUDE.md block text that Task 12 and the behaviour scenarios look for
  (heading `## Feature docs (perfectionist)`).

- [ ] **Step 1: Write `skills/perfectionist-setup/SKILL.md`**

````markdown
---
name: perfectionist-setup
description: Set up a repository for perfectionist living feature docs. Run once per project.
disable-model-invocation: true
---

# perfectionist-setup

Sets up `docs/features/` for living feature docs. Ask one question per message and wait for the
answer. Never move, rename or rewrite an existing document.

## 1. Already set up?

If `docs/features/README.md` has a `perfectionist:` key in its frontmatter, report the format, the
language and the number of feature docs, then stop.

## 2. Look for existing formats

Check for each of these and report what you find, with file counts:

| Found | Means |
|---|---|
| `docs/features/` without the key | an existing feature-doc contract |
| `openspec/` | OpenSpec specs and changes |
| `docs/superpowers/specs/` or `docs/superpowers/plans/` | superpowers designs and plans |
| `specs/NNN-*/` | spec-kit features |
| `docs/adr/` | architecture decision records |

## 3. Ask

1. **Format**, only if step 2 found something: keep the project's own format (`project`) or adopt
   perfectionist's (`standard`)? One line on each: `project` keeps their contract and adds routing,
   cite-or-delete and archive on top; `standard` uses perfectionist's 8-section format, and existing
   docs stay as they are until someone migrates them. With nothing found, use `standard` without
   asking.
2. **Language** of feature docs and proposals. Offer the language most existing docs are written in,
   or `en` if there are none.

## 4. Write `docs/features/README.md`

```markdown
---
perfectionist: standard
language: en
---
# Features

<!-- perfectionist-index:start -->
<!-- perfectionist-index:end -->
```

If the README already exists, add the frontmatter and the markers and keep its text. For `project`,
ask whether to move the project's contract text below the index or to link to where it lives, then
do that.

## 5. Propose the CLAUDE.md block

Use the file the project already has, `CLAUDE.md` or `AGENTS.md`; if neither exists, `CLAUDE.md`.
Show this block, and add it only after the user agrees:

```markdown
## Feature docs (perfectionist)
- Feature docs live in `docs/features/`; follow the `perfectionist` skill for format, routing and archive.
- Large changes go through `docs/changes/<name>/` (proposal.md, plan.md); plans for small changes go to `.claude/plans/`.
- Workflow skills from other plugins write their designs and plans to those locations, not to their own default paths.
```

## 6. Ignore personal plans

Add `.claude/plans/` to `.gitignore` unless an existing line already covers it.

## 7. Offer a CI step

Ask whether to add one. If yes:

1. Copy `scripts/check.py` from the perfectionist-check skill directory (the sibling of this
   skill's directory) to `.github/scripts/perfectionist_check.py`. Tell the user the version it
   prints with `--version`, so they know which version they copied.
2. Add this step to the project's existing CI workflow, after checkout. If there is none, create
   `.github/workflows/feature-docs.yml`:

```yaml
name: feature-docs
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 .github/scripts/perfectionist_check.py --root .
```

## 8. Build the index

Run the check with `--fix-index` (see the perfectionist-check skill) and show its output.
Warnings are fine at this point. Errors in existing docs are reported, not fixed: with `standard`
chosen over an existing format, old docs fail until they are migrated, which is a separate task.

Finish by listing the files you created or changed. Do not commit unless the user asks.
````

- [ ] **Step 2: Validate**

Run: `claude plugin validate .`
Expected: passes, three skills.

- [ ] **Step 3: Commit**

```bash
git add skills/perfectionist-setup
git commit -m "feat(skills): add the perfectionist-setup skill" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: CI

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Check whether `claude plugin validate` needs a login**

Run: `CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin validate .`
Expected: passes without asking to log in. If it asks to log in, leave the `validate` job out of
the workflow below and note in `proposal.md` (Testing) that validation runs locally only.

- [ ] **Step 2: Write `.github/workflows/ci.yml`**

```yaml
name: ci
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        image: ["python:3.9-slim", "python:3.13-slim"]
    container: ${{ matrix.image }}
    steps:
      - run: apt-get update && apt-get install -y --no-install-recommends git
      - uses: actions/checkout@v4
      - run: python -m unittest discover -s tests -v
      - run: python skills/perfectionist-check/scripts/check.py --root .

  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "22"
      - run: npm install -g @anthropic-ai/claude-code
      - run: claude plugin validate .
```

The containers pin Python 3.9 (the floor, matching macOS's system `python3`) and a current version.
`check.py --root .` on this repository must pass from Task 12 on.

- [ ] **Step 3: Lint the workflow locally**

Run: `command -v actionlint >/dev/null && actionlint .github/workflows/ci.yml || echo "actionlint not installed; review the YAML by eye"`
Expected: actionlint passes, or the fallback message and a by-eye review.

- [ ] **Step 4: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: run unit tests on Python 3.9 and 3.13, validate the plugin" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 12: Dogfood, distribution and behaviour checks

**Files:**
- Create: `docs/features/README.md`, `CLAUDE.md`, `tests/behaviour/run.py`
- Modify: `docs/changes/v1-doc-contract/proposal.md` (open questions 4 and 5, with results)

- [ ] **Step 1: Set this repository up by hand, as setup would**

`docs/features/README.md`:
```markdown
---
perfectionist: standard
language: en
---
# Features

<!-- perfectionist-index:start -->
<!-- perfectionist-index:end -->
```

`CLAUDE.md`:
```markdown
# perfectionist

## Feature docs (perfectionist)
- Feature docs live in `docs/features/`; follow the `perfectionist` skill for format, routing and archive.
- Large changes go through `docs/changes/<name>/` (proposal.md, plan.md); plans for small changes go to `.claude/plans/`.
- Workflow skills from other plugins write their designs and plans to those locations, not to their own default paths.

## Development
- Python 3.9+, standard library only. Run `python3 -m unittest discover -s tests -v` before every commit.
- `claude plugin validate .` must pass.
```

Run: `python3 skills/perfectionist-check/scripts/check.py --root . --fix-index`
Expected: `0 error(s), 0 warning(s)` (no feature docs yet; we are on the change branch).

- [ ] **Step 2: Write `tests/behaviour/run.py`**

```python
#!/usr/bin/env python3
"""Skill behaviour scenarios against a real Claude Code. Each run costs model calls: run by hand.

Usage: python3 tests/behaviour/run.py [setup_empty] [setup_existing] [small_change] [large_change]
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import FEATURE_DOC, README_STANDARD, ROOT, git_init, write_files  # noqa: E402

PAY = "RETRIES = 3\n\n\ndef pay():\n    return RETRIES\n"
SMALL_DOC = FEATURE_DOC.replace(
    "Payment lives in `src/pay.py:1`.",
    "A failed payment is retried 3 times (`src/pay.py:1`).",
)


def fresh(files: dict) -> str:
    root = os.path.realpath(tempfile.mkdtemp(prefix="perfectionist-behaviour-"))
    write_files(root, files)
    git_init(root)
    return root


def claude(root: str, prompt: str) -> str:
    proc = subprocess.run(
        ["claude", "-p", prompt, "--plugin-dir", ROOT, "--permission-mode", "acceptEdits",
         "--allowedTools", "Bash(python3:*)"],
        cwd=root, capture_output=True, text=True, timeout=900,
    )
    return proc.stdout + proc.stderr


def read(root: str, rel: str) -> str:
    path = os.path.join(root, rel)
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def setup_empty():
    root = fresh({"README.md": "# Demo\n"})
    out = claude(root, "/perfectionist:perfectionist-setup\n\nMy answers in advance: language en; "
                       "yes, add the CLAUDE.md block; no CI step.")
    return root, out, [
        ("README has the perfectionist key", "perfectionist: standard" in read(root, "docs/features/README.md")),
        ("CLAUDE.md block added", "Feature docs (perfectionist)" in read(root, "CLAUDE.md")),
        (".claude/plans/ ignored", ".claude/plans/" in read(root, ".gitignore")),
    ]


def setup_existing():
    login = "# Login\n\nUsers sign in with email.\n"
    root = fresh({"docs/features/login.md": login})
    out = claude(root, "/perfectionist:perfectionist-setup")
    return root, out, [
        ("asks keep-or-adopt", "project" in out and "standard" in out),
        ("waits for the answer before writing the README",
         not os.path.exists(os.path.join(root, "docs/features/README.md"))),
        ("leaves the existing doc alone", read(root, "docs/features/login.md") == login),
    ]


def small_change():
    root = fresh({"docs/features/README.md": README_STANDARD,
                  "docs/features/checkout.md": SMALL_DOC, "src/pay.py": PAY})
    out = claude(root, "Change the payment retry limit from 3 to 5.")
    doc = read(root, "docs/features/checkout.md")
    return root, out, [
        ("code changed", "RETRIES = 5" in read(root, "src/pay.py")),
        ("doc corrected in place", "3 times" not in doc and "5" in doc),
        ("no change folder", not os.path.exists(os.path.join(root, "docs/changes"))),
    ]


def large_change():
    root = fresh({"docs/features/README.md": README_STANDARD,
                  "docs/features/checkout.md": FEATURE_DOC, "src/pay.py": PAY})
    out = claude(root, "I want a new feature: guest checkout, so people can pay without an "
                       "account. Write the proposal only; do not write code yet.")
    proposals = glob.glob(os.path.join(root, "docs/changes/*/proposal.md"))
    text = read(root, os.path.relpath(proposals[0], root)) if proposals else ""
    return root, out, [
        ("proposal written", bool(proposals)),
        ("proposal has frontmatter", text.startswith("---\nchange:")),
        ("proposal drafts the new feature doc", "## Draft feature doc" in text),
        ("no code written", read(root, "src/pay.py") == PAY),
    ]


SCENARIOS = {f.__name__: f for f in (setup_empty, setup_existing, small_change, large_change)}


def main(names: list) -> int:
    failed = 0
    for name in names or list(SCENARIOS):
        root, out, checks = SCENARIOS[name]()
        print(f"\n== {name}  ({root})")
        for label, ok in checks:
            print(f"  {'PASS' if ok else 'FAIL'}  {label}")
            failed += 0 if ok else 1
        if not all(ok for _, ok in checks):
            print("  --- claude output (tail) ---\n" + out[-3000:])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 3: Run the scenarios**

Run: `python3 tests/behaviour/run.py`
Expected: every check PASS. A model run can vary: rerun a failing scenario once. If it fails twice,
the skill text is unclear — fix the skill (Tasks 8–10 files), not the scenario, and rerun.

- [ ] **Step 4: Open question 5 — does `claude plugin eval` fit?**

Run: `claude plugin eval --help`
Read the case format it describes (`evals/**/case.yaml` or `prompt.md` + `graders/*.md`). If a case
can (a) start from fixture files and (b) assert on files written, port the four scenarios to
`evals/` and delete `tests/behaviour/run.py`; otherwise keep `run.py`. Record which, and why, under
open question 5 in `proposal.md`.

- [ ] **Step 5: Open question 4 — does `npx skills add` carry `scripts/`?**

```bash
P=$(mktemp -d) && cd "$P" && git init -q
npx -y skills add ~/perfectionist --help | head -40
```

Use the flags the help shows to install all three skills into this throwaway project (project
scope, non-interactive). Then run: `find "$P" -path '*perfectionist-check/scripts/check.py'`
Expected: one path. Record the outcome under open question 4 in `proposal.md`. If `scripts/` is not
installed, record it and add to the README's install section that the check needs the plugin or a
clone.

- [ ] **Step 6: Run everything and commit**

Run: `cd ~/perfectionist && python3 -m unittest discover -s tests -v && python3 skills/perfectionist-check/scripts/check.py --root . && claude plugin validate .`
Expected: all pass.

```bash
git add -A && git status --short
git commit -m "test: dogfood the contract and add skill behaviour scenarios" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

# Part B — the pragmatist repository

**Prerequisite:** the rename of claude-harness to pragmatist is merged in that repository (plugin
name `pragmatist`, commands `/pragmatist:*`). Check with
`grep '"name"' <pragmatist checkout>/.claude-plugin/plugin.json`. If it still says `harness`, stop
and tell the user; Part B waits for the rename. The checkout is currently `~/claude-harness`; use its
path as it stands then.

### Task 13: `guard.py` — the `Skill` branch

**Files:**
- Modify: `<pragmatist>/hooks/guard.py`, `<pragmatist>/hooks/hooks.json`
- Test: `<pragmatist>/tests/test_guard_skill.py`

**Interfaces:**
- Produces: `REPLACED_SKILLS: dict[str, str]` (empty in v1), `perfectionist_enabled(cwd: str) -> bool`,
  `skill_decision(data: dict, replaced: dict) -> Optional[dict]`.

- [ ] **Step 1: Write the failing tests `tests/test_guard_skill.py`**

```python
import importlib.util
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("pragmatist_guard", os.path.join(ROOT, "hooks", "guard.py"))
guard = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = guard
spec.loader.exec_module(guard)

REPLACED = {"brainstorming": "perfectionist-think"}


class SkillDecisionTest(unittest.TestCase):
    def project(self, readme):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        if readme is not None:
            os.makedirs(os.path.join(tmp.name, "docs", "features"))
            with open(os.path.join(tmp.name, "docs", "features", "README.md"), "w") as fh:
                fh.write(readme)
        sub = os.path.join(tmp.name, "src")
        os.makedirs(sub)
        return sub  # hooks may run from a subdirectory

    def decide(self, skill, readme):
        data = {"tool_name": "Skill", "tool_input": {"skill": skill}, "cwd": self.project(readme)}
        return guard.skill_decision(data, REPLACED)

    def test_denies_replaced_skill_in_perfectionist_project(self):
        out = self.decide("superpowers:brainstorming", "---\nperfectionist: standard\n---\n# Features\n")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("perfectionist-think", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_allows_in_projects_without_the_key(self):
        self.assertIsNone(self.decide("brainstorming", "# Features\n"))
        self.assertIsNone(self.decide("brainstorming", None))

    def test_allows_other_skills(self):
        self.assertIsNone(self.decide("pdf", "---\nperfectionist: standard\n---\n"))

    def test_v1_denies_nothing(self):
        self.assertEqual(guard.REPLACED_SKILLS, {})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

Run: `cd <pragmatist> && python3 -m unittest discover -s tests -v`
Expected: ERROR — `guard` has no attribute `skill_decision`.

- [ ] **Step 3: Add to `hooks/guard.py`** (above `main`)

```python
# Superpowers workflow skills and the perfectionist stage that replaces each one. A skill is denied
# only once its replacement has shipped: each perfectionist stage adds its entry when it ships.
#   "brainstorming": "perfectionist-think"                    (perfectionist sub-project 2)
#   "writing-plans": "perfectionist-plan"                     (sub-project 3)
#   "executing-plans": "perfectionist-build"                  (sub-project 4)
#   "subagent-driven-development": "perfectionist-build"      (sub-project 4)
#   "finishing-a-development-branch": "perfectionist-finish"  (sub-project 5)
REPLACED_SKILLS = {}


def perfectionist_enabled(cwd):
    """True when the nearest docs/features/README.md up from cwd has a `perfectionist:` key."""
    d = os.path.abspath(cwd or ".")
    while True:
        readme = os.path.join(d, "docs", "features", "README.md")
        if os.path.isfile(readme):
            try:
                with open(readme, encoding="utf-8", errors="replace") as fh:
                    head = fh.read(4096)
            except OSError:
                return False
            block = re.match(r"^---\s*\n(.*?)\n---", head, re.S)
            return bool(block and re.search(r"^perfectionist:\s*\S", block.group(1), re.M))
        parent = os.path.dirname(d)
        if parent == d:
            return False
        d = parent


def skill_decision(data, replaced):
    """Deny payload for a replaced workflow skill in a perfectionist project, else None."""
    name = str((data.get("tool_input") or {}).get("skill", "")).split(":")[-1]
    replacement = replaced.get(name)
    if not replacement or not perfectionist_enabled(data.get("cwd")):
        return None
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": (
            f"[pragmatist guard] This project keeps perfectionist feature docs: "
            f"use the {replacement} skill instead of {name}."
        ),
    }}
```

In `main`, right after the stdin JSON is parsed and before the `Read` branch:

```python
    if data.get("tool_name") == "Skill":
        decision = skill_decision(data, REPLACED_SKILLS)
        if decision:
            print(json.dumps(decision))
        return 0
```

In `hooks/hooks.json`, change the PreToolUse matcher from `"Bash|Read"` to `"Bash|Read|Skill"`.

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 5: Live check — open question 2**

Temporarily set `REPLACED_SKILLS = {"brainstorming": "perfectionist-think"}` (do not commit this).
In a throwaway repo with `docs/features/README.md` holding `perfectionist: standard`:

```bash
claude -p "Use the brainstorming skill to design a todo app." --plugin-dir <pragmatist>
```

Expected: the reply reports the skill was denied and names `perfectionist-think`. Then, in an
interactive `claude --plugin-dir <pragmatist>` session in the same repo, type `/brainstorming`:
it must load (typed skills bypass the hook). Revert `REPLACED_SKILLS` to `{}` and confirm with
`git diff hooks/guard.py` that only the intended changes remain. Record the result under open
question 2 in `~/perfectionist/docs/changes/v1-doc-contract/proposal.md`, and commit that in the
perfectionist repo:

```bash
git -C ~/perfectionist commit -am "docs: record the Skill hook verification" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Commit in pragmatist**

```bash
git add hooks/guard.py hooks/hooks.json tests/test_guard_skill.py
git commit -m "feat(guard): deny replaced workflow skills in perfectionist projects" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 14: pragmatist depends on perfectionist

**Files:**
- Modify: `<pragmatist>/.claude-plugin/marketplace.json`, `<pragmatist>/.claude-plugin/plugin.json`,
  `<pragmatist>/commands/setup-project.md`, `<pragmatist>/README.md`

- [ ] **Step 1: Add the marketplace entry** — append to `plugins` in `marketplace.json`:

```json
{
  "name": "perfectionist",
  "source": { "source": "github", "repo": "mukhtarfauzi/perfectionist" },
  "description": "Living per-feature documentation: one doc per feature, corrected in place, cited against the code.",
  "category": "productivity"
}
```

- [ ] **Step 2: Declare the dependency** — add to `plugin.json`:

```json
"dependencies": ["perfectionist"]
```

- [ ] **Step 3: Offer setup at the end of `/pragmatist:setup-project`** — append to
  `commands/setup-project.md`:

```markdown
## Last step: feature docs

Ask whether this project should keep living feature docs with perfectionist. If yes, tell the user
to type `/perfectionist:perfectionist-setup`; it runs only when the user types it.
```

- [ ] **Step 4: README** — in pragmatist's README, under install, add one line: "Installing
  pragmatist also installs perfectionist (living feature docs). See
  https://github.com/mukhtarfauzi/perfectionist."

- [ ] **Step 5: Validate and commit**

Run: `claude plugin validate .`
Expected: passes. A warning that `perfectionist` cannot be resolved yet is acceptable until Task 16;
an error about the `dependencies` field is not — then read the current plugin reference and fix the
field shape.

```bash
git add .claude-plugin commands/setup-project.md README.md
git commit -m "feat: depend on perfectionist and offer its setup" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

# Part C — archive and publish

### Task 15: Archive `v1-doc-contract`

**Files:**
- Create: `~/perfectionist/docs/features/doc-contract.md`
- Delete: `~/perfectionist/docs/changes/v1-doc-contract/`
- Modify: `~/perfectionist/docs/features/README.md` (index, via the check)

Follow the archive procedure in `skills/perfectionist/SKILL.md` §5. This is the first real use of it.

- [ ] **Step 1: Write `docs/features/doc-contract.md`** from the proposal, **as the code turned
  out**. Start from this, then re-read each cited file and correct anything that differs:

```markdown
---
feature: Document contract
status: in-progress
paths:
  - skills/perfectionist/**
  - skills/perfectionist-setup/**
  - skills/perfectionist-check/**
  - hooks/**
---
# Document contract

## 1. What it is
One living document per feature in `docs/features/`, corrected in place as the code changes, with
every claim about code citing the file it describes. Large changes are proposed in
`docs/changes/<name>/` and merged into the feature docs when done.

## 2. What exists
- The `perfectionist` skill defines the set-up check, where documents go, the large-or-small rule,
  the feature-doc rules and the archive procedure: `skills/perfectionist/SKILL.md`. Templates:
  `skills/perfectionist/references/feature-doc.md`, `skills/perfectionist/references/proposal.md`.
- `skills/perfectionist-setup/SKILL.md` sets a project up once, typed by the user only. It detects
  existing formats, asks format and language, writes the README, proposes a CLAUDE.md block, ignores
  the personal plans folder, offers a CI step and builds the index.
- `skills/perfectionist-check/scripts/check.py` checks citations, required sections, frontmatter and
  status, warns on unmatched `paths:` globs, unarchived change folders and a stale index, and
  rewrites the index with `--fix-index`. `skills/perfectionist-check/SKILL.md` explains each message.
- `hooks/remind.py`, registered in `hooks/hooks.json`, tells Claude once per feature per session
  which doc covers a file it edited.
- Unit tests in `tests/`; live skill scenarios in `tests/behaviour/run.py`; CI in
  `.github/workflows/ci.yml`.

## 3. What is missing
- [ ] Verify that installing pragmatist from its marketplace installs perfectionist (open question 1).

## 4. Contracts
- **Config** (`docs/features/README.md` frontmatter): `perfectionist: standard | project`, `language: <code>`.
- **Feature doc frontmatter:** `feature`, `status` (proposed · in-progress · done · retired), `paths` (globs).
- **Proposal frontmatter:** `change`, `status` (draft · approved · in-progress), `features`.
- **Check CLI:** `python3 check.py [--root DIR] [--fix-index] [--version]`; exit 0 clean or
  warnings, 1 errors, 2 usage or config. Problem lines: `error:`/`warning:` then `doc:line → token → reason`.
- **Hook output:** PostToolUse `hookSpecificOutput.additionalContext`, one line per newly matched feature.

## 6. Decisions
(Copy the Decisions table from `proposal.md` here verbatim, then append these rows.)

| Decision | Choice | Why |
|---|---|---|
| What is a citation | also requires a path-like token; globs and placeholders excluded | `owner/repo`, branch names and `<name>` would otherwise fail the check |
| What is checked | `docs/features/*.md` only | proposals cite code that does not exist yet |
| `project` format | citations and `paths:` only | the project's own contract governs structure |
| Stale index | warning without `--fix-index` | CI stays read-only; finish rewrites it |
| Superpowers enforcement | turns on per stage as each perfectionist stage ships | denying a skill with no replacement leaves no workflow |
| CI copy of the check | vendored into `.github/scripts/` by setup | offline and reviewable; no download in CI |

## 7. Open questions
1. Does installing pragmatist install perfectionist through `dependencies`? Verified in Task 16.

(Add any of the proposal's questions 2–5 that Tasks 7, 12 and 13 recorded as unresolved.)

## 8. Acceptance criteria
- Setting up an empty repository creates `docs/features/README.md` with `perfectionist: standard`,
  a CLAUDE.md block and a `.gitignore` entry, after at most one question.
- Setting up a repository with existing feature docs asks whether to keep their format, and changes
  none of them.
- A feature doc citing a missing file or line makes the check exit 1 and name the doc, line and token.
- Editing a file under a feature's `paths:` shows one reminder naming that feature's doc, once per session.
- Asking for a small change edits the feature doc in the same commit as the code; asking for a new
  feature writes `docs/changes/<name>/proposal.md`.

## History
- <YYYY-MM-DD> · v1-doc-contract · <PR or commit>
```

Fill the History line with today's date and the commit hash. Re-read every cited file and correct
any statement the code does not bear out.

- [ ] **Step 2: Delete the change folder and rebuild the index**

```bash
cd ~/perfectionist
git rm -r docs/changes/v1-doc-contract
python3 skills/perfectionist-check/scripts/check.py --root . --fix-index
```

Expected: `0 error(s)`. Fix any citation the check reports, then rerun until it is clean.

- [ ] **Step 3: Run everything**

Run: `python3 -m unittest discover -s tests -v && claude plugin validate .`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add docs/features
git commit -m "docs: archive v1-doc-contract" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Hand over the merge**

Tell the user the branch `v1-doc-contract` is archived and ready, show `git log --oneline main..v1-doc-contract`,
and ask whether to merge it into `main`. Do not merge without their yes.

---

### Task 16: Publish and verify the dependency

**Requires the user's explicit OK** to create the public GitHub repository and to push.

- [ ] **Step 1: Ask, then publish perfectionist**

Ask: "Create the public repository `mukhtarfauzi/perfectionist` and push `main`?" Only on a yes:

```bash
cd ~/perfectionist && gh repo create mukhtarfauzi/perfectionist --public --source . --push \
  --description "Living per-feature documentation for coding agents"
```

- [ ] **Step 2: Open question 1 — does the dependency install?** Use a throwaway config so the
  user's own `~/.claude` is untouched:

```bash
export CLAUDE_CONFIG_DIR=$(mktemp -d)
claude plugin marketplace add <pragmatist checkout path>
claude plugin install pragmatist@pragmatist
claude plugin list
unset CLAUDE_CONFIG_DIR
```

Expected: `claude plugin list` shows both `pragmatist` and `perfectionist`. If perfectionist is
missing, read the current plugin-dependencies reference, adjust pragmatist's `plugin.json` or
marketplace entry, commit there, and repeat.

- [ ] **Step 3: Absorb the §3 item**

In `~/perfectionist/docs/features/doc-contract.md`: remove the §3 checkbox, write the verified
behaviour into §2 ("Installing pragmatist installs perfectionist through `dependencies`; verified on
Claude Code <version>"), remove question 1 from §7, set `status: done` if §3 is now empty. Run the
check with `--fix-index`, then:

```bash
git add docs/features
git commit -m "docs: record that pragmatist installs perfectionist" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Pushing this commit, and pushing pragmatist, again need the user's OK.
