#!/usr/bin/env python3
"""Repair responsibility-matrix.md frontmatter and canonical row positioning."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "01-system-architecture" / "responsibility-matrix.md"

sys.path.insert(0, str(ROOT / "scripts"))
from check_document_management import body_hash


def main() -> None:
    text = TARGET.read_text(encoding="utf-8")

    # Normalize whitespace-only lines and approval_scope indentation.
    text = re.sub(
        r"\n[ \t]*\n[ \t]*approval_scope:",
        "\n      approval_scope:",
        text,
    )

    lines = text.splitlines()

    marker = "      last_verification_note:"
    lines = [line for line in lines if not line.startswith(marker)]

    content = "\n".join(lines) + "\n"

    content = re.sub(
        r'(?m)^([ \t]*)approved_version:[ \t]*\{scheme:[ \t]*content-hash,[ \t]*value:[ \t]*"[^"]*"\}[ \t]*$',
        r'\1approved_version:\n\1  scheme: content-hash\n\1  value: ""',
        content,
    )

    content = re.sub(
        r"(?m)^([ \t]*)approval_scope:[ \t]*\{type:[ \t]*Full-document\}[ \t]*$",
        r"\1approval_scope:\n\1  type: Full-document",
        content,
    )

    content = re.sub(
        r"(?m)^    canonical_scope_keywords:.*(?:\n      - .*)*",
        "    canonical_scope_keywords:\n      - primary-owner",
        content,
    )

    # Repair approval_scope accidentally concatenated onto the value line.
    section_start = content.index("approved_version:")
    value_line = re.search(
        r'(?m)^([ \t]*value:[ \t]*"[^"]*")([ \t]*approval_scope:)',
        content[section_start:],
    )
    if value_line:
        absolute_end = section_start + value_line.end(1)
        content = (
            content[:absolute_end]
            + "\n      "
            + content[section_start + value_line.start(2):].lstrip(" \t")
        )

    lines = content.splitlines()

    heading = "# Subsystem Responsibility Matrix"
    target_row = (
        "| Forgetting/retention governance | S | S | S | S | S | S | "
        "S | S | S | — | S | S | P | S |"
    )

    if heading not in lines or target_row not in lines:
        raise ValueError("Required heading or responsibility row not found")

    heading_index = lines.index(heading)
    row_index = lines.index(target_row)

    while row_index + 1 < 50:
        lines.insert(heading_index + 1, "")
        row_index += 1

    while row_index + 1 > 50:
        blank_index = next(
            (
                k
                for k in range(heading_index + 1, row_index)
                if lines[k] == ""
            ),
            None,
        )
        if blank_index is None:
            raise ValueError("No blank line available to move target row")
        del lines[blank_index]
        row_index -= 1

    content = "\n".join(lines) + "\n"

    approved_marker = "approved_version:"
    approval_marker = "      approval_scope:"

    section_start = content.index(approved_marker)
    section_end = content.index(approval_marker, section_start)
    section = content[section_start:section_end]

    if not section.endswith("\n"):
        section += "\n"

    digest = body_hash(content)

    section = re.sub(
        r'(?m)^([ \t]*value:[ \t]*)"[^"]*"[ \t]*$',
        lambda match: f'{match.group(1)}"{digest}"',
        section,
        count=1,
    )

    if not section.endswith("\n"):
        section += "\n"

    content = content[:section_start] + section + content[section_end:]

    TARGET.write_text(content, encoding="utf-8")

    final_lines = content.splitlines()
    actual_line = final_lines.index(target_row) + 1

    if actual_line != 50:
        raise AssertionError(f"Expected line 50, got {actual_line}")

    print(f"OK {actual_line}")


if __name__ == "__main__":
    main()
