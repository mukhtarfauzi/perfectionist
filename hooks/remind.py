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


def save_state(path: str, state: dict) -> None:
    """Write state beside path under a random name (mkstemp: O_EXCL, mode 0600), then rename it
    over path. A symlink planted at path in the shared temp directory is replaced, never followed."""
    fd, tmp = tempfile.mkstemp(prefix=".perfectionist-remind-", suffix=".tmp", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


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
    save_state(spath, {"reminded": sorted(reminded), "cache": cache})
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
