#!/usr/bin/env python3
"""Enforce the no-em-dash rule across the repo.

Usage: python3 scripts/check_style.py

Scans every tracked text file (and fixtures) for em dashes and en dashes.
Exits 1 with file:line locations if any are found. Run before committing
and after generating any copy.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BANNED = {"\u2014": "em dash", "\u2013": "en dash"}
SKIP_DIRS = {".git", "__pycache__", "node_modules"}
TEXT_SUFFIXES = {".py", ".md", ".csv", ".json", ".txt", ".yml", ".yaml", ".example", ".gitignore"}


def scan(path):
    hits = []
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return hits
    for lineno, line in enumerate(text.splitlines(), start=1):
        for char, label in BANNED.items():
            if char in line:
                hits.append(f"{path.relative_to(REPO_ROOT)}:{lineno}: {label}")
    return hits


def main():
    hits = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name != ".gitignore":
            continue
        hits.extend(scan(path))

    if hits:
        print(f"FAIL: {len(hits)} banned dash(es) found:")
        for h in hits:
            print(f"  {h}")
        sys.exit(1)
    print("OK: no em dashes or en dashes in the repo")


if __name__ == "__main__":
    main()
