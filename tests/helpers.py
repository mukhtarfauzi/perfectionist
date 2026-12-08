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


BUILD_SCRIPTS = os.path.join(ROOT, "skills", "perfectionist-build", "scripts")


def run_build(script: str, cwd: str, *args: str) -> subprocess.CompletedProcess:
    """Run one of perfectionist-build's scripts from cwd."""
    return subprocess.run([sys.executable, os.path.join(BUILD_SCRIPTS, script), *args],
                          cwd=cwd, capture_output=True, text=True)
