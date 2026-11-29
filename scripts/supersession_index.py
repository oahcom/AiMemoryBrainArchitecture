#!/usr/bin/env python3
"""Generate and verify the derived supersession relationship index.

This script does not establish document authority, validate semantic
supersession, or replace DM-13. Markdown frontmatter remains the sole
declaration source. The generated reverse relation is a read-only projection.

The artifact contains relationships only. Its check compares the set of
supersession links declared by the complete governed tree with the set of
links represented by the artifact. Unrelated document additions or removals
do not change the verdict.

The artifact lives at .governance/supersession-index.json because the
scope registry already excludes .governance as not-documentation:
it is machine-readable derived evidence, not an architectural document.
Putting it under a governed Markdown root would create metadata and
bilingual obligations for a file that CI must rewrite. A new top-level
directory would require a separate DM-14 governance decision.

The HTML marker is stored as a JSON string field because JSON has no
Markdown body in which to place a comment while retaining valid JSON.
DM-09 scans governed Markdown; this artifact is outside that scan.
The marker does not exempt any Markdown document from DM-09.

Version 2 intentionally removes the old governed_documents, declarations,
and supersedes fields. A version 1 artifact is rejected by --check and must
be regenerated with --write; legacy statistics are not accepted or ignored.

No third-party dependencies. The repository's YAML subset parser is
reused through check_document_management.read_metadata().
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_document_management as dm  # noqa: E402


ARTIFACT_REL = ".governance/supersession-index.json"
INDEX_VERSION = 2
MARKER = (
    "<!-- GENERATED FILE: DO NOT EDIT. "
    "Regenerate with: python scripts/supersession_index.py --write -->"
)
FIX_COMMAND = "python scripts/supersession_index.py --write"

REQUIRED_KEYS = {
    "marker",
    "index_version",
    "superseded_by",
}


class IncompleteError(Exception):
    """The current tree cannot support a complete verdict."""


def report_error(message: str) -> None:
    print(f"::error::{message}", file=sys.stderr)


def regular_repo_file(root: Path, rel: str) -> bool:
    """Prove that rel names an ordinary file physically inside root.

    Checking only Path.is_file() would follow a symlink. A generated index
    must not silently turn a link into evidence about an external file.
    """
    path = root / rel
    if path.is_symlink():
        return False
    try:
        resolved_root = root.resolve(strict=True)
        resolved = path.resolve(strict=True)
    except (OSError, RuntimeError):
        return False

    return (
        resolved_root in resolved.parents
        and resolved.is_file()
        and not path.is_symlink()
    )


def load_tree(root: Path) -> dict:
    """Read the complete governed set and derive its reverse relation.

    collect_governed() is essential here: governed_files() deliberately
    discards traversal problems and is diagnostic-only. Using it to make
    a verdict could turn an unreadable subtree into a false PASS.
    """
    files, problems = dm.collect_governed(root)
    if problems:
        raise IncompleteError(
            "collect_governed() reported an incomplete scan:\n  "
            + "\n  ".join(problems)
        )

    reverse: dict[str, set[str]] = defaultdict(set)

    for path in files:
        rel = path.relative_to(root).as_posix()

        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise IncompleteError(
                f"cannot read governed document {rel}: {exc}"
            ) from exc

        try:
            metadata = dm.read_metadata(source)
        except (dm.ParseError, ValueError, TypeError) as exc:
            raise IncompleteError(
                f"cannot parse governed document {rel}: {exc}"
            ) from exc

        if metadata is None:
            continue

        declaration = dm.dig(
            metadata, "lifecycle", "supersession", "supersedes"
        )

        # Existing metadata commonly represents an undeclared optional
        # sequence as null. It is equivalent to no declaration.
        if declaration is None:
            continue

        if not isinstance(declaration, list):
            raise IncompleteError(
                f"{rel}: lifecycle.supersession.supersedes "
                "must be a sequence of strings"
            )

        targets: list[str] = []

        for index, target in enumerate(declaration):
            if not isinstance(target, str):
                raise IncompleteError(
                    f"{rel}: supersedes[{index}] must be a string, "
                    f"got {type(target).__name__}"
                )

            path_errors: list[str] = []
            normalized = dm.rel_path(
                target,
                f"{rel}: lifecycle.supersession.supersedes[{index}]",
                path_errors,
            )

            if normalized is None:
                raise IncompleteError(
                    "cannot normalize supersession declaration:\n  "
                    + "\n  ".join(path_errors)
                )

            targets.append(normalized)

        # Duplicate declarations do not create duplicate relationship links.
        for target in set(targets):
            reverse[target].add(rel)

    superseded_by = {
        target: sorted(successors)
        for target, successors in sorted(reverse.items())
    }

    return {
        "marker": MARKER,
        "index_version": INDEX_VERSION,
        "superseded_by": superseded_by,
    }


def render(index: dict) -> bytes:
    """Render the one canonical byte representation."""
    content = json.dumps(
        index,
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
    )
    return (content + "\n").encode("utf-8")


def artifact_path(root: Path) -> Path:
    return root / ARTIFACT_REL


def write_index(root: Path, expected: dict) -> int:
    path = artifact_path(root)

    try:
        if path.is_symlink():
            report_error(
                f"{ARTIFACT_REL}: refusing to overwrite a symbolic link"
            )
            return 2

        if not path.parent.is_dir():
            report_error(
                f"{ARTIFACT_REL}: artifact directory does not exist"
            )
            return 2

        path.write_bytes(render(expected))
    except OSError as exc:
        report_error(f"{ARTIFACT_REL}: cannot write generated artifact: {exc}")
        return 2

    link_count = sum(
        len(successors)
        for successors in expected["superseded_by"].values()
    )
    print(
        f"PASS: wrote {ARTIFACT_REL} "
        f"({link_count} supersession links, "
        f"{len(expected['superseded_by'])} superseded documents)"
    )
    return 0


def artifact_link_set(mapping: dict) -> set[tuple[str, str]]:
    """Convert target -> successors into (successor, target) link pairs."""
    links: set[tuple[str, str]] = set()

    for target, successors in mapping.items():
        if not isinstance(target, str) or not isinstance(successors, list):
            continue

        for successor in successors:
            if isinstance(successor, str):
                links.add((successor, target))

    return links


def compare_links(expected: dict, actual: dict) -> list[str]:
    """Require exact set equality between declared and indexed relationships.

    Each pair is represented as (successor, superseded target), so diagnostics
    identify the declaration in the same direction as frontmatter:
    "<successor> supersedes <target>".
    """
    expected_links = artifact_link_set(expected["superseded_by"])
    actual_links = artifact_link_set(actual["superseded_by"])

    messages: list[str] = []

    for successor, target in sorted(expected_links - actual_links):
        messages.append(
            f"missing in artifact: {successor} supersedes {target}"
        )

    for successor, target in sorted(actual_links - expected_links):
        messages.append(
            f"extra in artifact: {successor} supersedes {target}"
        )

    return messages


def validate_artifact_paths(root: Path, artifact: dict) -> list[str]:
    """Check that indexed paths still identify ordinary repository files.

    This is artifact/tree consistency, not a second implementation of
    DM-13. DM-13 owns target existence, self-reference and cycle policy.
    """
    messages: list[str] = []
    mapping = artifact.get("superseded_by")

    if not isinstance(mapping, dict):
        return messages

    for target, successors in mapping.items():
        paths = [target]
        if isinstance(successors, list):
            paths.extend(successors)

        for rel in paths:
            if not isinstance(rel, str):
                continue

            if not regular_repo_file(root, rel):
                messages.append(
                    "extra in artifact: superseded_by references "
                    f"{rel}, which is not an ordinary repository file"
                )

    return messages


def check_index(root: Path, expected: dict) -> int:
    path = artifact_path(root)

    if path.is_symlink():
        report_error(
            f"{ARTIFACT_REL}: artifact is not an ordinary file; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    if not path.exists():
        report_error(
            f"artifact absent: {ARTIFACT_REL}; regenerate with {FIX_COMMAND}"
        )
        return 1

    if not path.is_file():
        report_error(
            f"{ARTIFACT_REL}: artifact is not an ordinary file; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    try:
        raw = path.read_bytes()
    except OSError as exc:
        report_error(
            f"{ARTIFACT_REL}: cannot read artifact: {exc}; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    try:
        actual = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        report_error(
            f"{ARTIFACT_REL}: invalid JSON ({exc}); "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    if not isinstance(actual, dict):
        report_error(
            f"{ARTIFACT_REL}: JSON root must be an object; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    if actual.get("index_version") != INDEX_VERSION:
        report_error(
            f"{ARTIFACT_REL}: unsupported index_version "
            f"{actual.get('index_version')!r}; expected {INDEX_VERSION}; "
            f"regenerate with {FIX_COMMAND}"
        )
        return 1

    actual_keys = set(actual)
    missing_keys = sorted(REQUIRED_KEYS - actual_keys)
    extra_keys = sorted(actual_keys - REQUIRED_KEYS)

    if missing_keys or extra_keys:
        details: list[str] = []
        if missing_keys:
            details.append(f"required keys missing: {', '.join(missing_keys)}")
        if extra_keys:
            details.append(f"unexpected keys: {', '.join(extra_keys)}")

        report_error(
            f"{ARTIFACT_REL}: {'; '.join(details)}; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    if actual.get("marker") != MARKER:
        report_error(
            f"{ARTIFACT_REL}: generated marker changed; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    mapping = actual.get("superseded_by")
    if not isinstance(mapping, dict):
        report_error(
            f"{ARTIFACT_REL}: superseded_by must be a JSON object; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    for target, successors in mapping.items():
        if not isinstance(target, str):
            report_error(
                f"{ARTIFACT_REL}: superseded_by keys must be strings; "
                f"repair with {FIX_COMMAND}"
            )
            return 1

        if not isinstance(successors, list) or any(
            not isinstance(successor, str)
            for successor in successors
        ):
            report_error(
                f"{ARTIFACT_REL}: superseded_by[{target!r}] "
                "must be an array of strings; "
                f"repair with {FIX_COMMAND}"
            )
            return 1

    problems = compare_links(expected, actual)
    problems.extend(validate_artifact_paths(root, actual))

    # Canonical rendering catches noncanonical ordering, whitespace,
    # duplicate relationship entries, line endings and other byte edits.
    # It does not include unrelated tree statistics: only the relation map,
    # marker and version participate in the expected artifact.
    if raw != render(expected) and not problems:
        problems.append(
            "artifact bytes differ from the canonical generated rendering"
        )

    if problems:
        for problem in sorted(set(problems)):
            report_error(
                f"{ARTIFACT_REL}: {problem}; regenerate with {FIX_COMMAND}"
            )
        return 1

    link_count = len(artifact_link_set(expected["superseded_by"]))
    print(
        f"PASS: {ARTIFACT_REL} matches the complete current governed "
        f"supersession relationship set ({link_count} links)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate or verify the derived supersession index"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--write",
        action="store_true",
        help="write the canonical generated index",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="verify the index against the complete current tree (default)",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()

    try:
        expected = load_tree(root)
    except IncompleteError as exc:
        report_error(f"INCOMPLETE: {exc}")
        return 2

    if args.write:
        return write_index(root, expected)

    return check_index(root, expected)


if __name__ == "__main__":
    sys.exit(main())
