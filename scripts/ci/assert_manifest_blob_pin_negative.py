#!/usr/bin/env python3
"""Assert that the immutable manifest blob-pin negative sample is rejected."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


EXPECTED_COMMIT = "9a2063ae1fa5d905b3817cd4eddba065a06daa73"
EXPECTED_SUMMARY = (
    "manifests=108 candidate_instances=168 verified=82 mismatch=86 "
    "path_missing=0 unresolved=0 non_blob=0 unclassified=0"
)
EXPECTED_CLASSIFICATION_CONSERVATION = (
    "conservation_classifications=168=82+86+0+0+0+0"
)
EXPECTED_OCCURRENCE_CONSERVATION = (
    "conservation_occurrences=NOT_APPLICABLE_PHASE_ONE"
)
EXPECTED_MISMATCHES = 86


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit", default=EXPECTED_COMMIT)
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)

    if args.commit != EXPECTED_COMMIT:
        print(
            "INCOMPLETE: negative assertion is restricted to its immutable fixture",
            file=sys.stderr,
        )
        return 2

    root = Path(args.root).resolve()
    checker = root / "scripts" / "ci" / "check_manifest_blob_pins.py"

    if not checker.is_file():
        print(f"INCOMPLETE: checker not found: {checker}", file=sys.stderr)
        return 2

    try:
        result = subprocess.run(
            [
                sys.executable,
                str(checker),
                "--commit",
                EXPECTED_COMMIT,
            ],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        print(f"INCOMPLETE: checker could not execute: {exc}", file=sys.stderr)
        return 2

    if result.stdout:
        print(
            result.stdout,
            end="" if result.stdout.endswith("\n") else "\n",
        )
    if result.stderr:
        print(
            result.stderr,
            file=sys.stderr,
            end="" if result.stderr.endswith("\n") else "\n",
        )

    if result.returncode == 2:
        print(
            "INCOMPLETE: negative-sample checker returned exit 2",
            file=sys.stderr,
        )
        return 2

    lines = result.stdout.splitlines()
    summaries = [line for line in lines if line.startswith("manifests=")]
    mismatches = [
        line for line in lines
        if line.startswith("MISMATCH ")
        and "classification=MISMATCH" in line
    ]
    path_missing = [
        line for line in lines
        if line.startswith("PATH_MISSING ")
        or "classification=PATH_MISSING" in line
    ]
    unresolved = [
        line for line in lines
        if line.startswith("UNRESOLVED ")
        or "classification=UNRESOLVED" in line
    ]
    unclassified = [
        line for line in lines
        if line.startswith("UNCLASSIFIED ")
        or "classification=UNCLASSIFIED" in line
    ]

    evidence_matches = (
        summaries == [EXPECTED_SUMMARY]
        and len(mismatches) == EXPECTED_MISMATCHES
        and len(path_missing) == 0
        and len(unresolved) == 0
        and len(unclassified) == 0
        and EXPECTED_CLASSIFICATION_CONSERVATION in lines
        and EXPECTED_OCCURRENCE_CONSERVATION in lines
        and "silent=0 duplicate_classifications=0 duplicate_occurrence_ids=0"
        in lines
    )

    if result.returncode != 1:
        print(
            "VIOLATION: negative sample was not rejected; "
            f"checker exit={result.returncode}, expected=1",
            file=sys.stderr,
        )
        return 1

    if not evidence_matches:
        print(
            "VIOLATION: negative sample rejection did not produce the "
            "expected immutable phase-one evidence",
            file=sys.stderr,
        )
        return 1

    print(
        "NEGATIVE_ASSERTION_PASS: immutable sample rejected; "
        "manifests=108 candidate_instances=168 verified=82 mismatch=86 "
        "path_missing=0 unresolved=0 non_blob=0 unclassified=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
