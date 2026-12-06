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


def _strip_comment(raw: str) -> str:
    """Drop a trailing ' #' comment unless the '#' sits inside a quoted span.

    A quote opens a span only at the start of a value (after ':', '-', '[' or ','),
    so an apostrophe inside a plain scalar such as "don't" does not hide a comment.
    """
    quote = None
    previous = ""
    for i, char in enumerate(raw):
        if quote:
            if char == quote:
                quote = None
        elif char in "'\"" and previous in ("", ":", "-", "[", ","):
            quote = char
        elif char == "#" and i > 0 and raw[i - 1].isspace():
            return raw[:i]
        if not char.isspace():
            previous = char
    return raw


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
        line = _strip_comment(raw).rstrip()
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
