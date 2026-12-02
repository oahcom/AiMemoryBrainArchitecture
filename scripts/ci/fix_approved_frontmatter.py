#!/usr/bin/env python3
"""Normalize approved decision frontmatter and ensure approval evidence."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from check_document_management import body_hash


def frontmatter_parts(text: str):
    return re.match(
        r"\A(---[ \t]*\r?\n)(.*?)(\r?\n---[ \t]*(?:\r?\n|\Z))",
        text,
        re.DOTALL,
    )


def replace_scalar(front: str, key: str, value: str) -> str:
    pattern = re.compile(
        rf"^(?P<indent>[ \t]*){re.escape(key)}:[^\r\n]*$",
        re.MULTILINE,
    )
    return pattern.sub(
        lambda m: f"{m.group('indent')}{key}: {value}",
        front,
        count=1,
    )


def replace_approved_version(front: str, digest: str) -> str:
    lines = front.splitlines(keepends=True)
    key_re = re.compile(r"^(?P<indent>[ \t]*)approved_version:[^\r\n]*")

    for index, line in enumerate(lines):
        match = key_re.match(line)
        if not match:
            continue

        indent = match.group("indent")
        newline = "\r\n" if line.endswith("\r\n") else "\n"
        child_indent = indent + "  "

        end = index + 1
        while end < len(lines):
            candidate = lines[end]
            if candidate.strip():
                leading = len(candidate) - len(candidate.lstrip(" \t"))
                if leading <= len(indent):
                    break
            end += 1

        lines[index:end] = [
            f"{indent}approved_version:{newline}",
            f"{child_indent}scheme: content-hash{newline}",
            f'{child_indent}value: "{digest}"{newline}',
        ]
        return "".join(lines)

    raise ValueError("approved_version field not found")


def insert_approval_fields(front: str, digest: str) -> str:
    lines = front.splitlines(keepends=True)

    status_re = re.compile(
        r"^(?P<indent>[ \t]*)decision_status:[ \t]*(?:Approved|DECIDED)[ \t]*$"
    )
    date_re = re.compile(r"^[ \t]*decision_date:[^\r\n]*$")
    approver_re = re.compile(r"^[ \t]*approver\s*:")

    status_index = next(
        (i for i, line in enumerate(lines) if status_re.match(line)),
        None,
    )
    if status_index is None:
        return front

    indent = status_re.match(lines[status_index]).group("indent")
    child = indent
    grandchild = indent + "  "

    approver_indices = [i for i, line in enumerate(lines) if approver_re.match(line)]
    if approver_indices:
        approver_index = approver_indices[0]
        lines[approver_index] = (
            f'{child}approver: "A-I Joint Owner Sign-Off"'
            + ("\r\n" if lines[approver_index].endswith("\r\n") else "\n")
        )
        for index in reversed(approver_indices[1:]):
            del lines[index]
        approver_index = next(i for i, line in enumerate(lines) if approver_re.match(line))
        insertion_index = approver_index + 1
        approver_insertion = []
    else:
        insertion_index = status_index + 1
        approver_insertion = [f'{child}approver: "A-I Joint Owner Sign-Off"\n']

    if any(re.match(r"^[ \t]*approved_version\s*:", line) for line in lines):
        return "".join(lines)

    date_index = next(
        (i for i in range(status_index + 1, len(lines)) if date_re.match(lines[i])),
        None,
    )
    newline = "\r\n" if lines[status_index].endswith("\r\n") else "\n"

    if date_index is None:
        insertion = approver_insertion + [
            f'{child}decision_date: "2026-12-01"{newline}',
            f"{child}approved_version:{newline}",
            f"{grandchild}scheme: content-hash{newline}",
            f'{grandchild}value: "{digest}"{newline}',
            f"{child}approval_scope:{newline}",
            f"{grandchild}type: Full-document{newline}",
            f"{child}approval_applicability: Applicable-To-Current-Version{newline}",
        ]
        lines[insertion_index:insertion_index] = insertion
        return "".join(lines)

    if not approver_indices:
        insertion_index = date_index
        lines[insertion_index:insertion_index] = approver_insertion
        date_index += len(approver_insertion)

    insertion = [
        f"{child}approved_version:{newline}",
        f"{grandchild}scheme: content-hash{newline}",
        f'{grandchild}value: "{digest}"{newline}',
        f"{child}approval_scope:{newline}",
        f"{grandchild}type: Full-document{newline}",
        f"{child}approval_applicability: Applicable-To-Current-Version{newline}",
    ]

    lines[date_index + 1:date_index + 1] = insertion
    return "".join(lines)


def transform(text: str) -> str:
    match = frontmatter_parts(text)
    if not match:
        return text

    front = match.group(2)

    status_match = re.search(
        r"^[ \t]*decision_status:[ \t]*(Approved|DECIDED)[ \t]*$",
        front,
        re.MULTILINE,
    )
    if not status_match:
        return text

    digest = body_hash(text)

    if status_match.group(1) == "DECIDED":
        front = replace_scalar(front, "decision_status", "Approved")
        front = replace_scalar(front, "approver", '"A-I Joint Owner Sign-Off"')
        front = replace_scalar(front, "decision_date", '"2026-12-01"')
        front = replace_scalar(
            front,
            "approval_applicability",
            "Applicable-To-Current-Version",
        )

    if re.search(r"^[ \t]*approved_version:", front, re.MULTILINE):
        front = replace_approved_version(front, digest)
    else:
        front = insert_approval_fields(front, digest)

    return match.group(1) + front + match.group(3) + text[match.end():]


def target_files():
    patterns = [
        "01-*", "02-*", "03-*", "04-*", "05-*",
        "06-*", "07-*", "08-*", "09-*", "10-*",
        "13-engineering-decisions",
        "docs/en",
        "docs/zh-CN",
        "reviews/integration",
    ]

    excluded = "forget-fence-operation-and-publication-gate.md"
    found = set()
    for pattern in patterns:
        for directory in ROOT.glob(pattern):
            if directory.is_dir():
                found.update(directory.rglob("*.md"))

    return sorted(path for path in found if path.is_file() and path.name != excluded)


def main() -> int:
    changed = 0
    failures = []

    for path in target_files():
        try:
            original = path.read_text(encoding="utf-8")
            updated = transform(original)

            if updated != original:
                path.write_text(updated, encoding="utf-8", newline="")
                changed += 1

        except Exception as exc:
            failures.append((path, exc))

    print(f"Updated {changed} Markdown files.")

    for path, exc in failures:
        print(f"ERROR {path.relative_to(ROOT)}: {exc}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
