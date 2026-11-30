#!/usr/bin/env python3
"""Migrate the frozen review-contract inventory into compliant manifest nodes.

This is a one-shot migration: it refuses once the frozen inventory is empty.
The checker remains authoritative; every transformed manifest is revalidated
with hygiene._review_violation_codes() before any files are written.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
WORK_ITEMS = ROOT / "14-ai-development" / "work-items"
BASELINE = ROOT / "scripts" / "ci" / "baselines" / "review-contract.txt"

SCRIPT_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = ROOT
BASELINE_PATH = BASELINE

sys.path.insert(0, str(SCRIPT_DIR))
import check_repository_hygiene as hygiene  # noqa: E402


REVIEW_HEADER = "review:"
REVIEW_BLOCK = (
    "review:\n"
    "  required: true\n"
    "  status: PENDING\n"
    "  implementation_identity: NOT_AVAILABLE\n"
    "  reviewer_identity: NOT_ASSIGNED\n"
    "  evidence_refs: []\n"
    "  blocker_reason: null\n"
    "  exception_ref: null\n"
    "  reviewed_base_sha: null\n"
    "  reviewed_head_sha: null\n"
)

BASELINE_HEADER_LINES = 6
REFUSAL_EXIT_CODE = 3


class MigrationRefused(Exception):
    """Raised when the migration cannot safely establish its frozen scope."""


MigrationRefusal = MigrationRefused


@dataclass(frozen=True)
class PreparedManifest:
    path: Path
    relative_path: str
    original: str
    migrated: str
    before: frozenset[str]
    after: frozenset[str]


def _scanner_text(text: str) -> str:
    """Ignore a leading UTF-8 BOM for scanner classification only."""
    return text[1:] if text.startswith("\ufeff") else text


def _finding_codes(text: str) -> frozenset[str]:
    return frozenset(hygiene._review_violation_codes(_scanner_text(text)))


def _review_line_indices(lines: list[str]) -> list[int]:
    """Return indices of lines that declare a review node."""
    return [
        index
        for index, line in enumerate(lines)
        if re.match(r"^review[ \t]*:", line)
    ]


def _review_block_bounds(lines: list[str]) -> tuple[int, int] | None:
    """Return the review block's half-open line range using checker boundaries."""
    review_lines = _review_line_indices(lines)

    if not review_lines:
        return None

    if len(review_lines) != 1:
        raise MigrationRefused(
            "multiple review declarations found; refusing ambiguous migration"
        )

    start = review_lines[0]

    # A non-mapping declaration such as "review: PENDING" or
    # "review:PENDING" is a single-line legacy scalar. Preserve that entire
    # line as a comment rather than treating it as an ambiguous block.
    if lines[start].rstrip("\r\n") != REVIEW_HEADER:
        return start, start + 1

    end = start + 1
    while end < len(lines):
        line = lines[end].rstrip("\r\n")
        if not line.strip() or line.lstrip().startswith("#"):
            end += 1
            continue
        if not line.startswith((" ", "\t")):
            break
        end += 1

    block = lines[start:end]
    if any("\t" in line for line in block):
        raise MigrationRefused(
            "tab found in review block; refusing ambiguous migration"
        )

    return start, end


def _comment_legacy_block(lines: Iterable[str]) -> list[str]:
    """Preserve every old review-block line as an indented YAML comment."""
    result = ["  # Legacy review-node content preserved verbatim:\n"]
    for line in lines:
        content = line.rstrip("\r\n")
        result.append(f"  # {content}\n")
    return result


