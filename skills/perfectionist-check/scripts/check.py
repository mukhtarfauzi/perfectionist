#!/usr/bin/env python3
"""perfectionist-check: verify feature docs against the code they cite, and keep the index current.

Usage: python3 check.py [--root DIR] [--fix-index]

Exit codes: 0 clean or warnings only · 1 errors · 2 usage or configuration error.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import posixpath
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
    """A frontmatter block exists but is malformed.

    body_start is the 0-based index of the first line after the block, or 0 when the block is
    not closed, so the body can still be scanned for citations.
    """

    def __init__(self, message: str, body_start: int = 0) -> None:
        super().__init__(message)
        self.body_start = body_start


class ConfigError(ValueError):
    """The project is not set up, or its config is invalid."""


# --- frontmatter: the few keys check.py reads, from a small YAML subset ---

KNOWN_KEYS = ("perfectionist", "language", "feature", "status", "paths")
BLOCK_SCALAR = re.compile(r"^[|>][+-]?\d*$")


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


def _parse_block(lines: list) -> dict:
    """Parse frontmatter lines. Keys outside KNOWN_KEYS may have any shape and are skipped:
    their indented lines (nested maps, block-scalar bodies, list items) are ignored."""
    data: dict = {}
    key = None
    for number, raw in enumerate(lines, start=2):
        line = _strip_comment(raw).rstrip()
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        indented = line[0] in " \t"
        known = key in KNOWN_KEYS
        if stripped == "-" or stripped.startswith("- "):
            if key is None:
                raise FrontmatterError(f"line {number}: list item without a list key")
            if not known:
                continue
            if not isinstance(data.get(key), list):
                raise FrontmatterError(f"line {number}: list item under '{key}', which is not a list")
            data[key].append(_scalar(stripped[1:]))
            continue
        if indented:
            if key is None:
                raise FrontmatterError(f"line {number}: expected 'key: value'")
            if known:
                raise FrontmatterError(f"line {number}: '{key}' must be a plain value or a list")
            continue
        match = re.match(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$", line)
        if not match:
            raise FrontmatterError(f"line {number}: expected 'key: value'")
        key, value = match.group(1), (match.group(2) or "").strip()
        known = key in KNOWN_KEYS
        if known and (value.startswith("{") or BLOCK_SCALAR.match(value)):
            raise FrontmatterError(f"line {number}: '{key}' must be a plain value or a list")
        if not value or BLOCK_SCALAR.match(value):
            data[key] = []
        elif value.startswith("["):
            if not value.endswith("]"):
                if known:
                    raise FrontmatterError(f"line {number}: unclosed list")
                data[key] = []
                continue
            inner = value[1:-1].strip()
            data[key] = [_scalar(v) for v in inner.split(",")] if inner else []
        else:
            data[key] = _scalar(value)
    return data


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
    try:
        return _parse_block(lines[1:end]), end + 1
    except FrontmatterError as exc:
        exc.body_start = end + 1
        raise


# --- globs: "*" stays within a path segment, "**" spans any number of segments;
# a trailing "/" means everything below, and a leading "./" is ignored ---

def glob_to_regex(pattern: str) -> "re.Pattern[str]":
    pattern = pattern.strip()
    while pattern.startswith("./"):
        pattern = pattern[2:]
    if pattern.endswith("/"):
        pattern += "**"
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


class RepoIndex:
    """The files a citation may point at: what list_files returns, computed once per run.

    A directory exists when any listed file is under it.
    """

    def __init__(self, root: str) -> None:
        self.root = root
        self.files = list_files(root)
        self.file_set = set(self.files)
        self.dirs = set()
        for rel in self.files:
            parent = posixpath.dirname(rel)
            while parent and parent not in self.dirs:
                self.dirs.add(parent)
                parent = posixpath.dirname(parent)

    def exists(self, rel: str) -> bool:
        rel = posixpath.normpath(rel)
        if rel == ".":
            return True
        if rel in self.file_set or rel in self.dirs:
            return True
        # A symlinked directory is one entry in the list; what lies behind it is not listed.
        parts = rel.split("/")
        for i in range(1, len(parts)):
            prefix = "/".join(parts[:i])
            if prefix in self.file_set and os.path.islink(os.path.join(self.root, prefix)):
                return os.path.exists(os.path.join(self.root, rel))
        return False


# --- markdown scanning and citations ---

# Single-backtick spans only: ``double backticks`` render the same and are never a citation.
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


def parse_citation(token: str, root: str, index: Optional[RepoIndex] = None
                   ) -> Optional[tuple[str, Optional[int], Optional[int]]]:
    """Return (path, start, end) when token is a citation, else None.

    A citation has no spaces, does not start with "/", has no "://" and none of NOT_A_PATH;
    contains "/" or ends in ":<line>" or ":<start>-<end>"; has no ":" left once that suffix is
    stripped (so a Dart "package:" URI is not one); and looks like a repository path: its first
    segment exists in the repository, or it contains "/" and ends in a file extension.
    """
    index = index or RepoIndex(root)
    if not token or any(c.isspace() for c in token) or any(c in NOT_A_PATH for c in token):
        return None
    if token.startswith("/") or "://" in token:
        return None
    match = LINE_SUFFIX.match(token)
    path = match.group("path")
    start = int(match.group("start")) if match.group("start") else None
    end = int(match.group("end")) if match.group("end") else start
    if ":" in path:
        return None
    if "/" not in path and start is None:
        return None
    first = path.split("/")[0]
    if not (index.exists(first) or ("/" in path and EXTENSION.search(path))):
        return None
    return path, start, end


def check_citation(root: str, path: str, start: Optional[int], end: Optional[int],
                   index: Optional[RepoIndex] = None) -> Optional[str]:
    """Return why the citation is broken, or None when it resolves.

    A path resolves when it is among the repository's files (see RepoIndex), so a gitignored
    or generated file that happens to exist locally is "no such file", as it is in CI.
    """
    index = index or RepoIndex(root)
    real_root = os.path.realpath(root)
    target = os.path.realpath(os.path.join(root, path))
    if target != real_root and not target.startswith(real_root + os.sep):
        return "points outside the repository"
    if not index.exists(path) or not os.path.exists(target):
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


SYMBOL = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*$")
SYMBOL_WITH_LINE = re.compile(r"^[A-Za-z_][\w.]*:\d")


def split_symbol(token: str) -> tuple[str, Optional[str], bool]:
    """Split "path#name" into (path, name, is_citation).

    name is None when the token has no "#", or when what follows it is an anchor rather than a
    name; then only the path is checked. A name with a line suffix is not a citation.
    """
    if "#" not in token:
        return token, None, True
    path, after = token.split("#", 1)
    if SYMBOL.match(after):
        return path, after, True
    return path, None, not SYMBOL_WITH_LINE.match(after)


def check_symbol(root: str, path: str, name: str) -> Optional[str]:
    """Return why "path#name" is broken, or None when every dotted part of name is a whole word
    in the file. Markdown files match case-insensitively, since the name is a heading word."""
    target = os.path.join(root, path)
    if os.path.isdir(target):
        return "is a directory, so it has no names"
    with open(target, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    flags = re.IGNORECASE if path.lower().endswith((".md", ".markdown")) else 0
    for part in name.split("."):
        if not re.search(rf"(?<!\w){re.escape(part)}(?!\w)", text, flags):
            return f"no '{part}' in the file"
    return None


def citation_errors(root: str, rel_doc: str, lines: list, start: int,
                    index: Optional[RepoIndex] = None) -> list:
    index = index or RepoIndex(root)
    errors = []
    for number, line in body_lines(lines, start):
        for match in INLINE_CODE.finditer(line):
            token = match.group(1).strip()
            path_token, name, is_citation = split_symbol(token)
            cited = parse_citation(path_token, root, index) if is_citation else None
            if cited is None or (name is not None and cited[1] is not None):
                continue
            reason = check_citation(root, *cited, index)
            if reason is None and name is not None:
                reason = check_symbol(root, cited[0], name)
            if reason:
                errors.append(f"{rel_doc}:{number} → {token} → {reason}")
    return errors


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
        text = fh.read()
    try:
        meta, _ = parse_frontmatter(text)
    except FrontmatterError as exc:
        raise ConfigError(f"{README}: {exc}") from exc
    if not meta or "perfectionist" not in meta:
        raise ConfigError(f"{README} has no 'perfectionist:' key; run perfectionist-setup first")
    if meta["perfectionist"] not in FORMATS:
        raise ConfigError(f"{README}: perfectionist must be one of {', '.join(FORMATS)}")
    start, end = text.find(INDEX_START), text.find(INDEX_END)
    if (start == -1) != (end == -1) or (start != -1 and end < start):
        raise ConfigError(
            f"{README}: index markers are broken; keep both {INDEX_START} and {INDEX_END} "
            "in that order, or delete both"
        )
    return meta


def check_feature_doc(root: str, rel_doc: str, fmt: str, report: Report, index: RepoIndex) -> None:
    path = os.path.join(root, rel_doc)
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        why = "broken symlink" if os.path.islink(path) and not os.path.exists(path) else (
            exc.strerror or str(exc))
        report.errors.append(f"{rel_doc} → cannot read → {why}")
        return
    lines = text.split("\n")
    meta = None
    body_start = 0
    try:
        meta, body_start = parse_frontmatter(text)
    except FrontmatterError as exc:
        body_start = exc.body_start
        # The project's own contract governs structure, so there it is only a warning.
        target = report.warnings if fmt == "project" else report.errors
        target.append(f"{rel_doc} → invalid frontmatter → {exc}")
    else:
        if fmt == "standard":
            check_standard(rel_doc, meta, lines, body_start, report)
    report.errors.extend(citation_errors(root, rel_doc, lines, body_start, index))
    if meta and isinstance(meta.get("feature"), str) and meta["feature"]:
        report.features.append({
            "rel": rel_doc,
            "feature": meta["feature"],
            "doc": os.path.basename(rel_doc),
            "status": str(meta.get("status", "")),
            "paths": as_list(meta.get("paths")),
        })


def check_standard(rel_doc: str, meta: Optional[dict], lines: list, body_start: int,
                   report: Report) -> None:
    """Frontmatter, status and required sections: checked only under the standard format."""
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


def run_checks(root: str, config: dict, fix_index: bool = False) -> Report:
    report = Report()
    fmt = config["perfectionist"]
    index = RepoIndex(root)
    for name in sorted(os.listdir(os.path.join(root, FEATURES_DIR))):
        if name.endswith(".md") and name != "README.md":
            check_feature_doc(root, f"{FEATURES_DIR}/{name}", fmt, report, index)
    report.warnings.extend(glob_warnings(report.features, index.files))
    report.warnings.extend(change_warnings(root))
    readme_path = os.path.join(root, README)
    # surrogateescape: bytes that are not UTF-8 survive the rewrite by --fix-index unchanged.
    with open(readme_path, encoding="utf-8", errors="surrogateescape") as fh:
        readme = fh.read()
    updated = apply_index(readme, render_index(report.features))
    if updated != readme:
        if fix_index:
            with open(readme_path, "w", encoding="utf-8", errors="surrogateescape") as fh:
                fh.write(updated)
            report.notes.append(f"{README}: index updated")
        else:
            report.warnings.append(f"{README} → index is out of date; run with --fix-index")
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
    try:
        report = run_checks(root, config, fix_index=args.fix_index)
    except Exception as exc:  # exit 1 means "doc errors", so a crash must not look like one
        print(f"check.py: unexpected error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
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
