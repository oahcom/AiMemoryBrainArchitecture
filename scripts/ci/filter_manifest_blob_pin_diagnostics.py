#!/usr/bin/env python3
"""Select manifest blob-pin diagnostics without hiding checker failures.

The checker has two valid failure classes (exit 1):
blob-pin diagnostics (including reference-policy diagnostics) and
unresolved-ledger diagnostics. Each ratchet consumes only its own class.

Exit 2, unexpected output, or an unclassified exit-1 result is
INCOMPLETE and must not be interpreted as a clean failure set.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys


SUMMARY_RE = re.compile(
    r"^main=[0-9a-fA-F]{40,64}\s+"
    r"manifests=\d+\s+pins=\d+\s+ok=\d+\s+"
    r"mismatch=\d+\s+path_missing=\d+\s+"
    r"incomplete=\d+\s+unbound=\d+"
    r"(?:\s+excluded=\d+\s+invalid=\d+\s+pins_checked=\d+)?$"
)

LEDGER_SUMMARY_RE = re.compile(r"^ledger_records=\d+$")
SIXCLASS_SUMMARY_RE = re.compile(r"^sixclass:\s+candidate_instances=\d+")
CONSERVATION_SUMMARY_RE = re.compile(
    r"^conservation_classifications=\d+=\d+\+\d+\+\d+\+\d+\+\d+\+\d+$"
)
OCCURRENCE_SUMMARY_RE = re.compile(
    r"^conservation_occurrences="
    r"(?:NOT_APPLICABLE_PHASE_ONE|"
    r"candidate_instances=(?P<candidate_instances>\d+)\s+"
    r"discovered_occurrences=(?P<discovered_occurrences>\d+)\s+"
    r"classified_occurrences=(?P<classified_occurrences>\d+)\s+"
    r"mapping_hex_instances=(?P<mapping_hex_instances>\d+)\s+"
    r"list_scalar_hex_instances=(?P<list_scalar_hex_instances>\d+)\s+"
    r"sentinel_instances=(?P<sentinel_instances>\d+)\s+"
    r"(?:sentinel_suppressed_instances=(?P<sentinel_suppressed_instances>\d+)\s+)?"
    r"malformed_registration_instances=(?P<malformed_registration_instances>\d+)\s+"
    r"shape_classified="
    r"verified=(?P<verified>\d+)\+"
    r"mismatch=(?P<mismatch>\d+)\+"
    r"path_missing=(?P<path_missing>\d+)\+"
    r"unresolved=(?P<unresolved>\d+)\+"
    r"non_blob=(?P<non_blob>\d+)\+"
    r"unclassified=(?P<unclassified>\d+)"
    r"(?:\s+unaccounted_occurrences=(?P<unaccounted_occurrences>\d+)"
    r"\s+shape_conservation_holds=(?P<shape_conservation_holds>True|False))?"
    r")$"
)

# These are the blob field-family labels emitted by the checker in the
# PATH_MISSING <kind> path=<not-declared> diagnostic form.
BLOB_MISSING_KINDS = frozenset(
    {
        "blob_sha",
        "blob_sha256",
        "blob_bytes",
        "bytes",
        "prompt_snapshot",
    }
)
INTEGRITY_SUMMARY_RE = re.compile(
    r"^integrity:\s+silent=\d+\s+unclassified=\d+\s+"
    r"duplicate_classifications=\d+\s+duplicate_occurrence_ids=\d+$"
)
LEDGER_VIOLATIONS_SUMMARY_RE = re.compile(r"^ledger_violations=\d+$")

# Reference-policy diagnostics emitted by check_manifest_blob_pins.py.
# These diagnostics belong to the blob scope.
POLICY_PREFIXES = (
    "HISTORICAL_REFERENCE_NOT_FOUND ",
    "CURRENT_REFERENCE_MISMATCH ",
    "REFERENCE_MODE_MISSING_OR_INVALID ",
)


def is_summary(line: str) -> bool:
    value = line.strip()
    return bool(
        SUMMARY_RE.fullmatch(value)
        or LEDGER_SUMMARY_RE.fullmatch(value)
        or SIXCLASS_SUMMARY_RE.fullmatch(value)
        or CONSERVATION_SUMMARY_RE.fullmatch(value)
        or OCCURRENCE_SUMMARY_RE.fullmatch(value)
        or INTEGRITY_SUMMARY_RE.fullmatch(value)
        or LEDGER_VIOLATIONS_SUMMARY_RE.fullmatch(value)
    ) or value.startswith(
        (
            "sixclass: ",
            "conservation_classifications=",
            "conservation_occurrences=",
            "integrity: ",
            "ledger_violations=",
            "ledger_records=",
        )
    )


def classify(line: str) -> str | None:
    """Return 'blob', 'unresolved', 'other', or None."""
    value = line.strip()

    if value.startswith("MISMATCH "):
        return "blob"

    if value.startswith("UNBOUND_BLOB_SHA256 "):
        return "blob"

    if value.startswith("PATH_MISSING "):
        fields = value.split()

        # Blob-field diagnostics use:
        # PATH_MISSING <field-kind> path=<not-declared> ...
        # Prompt-snapshot diagnostics use:
        # PATH_MISSING prompt_snapshot path=<path> field=<field>
        if len(fields) >= 2 and fields[1] in BLOB_MISSING_KINDS:
            return "blob"

        if len(fields) >= 2 and fields[1].startswith("path="):
            return "other"

        if "manifest=" in value and "classification=PATH_MISSING" in value:
            return "blob"

        return None

    if value.startswith("INCOMPLETE UNRESOLVED("):
        return "unresolved"

    # #1350: bare INCOMPLETE means the check did not complete; fail closed.
    if value.startswith("INCOMPLETE "):
        return None

    if value.startswith("VIOLATION ledger"):
        return None

    if value.startswith(POLICY_PREFIXES):
        return "blob"

    if value.startswith("NON_BLOB "):
        return "other"

    if value.startswith(
        (
            "sixclass: ",
            "conservation_classifications=",
            "conservation_occurrences=",
            "integrity: ",
            "ledger_violations=",
            "ledger_records=",
        )
    ):
        return "other"

    if is_summary(value):
        return "other"

    if not value:
        return "other"

    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        choices=("blob", "unresolved"),
        required=True,
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="checker command, following --",
    )
    args = parser.parse_args(argv)

    command = args.command
    if command and command[0] == "--":
        command = command[1:]

    if not command:
        print(
            "INCOMPLETE: missing checker command",
            file=sys.stderr,
        )
        return 2

    try:
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        print(
            f"INCOMPLETE: cannot execute manifest blob-pin checker: {exc}",
            file=sys.stderr,
        )
        return 2

    # Keep the checker output's individual diagnostic lines. The checker
    # currently emits its findings on stdout; stderr is also inspected so
    # a future diagnostic stream change cannot silently drop failures.
    output_lines = (
        proc.stdout.splitlines()
        + proc.stderr.splitlines()
    )

    selected: list[str] = []
    recognized_diagnostic = False
    unknown: list[str] = []

    for line in output_lines:
        kind = classify(line)

        if kind is None:
            unknown.append(line)
            continue

        if kind == "other":
            continue

        recognized_diagnostic = True
        if kind == args.scope:
            selected.append(line)

    if unknown:
        for line in unknown:
            print(line, file=sys.stderr)
        print(
            "INCOMPLETE: checker emitted unclassified output",
            file=sys.stderr,
        )
        return 2

    for line in selected:
        print(line)

    if proc.returncode not in (0, 1):
        print(
            f"INCOMPLETE: checker exited {proc.returncode}",
            file=sys.stderr,
        )
        return 2

    if proc.returncode == 1 and not recognized_diagnostic:
        print(
            "INCOMPLETE: checker exited 1 without a recognized diagnostic",
            file=sys.stderr,
        )
        return 2

    # Exit 1 is a valid completed scan. Diagnostics belonging to the
    # other ratchet scope are intentionally excluded from this scope.
    return 1 if selected else 0


if __name__ == "__main__":
    raise SystemExit(main())
