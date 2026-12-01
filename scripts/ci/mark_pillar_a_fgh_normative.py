#!/usr/bin/env python3
"""Mark Pillar A/F/G/H documents and BMCP 1.2.17 normative.

Default mode checks without modifying files.
Use --apply to apply changes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PILLARS = (
    "05-memory-runtime",
    "06-memory-context",
    "07-agent-integration",
    "08-bmcp-protocol",
)

OVERVIEW = (
    "05-memory-runtime/runtime-overview.md",
    "docs/en/05-memory-runtime/runtime-overview.md",
    "docs/zh-CN/05-memory-runtime/runtime-overview.md",
)

INDEXES = (
    "08-bmcp-protocol/protocol-index.md",
    "08-bmcp-protocol/protocol-index.zh-CN.md",
)

SCHEMA = (
    "08-bmcp-protocol/schemas/"
    "bmcp.coc-jf10-unified-1.2.17.schema.json"
)


def markdown_files() -> set[Path]:
    files: set[Path] = set()

    for pillar in PILLARS:
        for directory in (
            ROOT / pillar,
            ROOT / "docs" / "en" / pillar,
            ROOT / "docs" / "zh-CN" / pillar,
        ):
            if directory.is_dir():
                files.update(directory.rglob("*.md"))

    return files


def update_frontmatter(text: str) -> str:
    match = re.match(r"\A(---\r?\n)(.*?)(\r?\n---(?:\r?\n|\Z))", text, re.DOTALL)
    if not match:
        return text

    frontmatter = match.group(2)
    frontmatter = re.sub(
        r"(?m)^(\s*decision_status:\s*)Draft(\s*(?:#.*)?)$",
        r"\1DECIDED\2",
        frontmatter,
    )
    frontmatter = re.sub(
        r"(?m)^(\s*normative_status:\s*)Informative(\s*(?:#.*)?)$",
        r"\1Normative\2",
        frontmatter,
    )

    return match.group(1) + frontmatter + match.group(3) + text[match.end():]


def update_overview(text: str) -> str:
    for number in range(1, 10):
        identifier = f"F-TC-{number:02d}"
        pattern = re.compile(
            r"(?m)^([ \t]*\|[^\n]*\b"
            + re.escape(identifier)
            + r"\b[^\n]*\|[^\n]*?)\bPENDING\b",
        )
        text = pattern.sub(
            lambda m: re.sub(r"\bPENDING\b", "ACCEPTED", m.group(1)),
            text,
        )

    lines = text.splitlines(keepends=True)
    in_signature_table = False
    output = []

    for line in lines:
        if re.search(r"Consolidated cross-owner signature", line, re.IGNORECASE):
            in_signature_table = True

        if in_signature_table and line.lstrip().startswith("|"):
            line = re.sub(r"\bPENDING\b", "ACCEPTED", line)
            line = re.sub(r"\bCANDIDATE\b", "DECIDED", line)

        elif in_signature_table and line.strip() and not line.lstrip().startswith("|"):
            in_signature_table = False

        output.append(line)

    return "".join(output)


def update_index(text: str) -> str:
    lines = text.splitlines(keepends=True)
    output = []

    for line in lines:
        if "1.2.17" in line:
            line = re.sub(r"\bCANDIDATE\b", "NORMATIVE", line)
            line = re.sub(r"\bDraft\b", "NORMATIVE", line)
            line = re.sub(r"\bPENDING\b", "NORMATIVE", line)

        output.append(line)

    return "".join(output)


def update_schema(text: str) -> str:
    data = json.loads(text)
    data["x-normative-status"] = "NORMATIVE"
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def build_changes() -> dict[Path, str]:
    changes: dict[Path, str] = {}

    for path in sorted(markdown_files()):
        original = path.read_text(encoding="utf-8")
        updated = update_frontmatter(original)

        relative = path.relative_to(ROOT).as_posix()

        if relative in OVERVIEW:
            updated = update_overview(updated)

        if relative in INDEXES:
            updated = update_index(updated)

        if updated != original:
            changes[path] = updated

    schema_path = ROOT / SCHEMA
    if schema_path.is_file():
        original = schema_path.read_text(encoding="utf-8")
        updated = update_schema(original)
        if updated != original:
            changes[schema_path] = updated

    return changes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    try:
        changes = build_changes()

        if args.check:
            if changes:
                for path in sorted(changes):
                    print(f"NEEDS_UPDATE: {path.relative_to(ROOT)}")
                print(f"FAIL: {len(changes)} file(s) need updating.")
                return 1

            print("PASS: all normative markers are up to date.")
            return 0

        for path, content in sorted(changes.items()):
            path.write_text(content, encoding="utf-8", newline="")
            print(f"UPDATED: {path.relative_to(ROOT)}")

        print(f"PASS: updated {len(changes)} file(s).")
        return 0

    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
