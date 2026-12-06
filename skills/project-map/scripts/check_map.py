#!/usr/bin/env python3
"""Check a project's docs map (docs/map/) for problems.

Usage: python3 check_map.py <project root>

Errors make the map wrong or misleading and exit with code 1.
Warnings are worth a look but do not fail the check.
"""
import re
import sys
from pathlib import Path

# Limits from SKILL.md: a topic file is meant to be one cheap read, and the
# index is read at the start of every task.
MAX_TOPIC_LINES = 100
MAX_INDEX_LINES = 150
REQUIRED_SECTIONS = ["Current state", "Code", "Decisions", "Issues and fixes", "Related"]

ENTRY_RE = re.compile(r"^- (.+?) \| (.+?) → (\S+\.md)\s*$")
SYNCED_RE = re.compile(r"^Last synced: \d{4}-\d{2}-\d{2}\s*$", re.M)
# Things that look like line-number references: "file.py:45", "line 45", "L45", "lines 10-20"
LINE_REF_RE = re.compile(
    r"\.\w{1,5}:\d+\b|\blines? \d+|\bL\d+\b|\bسطر \d+|\bالسطر \d+", re.I
)
CODE_REF_RE = re.compile(r"^- `?([^`\s→]+)`?\s*→")


def read(path, errors):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        errors.append(f"{path}: cannot read ({e})")
        return None


def check_list_file(path, map_dir, errors, warnings, seen):
    """Check an index or area file; return the topic files it points to."""
    text = read(path, errors)
    if text is None:
        return
    for n, line in enumerate(text.splitlines(), 1):
        if not line.startswith("- "):
            continue
        m = ENTRY_RE.match(line)
        if not m:
            errors.append(f"{path.name} line {n}: not in the form '- <name> | <keywords> → <file>.md'")
            continue
        # every path in the map is relative to docs/map/, in the index and in area files
        target = (map_dir / m.group(3)).resolve()
        if not target.is_file():
            errors.append(f"{path.name} line {n}: points to {m.group(3)}, which does not exist")
            continue
        if target.parent.name == "areas":
            check_list_file(target, map_dir, errors, warnings, seen)
        else:
            seen.add(target)


def check_topic(path, root, errors, warnings):
    text = read(path, errors)
    if text is None:
        return
    lines = text.splitlines()
    name = f"topics/{path.name}"
    if len(lines) > MAX_TOPIC_LINES:
        errors.append(f"{name}: {len(lines)} lines (limit {MAX_TOPIC_LINES}); split it into two topics")
    headings = {l[3:].strip() for l in lines if l.startswith("## ")}
    for section in REQUIRED_SECTIONS:
        if section not in headings:
            warnings.append(f"{name}: no '## {section}' section")
    in_code = False
    for n, line in enumerate(lines, 1):
        if LINE_REF_RE.search(line):
            errors.append(f"{name} line {n}: looks like a line-number reference; use a function, class or heading name")
        if line.startswith("## "):
            in_code = line[3:].strip() == "Code"
            continue
        if in_code:
            m = CODE_REF_RE.match(line)
            if m and "(unverified)" not in line and not (root / m.group(1)).exists():
                errors.append(f"{name} line {n}: code path {m.group(1)} not found; correct it or mark it (unverified)")


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip())
        return 2
    root = Path(sys.argv[1]).resolve()
    map_dir = root / "docs" / "map"
    index = map_dir / "INDEX.md"
    errors, warnings = [], []

    if not index.is_file():
        print(f"ERROR: {index} not found")
        return 1

    index_text = read(index, errors) or ""
    if not SYNCED_RE.search(index_text):
        errors.append("INDEX.md: no 'Last synced: YYYY-MM-DD' line")
    if len(index_text.splitlines()) > MAX_INDEX_LINES:
        warnings.append(f"INDEX.md: over {MAX_INDEX_LINES} lines; group topics into areas (see SKILL.md)")

    seen = set()
    check_list_file(index, map_dir, errors, warnings, seen)

    topics_dir = map_dir / "topics"
    topic_files = sorted(topics_dir.glob("*.md")) if topics_dir.is_dir() else []
    if not topic_files:
        errors.append("docs/map/topics/ has no topic files")
    for path in topic_files:
        if path.resolve() not in seen:
            errors.append(f"topics/{path.name}: not listed in the index")
        check_topic(path, root, errors, warnings)

    for e in errors:
        print(f"ERROR: {e}")
    for w in warnings:
        print(f"WARNING: {w}")
    print(f"{len(topic_files)} topic files, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
