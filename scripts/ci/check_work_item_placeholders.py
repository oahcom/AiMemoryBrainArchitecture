#!/usr/bin/env python3
"""Fail when a Work Item evidence file's value slot is an unresolved placeholder.

AID-2026-566 merged with `@@SESSION@@` where `implementing_ai_session` belonged:
the manifest declared a session id, the evidence file declared a template
token, and nothing failed. `check_session_identity.py` only reads the evidence
file during `--preflight`, and only for entries whose manifest pair or evidence
blob changed; `check_document_management.py` governs frontmatter, not body
values. So the record shipped contradictory and every gate stayed green.

Rule: in `14-ai-development/work-items/*/session-evidence.md` and
`*/prompt-v*.md`, a line whose value slot is exactly one `@@TOKEN@@` is a
violation. "Value slot" means the line with its list marker, surrounding
backticks, quotes and emphasis removed, or the text after the first `": "` on
such a line (`implementing_ai_session: @@SESSION@@`).

Deliberate ceiling: a placeholder embedded in prose (`write @@FILE@@ <path>`,
`@@ -387,7 +387,7 @@` diff hunks, AID-2026-007's `@@FILE@@` output protocol) is
not a value slot and is not flagged. This is a static shape check; it cannot
tell an intentional template from a forgotten one, which is why it only fires
when the token IS the value. ponytail: readable-tree scan, no Git objects; the
gate runs on a checkout of the candidate tree, so working tree == head.

Exit codes: 0 PASS, 1 VIOLATION, 2 INCOMPLETE (work-items directory absent).

    python scripts/ci/check_work_item_placeholders.py
    python scripts/ci/check_work_item_placeholders.py --root some/tree
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

WORK_ITEMS = "14-ai-development/work-items"
FILE_GLOBS = ("*/session-evidence.md", "*/prompt-v*.md")
PLACEHOLDER = re.compile(r"@@[A-Za-z0-9_.:-]+@@")
WRAPPERS = re.compile(r"^(\*\*|__|`+|\"|')+|(\*\*|__|`+|\"|')+$")


def value_slot(text: str) -> str:
    """The line's value candidate: markers, wrappers and any `key: ` removed."""
    slot = re.sub(r"^\s*[-*+]\s+", "", text).strip()
    for _ in range(3):
        stripped = WRAPPERS.sub("", slot).strip()
        if stripped == slot:
            break
        slot = stripped
    if re.match(r"^[^:`]+:\s+", slot):
        slot = slot.split(": ", 1)[1]
        for _ in range(3):
            stripped = WRAPPERS.sub("", slot).strip()
            if stripped == slot:
                break
            slot = stripped
    return slot


def is_placeholder(slot: str) -> bool:
    return PLACEHOLDER.fullmatch(slot) is not None


def violations_in(path: Path, text: str) -> list[str]:
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if is_placeholder(value_slot(line)):
            found.append(f"{path.as_posix()}:{number}: unresolved placeholder value: {line.strip()}")
    return found


def scan(root: Path) -> tuple[list[str], int]:
    work_items = root / WORK_ITEMS
    files = sorted(
        path
        for pattern in FILE_GLOBS
        for path in work_items.glob(pattern)
        if path.is_file()
    )
    found: list[str] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            found.append(f"{path.relative_to(root).as_posix()}: cannot read: {exc}")
            continue
        try:
            relative = path.relative_to(root)
        except ValueError:
            relative = path
        found.extend(violations_in(relative, text))
    return found, len(files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not (root / WORK_ITEMS).is_dir():
        print(f"::error::INCOMPLETE: {WORK_ITEMS} is absent under {root}", file=sys.stderr)
        return 2

    found, scanned = scan(root)
    if found:
        for message in found:
            print(f"::error::{message}", file=sys.stderr)
        print(
            f"WORK ITEM PLACEHOLDERS: FAIL ({len(found)} violation(s) in {scanned} file(s))",
            file=sys.stderr,
        )
        return 1

    print(f"WORK ITEM PLACEHOLDERS: PASS ({scanned} file(s) scanned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
