#!/usr/bin/env python3
"""Generate and verify the derived supersession index.

This script does not establish document authority, validate semantic
supersession, or replace DM-13. Markdown frontmatter remains the sole
declaration source. The reverse relation is a read-only projection.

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
INDEX_VERSION = 1
MARKER = (
    "<!-- GENERATED FILE: DO NOT EDIT. "
    "Regenerate with: python scripts/supersession_index.py --write -->"
)
FIX_COMMAND = "python scripts/supersession_index.py --write"

REQUIRED_KEYS = {
    "marker",
    "index_version",
    "governed_documents",
    "declarations",
    "superseded_by",
    "supersedes",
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
    """Read the complete governed set and derive both index projections.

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

    supersedes: dict[str, list[str]] = {}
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

        if not targets:
            continue

        # Duplicate links do not create duplicate index entries.
        targets = sorted(set(targets))
        supersedes[rel] = targets

        for target in targets:
            reverse[target].add(rel)

    superseded_by = {
        target: sorted(successors)
        for target, successors in sorted(reverse.items())
    }

    supersedes = {
        successor: targets
        for successor, targets in sorted(supersedes.items())
    }

    return {
        "marker": MARKER,
        "index_version": INDEX_VERSION,
        "governed_documents": len(files),
        "declarations": len(supersedes),
        "superseded_by": superseded_by,
        "supersedes": supersedes,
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

    print(
        f"PASS: wrote {ARTIFACT_REL} "
        f"({expected['governed_documents']} governed documents, "
        f"{expected['declarations']} declarations)"
    )
    return 0


def artifact_link_set(mapping: dict) -> set[tuple[str, str]]:
    links: set[tuple[str, str]] = set()

    for source, targets in mapping.items():
        if not isinstance(source, str) or not isinstance(targets, list):
            continue
        for target in targets:
            if isinstance(target, str):
                links.add((source, target))

    return links


def compare_links(expected: dict, actual: dict) -> list[str]:
    """Report link-level drift rather than merely reporting byte drift."""
    messages: list[str] = []

    expected_forward = expected["supersedes"]
    actual_forward = actual.get("supersedes")

    expected_reverse = expected["superseded_by"]
    actual_reverse = actual.get("superseded_by")

    if not isinstance(actual_forward, dict):
        actual_forward = {}
    if not isinstance(actual_reverse, dict):
        actual_reverse = {}

    expected_links = artifact_link_set(expected_forward)
    actual_links = artifact_link_set(actual_forward)

    missing = expected_links - actual_links
    extra = actual_links - expected_links

    # A successor retaining its identity but changing its target is a
    # different failure from adding or deleting a declaration.
    expected_by_successor = {
        key: set(value) for key, value in expected_forward.items()
    }
    actual_by_successor = {
        key: set(value)
        for key, value in actual_forward.items()
        if isinstance(key, str)
        and isinstance(value, list)
        and all(isinstance(item, str) for item in value)
    }

    changed_successors = {
        successor
        for successor in expected_by_successor.keys()
        & actual_by_successor.keys()
        if expected_by_successor[successor]
        != actual_by_successor[successor]
    }

    for successor in sorted(changed_successors):
        messages.append(
            f"successor changed: {successor}; "
            f"expected targets={sorted(expected_by_successor[successor])}, "
            f"artifact targets={sorted(actual_by_successor[successor])}"
        )

    for successor, target in sorted(missing):
        if successor not in changed_successors:
            messages.append(
                f"missing in artifact: {successor} -> {target}"
            )

    for successor, target in sorted(extra):
        if successor not in changed_successors:
            messages.append(
                f"extra in artifact: {successor} -> {target}"
            )

    # The reverse projection is independently compared. This catches
    # hand-edited reverse links even if the forward projection is intact.
    if actual_reverse != expected_reverse:
        for target in sorted(
            set(expected_reverse) | set(actual_reverse)
        ):
            expected_successors = expected_reverse.get(target)
            actual_successors = actual_reverse.get(target)

            if expected_successors == actual_successors:
                continue

            if expected_successors is None:
                messages.append(
                    f"extra in artifact: superseded_by[{target}] "
                    f"= {actual_successors!r}"
                )
            elif actual_successors is None:
                messages.append(
                    f"missing in artifact: superseded_by[{target}] "
                    f"expected {expected_successors!r}"
                )
            else:
                messages.append(
                    f"successor changed: superseded_by[{target}]; "
                    f"expected={expected_successors!r}, "
                    f"artifact={actual_successors!r}"
                )

    return messages


def validate_artifact_paths(root: Path, artifact: dict) -> list[str]:
    """Check only that indexed paths still identify ordinary repo files.

    This is artifact/tree consistency, not a second implementation of
    DM-13. DM-13 owns target existence, self-reference and cycle policy.
    It runs earlier in the same document-management job.
    """
    messages: list[str] = []

    mappings = (
        ("supersedes", artifact.get("supersedes")),
        ("superseded_by", artifact.get("superseded_by")),
    )

    for relation, mapping in mappings:
        if not isinstance(mapping, dict):
            continue

        for source, targets in mapping.items():
            paths = [source]
            if isinstance(targets, list):
                paths.extend(targets)

            for rel in paths:
                if not isinstance(rel, str):
                    continue
                if not regular_repo_file(root, rel):
                    messages.append(
                        f"extra in artifact: {relation} references "
                        f"{rel}, which is not an ordinary repository file"
                    )

    return messages


def check_index(root: Path, expected: dict) -> int:
    path = artifact_path(root)

    if not path.exists():
        report_error(
            f"artifact absent: {ARTIFACT_REL}; regenerate with {FIX_COMMAND}"
        )
        return 1

    if path.is_symlink() or not path.is_file():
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

    missing_keys = sorted(REQUIRED_KEYS - set(actual))
    if missing_keys:
        report_error(
            f"{ARTIFACT_REL}: required keys missing: "
            f"{', '.join(missing_keys)}; repair with {FIX_COMMAND}"
        )
        return 1

    if actual.get("marker") != MARKER:
        report_error(
            f"{ARTIFACT_REL}: generated marker changed; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    if actual.get("index_version") != INDEX_VERSION:
        report_error(
            f"{ARTIFACT_REL}: unsupported index_version "
            f"{actual.get('index_version')!r}; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    for field in ("supersedes", "superseded_by"):
        if not isinstance(actual.get(field), dict):
            report_error(
                f"{ARTIFACT_REL}: {field} must be a JSON object; "
                f"repair with {FIX_COMMAND}"
            )
            return 1

    if (
        isinstance(actual.get("governed_documents"), bool)
        or not isinstance(actual.get("governed_documents"), int)
    ):
        report_error(
            f"{ARTIFACT_REL}: governed_documents must be an integer; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    if (
        isinstance(actual.get("declarations"), bool)
        or not isinstance(actual.get("declarations"), int)
    ):
        report_error(
            f"{ARTIFACT_REL}: declarations must be an integer; "
            f"repair with {FIX_COMMAND}"
        )
        return 1

    problems = compare_links(expected, actual)
    problems.extend(validate_artifact_paths(root, actual))

    if actual["governed_documents"] != expected["governed_documents"]:
        problems.append(
            "governed_documents changed: "
            f"expected {expected['governed_documents']}, "
            f"artifact {actual['governed_documents']}"
        )

    if actual["declarations"] != expected["declarations"]:
        problems.append(
            "declarations changed: "
            f"expected {expected['declarations']}, "
            f"artifact {actual['declarations']}"
        )

    # Canonical rendering also catches key-order, whitespace, line-ending,
    # duplicate-key and other noncanonical byte-level edits.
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

    print(
        f"PASS: {ARTIFACT_REL} matches the complete current governed tree "
        f"({expected['governed_documents']} documents, "
        f"{expected['declarations']} declarations)"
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