def migrate_text(original: str) -> str:
    """Return a compliant migrated manifest, preserving compliant input exactly."""
    # Keep this public function idempotent independently of the CLI's _prepare
    # filtering. A compliant file, including one with a leading BOM, is a
    # byte-for-byte no-op.
    if not hygiene._review_violation_codes(original):
        return original
    if original.startswith("\ufeff") and not _finding_codes(original):
        return original

    lines = original.splitlines(keepends=True)
    bounds = _review_block_bounds(lines)

    if bounds is None:
        prefix = original
        if prefix and not prefix.endswith(("\n", "\r")):
            prefix += "\n"
        if prefix and not prefix.endswith("\n"):
            prefix += "\n"
        migrated = prefix + REVIEW_BLOCK
    else:
        start, end = bounds
        legacy_lines = lines[start:end]
        replacement = [REVIEW_BLOCK, *_comment_legacy_block(legacy_lines)]
        migrated = "".join(lines[:start] + replacement + lines[end:])

    # Modified manifests are normalized to LF and exactly one final newline.
    migrated = migrated.replace("\r\n", "\n").replace("\r", "\n")
    migrated = migrated.rstrip("\n") + "\n"

    remaining = _finding_codes(migrated)
    if remaining:
        raise MigrationRefused(
            "transformed manifest still has review-contract violations: "
            + ", ".join(sorted(remaining))
        )

    return migrated


def _relative_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise MigrationRefused(
            f"path is outside the repository: {path}"
        ) from exc


def _resolve_manifest_path(value: str) -> Path:
    candidate = Path(value.strip())
    if not candidate.is_absolute():
        candidate = ROOT / candidate

    candidate = candidate.resolve()
    _relative_path(candidate)

    if not candidate.is_file():
        raise MigrationRefused(f"manifest does not exist: {candidate}")

    return candidate


def _read_paths_file(paths_file: Path) -> list[Path]:
    if not paths_file.is_file():
        raise MigrationRefused(f"paths file does not exist: {paths_file}")

    paths: list[Path] = []
    seen: set[str] = set()

    for line_number, raw_line in enumerate(
        paths_file.read_text(encoding="utf-8-sig").splitlines(), start=1
    ):
        value = raw_line.strip()
        if not value or value.startswith("#"):
            continue

        path = _resolve_manifest_path(value)
        relative = _relative_path(path)
        if relative in seen:
            raise MigrationRefused(
                f"duplicate path in {paths_file}:{line_number}: {relative}"
            )
        seen.add(relative)
        paths.append(path)

    return sorted(paths, key=_relative_path)


def _all_work_item_manifests() -> list[Path]:
    if not WORK_ITEMS.is_dir():
        raise MigrationRefused(
            f"work-items directory does not exist: {WORK_ITEMS}"
        )

    return sorted(
        (
            path.resolve()
            for path in WORK_ITEMS.glob("*/manifest.yaml")
            if path.is_file()
        ),
        key=_relative_path,
    )


def _baseline_lines() -> list[str]:
    if not BASELINE.is_file():
        raise MigrationRefused(f"frozen baseline does not exist: {BASELINE}")

    raw = BASELINE.read_text(encoding="utf-8-sig")
    return raw.splitlines()


def _baseline_identities() -> set[str]:
    lines = _baseline_lines()
    if len(lines) < BASELINE_HEADER_LINES:
        raise MigrationRefused(
            "frozen baseline has fewer than six header lines"
        )

    identities = {
        line
        for line in lines[BASELINE_HEADER_LINES:]
        if line.strip() and not line.lstrip().startswith("#")
    }
    if not identities:
        raise MigrationRefused(
            "frozen baseline has no identities; refusing to infer migration "
            "coverage from an already-empty inventory"
        )
    return identities


def _identity_set(paths: Iterable[Path]) -> set[str]:
    identities: set[str] = set()
    for path in paths:
        relative = _relative_path(path)
        text = path.read_text(encoding="utf-8")
        for code in _finding_codes(text):
            identities.add(f"{relative}\t{code}")
    return identities


def _verify_frozen_identity_coverage(paths: Iterable[Path]) -> None:
    expected = _baseline_identities()
    actual = _identity_set(paths)

    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)

    if missing or unexpected:
        details: list[str] = []
        if missing:
            details.append(
                "baseline identities absent from selected manifests: "
                + "; ".join(missing[:10])
            )
        if unexpected:
            details.append(
                "selected manifest findings absent from baseline: "
                + "; ".join(unexpected[:10])
            )
        raise MigrationRefused(
            "frozen identity coverage mismatch: " + " | ".join(details)
        )


