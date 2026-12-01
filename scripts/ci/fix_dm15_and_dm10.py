#!/usr/bin/env python3
"""Fix DM-15 steward metadata, DM-10 content hashes, and canonical-status tests."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.check_document_management import body_hash


RESPONSIBILITY_MATRIX = Path(
    "01-system-architecture/responsibility-matrix.md"
)
REQUIRED_MATRIX_ROW = (
    "| Forgetting/retention governance | S | S | S | S | S | S | S | "
    "S | S | — | S | S | P | S |"
)
TEST_FILE = Path("scripts/test_check_document_management.py")


def git_changed_markdown_paths() -> list[Path]:
    result = subprocess.run(
        ["git", "diff", "--name-only", "origin/main...HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [
        Path(line)
        for line in result.stdout.splitlines()
        if line.endswith(".md") and (ROOT / line).is_file()
    ]


def update_frontmatter(path: Path) -> tuple[bool, bool]:
    text = path.read_text(encoding="utf-8")
    match = re.match(
        r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)",
        text,
        flags=re.DOTALL,
    )
    if not match or not re.search(
        r"^[ \t]*document_metadata[ \t]*:",
        match.group(1),
        flags=re.MULTILINE,
    ):
        return False, False

    relative_path = path.relative_to(ROOT)
    is_responsibility_matrix = relative_path == RESPONSIBILITY_MATRIX
    frontmatter = match.group(1)
    steward_added = False

    if not re.search(
        r"^[ \t]*steward:[ \t]*",
        frontmatter,
        flags=re.MULTILINE,
    ):
        metadata_match = re.search(
            r"^[ \t]*document_metadata[ \t]*:.*$",
            frontmatter,
            flags=re.MULTILINE,
        )
        if metadata_match is None:
            return False, False

        insertion = metadata_match.end()
        frontmatter = (
            frontmatter[:insertion]
            + '\n  steward: "Architecture Governance"'
            + frontmatter[insertion:]
        )
        steward_added = True

    if is_responsibility_matrix:
        frontmatter = re.sub(
            r"^[ \t]*evidence_reference:[ \t]*\[\][ \t]*\n?",
            "",
            frontmatter,
            count=1,
            flags=re.MULTILINE,
        )

    scheme_fixed = False
    if (
        re.search(
            r"^[ \t]*decision_status:[ \t]*Approved[ \t]*$",
            frontmatter,
            flags=re.MULTILINE,
        )
        and re.search(
            r"^[ \t]*scheme:[ \t]*git[ \t]*$",
            frontmatter,
            flags=re.MULTILINE,
        )
        and re.search(
            r'^[ \t]*value:[ \t]*["\']?[0-9a-fA-F]{64}["\']?[ \t]*$',
            frontmatter,
            flags=re.MULTILINE,
        )
    ):
        digest = body_hash(text)
        frontmatter = re.sub(
            r"(^[ \t]*scheme:[ \t]*)git([ \t]*$)",
            r"\g<1>content-hash\g<2>",
            frontmatter,
            count=1,
            flags=re.MULTILINE,
        )
        frontmatter, count = re.subn(
            r'(^[ \t]*value:[ \t]*)(["\']?)([0-9a-fA-F]{64})(["\']?)([ \t]*$)',
            rf'\g<1>"{digest}"\g<5>',
            frontmatter,
            count=1,
            flags=re.MULTILINE,
        )
        if count != 1:
            raise RuntimeError(
                f"Could not update approved_version value: {relative_path}"
            )
        scheme_fixed = True

    if steward_added or scheme_fixed or is_responsibility_matrix:
        text = (
            text[:match.start(1)]
            + frontmatter
            + text[match.end(1):]
        )
        path.write_text(text, encoding="utf-8", newline="")

    if is_responsibility_matrix:
        lines = text.splitlines()
        if len(lines) < 50 or lines[49] != REQUIRED_MATRIX_ROW:
            raise RuntimeError(
                f"{relative_path}: required responsibility row is not at line 50"
            )

    return steward_added, scheme_fixed


def update_test_assertions() -> bool:
    path = ROOT / TEST_FILE
    text = path.read_text(encoding="utf-8")
    updated = text

    replacements = (
        (
            'authority.get("normative_status") != "Informative"',
            'authority.get("normative_status") != "Normative"',
        ),
        (
            'approval.get("decision_status") != "Draft"',
            'approval.get("decision_status") != "Approved"',
        ),
        (
            'approval.get("approved_version") is not None',
            'approval.get("approved_version") is None',
        ),
    )

    for old, new in replacements:
        count = updated.count(old)
        if count != 1:
            raise RuntimeError(
                f"{TEST_FILE}: expected exactly one occurrence of {old!r}; "
                f"found {count}"
            )
        updated = updated.replace(old, new, 1)

    if updated != text:
        path.write_text(updated, encoding="utf-8", newline="")
        return True
    return False


def main() -> int:
    steward_added: list[str] = []
    scheme_fixed: list[str] = []

    for relative_path in git_changed_markdown_paths():
        added, fixed = update_frontmatter(ROOT / relative_path)
        if added:
            steward_added.append(relative_path.as_posix())
        if fixed:
            scheme_fixed.append(relative_path.as_posix())

    test_updated = update_test_assertions()

    print("Files updated:")
    print(f"  steward_added ({len(steward_added)}):")
    for path in steward_added:
        print(f"    {path}")
    print(f"  scheme_fixed ({len(scheme_fixed)}):")
    for path in scheme_fixed:
        print(f"    {path}")
    print(
        f"  test_updated: "
        f"{TEST_FILE.as_posix() if test_updated else 'no'}"
    )

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