def _select_paths(args: argparse.Namespace) -> list[Path]:
    if args.paths_file:
        paths = _read_paths_file(args.paths_file)
    else:
        paths = _all_work_item_manifests()

    # --all-work-items means the affected set, not every manifest in the tree.
    if args.all_work_items:
        paths = [
            path
            for path in paths
            if _finding_codes(path.read_text(encoding="utf-8"))
        ]

    if not paths:
        raise MigrationRefused(
            "no affected manifests selected; refusing to infer migration "
            "coverage from an empty selection"
        )

    return paths


def _prepare(paths: Iterable[Path]) -> list[PreparedManifest]:
    prepared: list[PreparedManifest] = []

    for path in paths:
        original = path.read_text(encoding="utf-8")
        before = _finding_codes(original)

        # Already-compliant manifests are excluded from writes and newline
        # normalization, including compliant files without a final newline.
        if not before:
            continue

        migrated = migrate_text(original)
        after = _finding_codes(migrated)

        if after:
            raise MigrationRefused(
                f"{_relative_path(path)} retains violations after migration: "
                + ", ".join(sorted(after))
            )

        prepared.append(
            PreparedManifest(
                path=path,
                relative_path=_relative_path(path),
                original=original,
                migrated=migrated,
                before=before,
                after=after,
            )
        )

    return prepared


def _render_empty_baseline() -> bytes:
    raw_lines = BASELINE.read_bytes().splitlines(keepends=True)
    if len(raw_lines) < BASELINE_HEADER_LINES:
        raise MigrationRefused(
            "frozen baseline has fewer than six header lines"
        )

    header = raw_lines[:BASELINE_HEADER_LINES]
    normalized_header = [
        line.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        for line in header
    ]
    if normalized_header and not normalized_header[-1].endswith(b"\n"):
        normalized_header[-1] += b"\n"

    return b"".join(normalized_header)


def _print_plan(prepared: Iterable[PreparedManifest]) -> tuple[int, int]:
    repaired = 0
    remaining = 0

    for item in prepared:
        before_count = len(item.before)
        after_count = len(item.after)
        repaired += before_count - after_count
        remaining += after_count
        print(
            f"{item.relative_path}: "
            f"before={before_count} after={after_count}"
        )

    print(f"REPAIRED={repaired} REMAINING={remaining}")
    return repaired, remaining


def _apply(
    prepared: Iterable[PreparedManifest],
    baseline_bytes: bytes,
) -> None:
    prepared_items = list(prepared)

    # All transforms and postconditions are checked before the first write.
    for item in prepared_items:
        item.path.write_text(item.migrated, encoding="utf-8", newline="")

    BASELINE.write_bytes(baseline_bytes)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Migrate frozen review-contract findings in work-item manifests."
    )
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument(
        "--paths-file",
        type=Path,
        help="UTF-8 file containing one repository-relative manifest path per line",
    )
    selection.add_argument(
        "--all-work-items",
        action="store_true",
        help="select affected work-item manifests under 14-ai-development/work-items",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write the validated migration; without this flag, perform a dry run",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    try:
        paths = _select_paths(args)
        _verify_frozen_identity_coverage(paths)
        prepared = _prepare(paths)

        if not prepared:
            raise MigrationRefused(
                "selected manifests contain no findings; refusing to infer "
                "migration coverage from an empty inventory"
            )

        _verify_frozen_identity_coverage(item.path for item in prepared)

        baseline_bytes = _render_empty_baseline()
        _, remaining = _print_plan(prepared)

        if remaining != 0:
            raise MigrationRefused(
                f"post-migration inventory is not empty: {remaining} findings remain"
            )

        if args.apply:
            _apply(prepared, baseline_bytes)
            print("APPLY=COMPLETE")
        else:
            print("MODE=DRY_RUN")

        return 0

    except MigrationRefused as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return REFUSAL_EXIT_CODE
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
