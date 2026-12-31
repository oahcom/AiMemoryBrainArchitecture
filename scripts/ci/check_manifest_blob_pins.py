#!/usr/bin/env python3
"""Verify manifest blob pins against committed Git objects and their append-only ledger.

Exit status:
  0 PASS
  1 VIOLATION (a pin mismatch, a declared path is missing, an unbound
    blob_sha256 declaration, or an unledgered pin transition)
  2 INCOMPLETE (required Git data, commit history, or ledger evidence is unavailable)
"""
from __future__ import annotations
# Wave 2 Batch 1 supersedes reconciliation: #4139, #4147, #4150, #4153

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from failure_set_diff import (  # noqa: E402
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)
from manifest_blob_pin_declarations import (  # noqa: E402
    load_manifest_pins,
    pin_map_for_manifest,
    pin_map_for_manifest_bytes,
    read_all_pins,
    verify_blob_sha256_declarations,
    verify_unpinned_prompt_snapshot_paths,
)
from manifest_blob_pin_extract import (  # noqa: E402
    absent_declaration,
    as_mapping,
    bind_blob_sha256_path,
    discover_manifests,
    extract_manifest_pins,
    is_absent_prompt_snapshot_sentinel,
    nonempty,
    pointer_token,
    validate_current_prompt_pair,
    walk_declarations,
)
from manifest_blob_pin_findings import (  # noqa: E402
    Finding as ClassifiedFinding,
    Integrity,
    Tally,
    check_occurrence_identity,
)
from manifest_blob_pin_ledger import (  # noqa: E402
    parse_ledger,
    pin_value_at,
    read_baseline_commit,
    verify_ledger,
    verify_reference_modes,
    verify_unledgered_history,
)
from manifest_blob_pin_types import (  # noqa: E402
    ABSENT_DECLARATION_SENTINELS,
    BASELINE_COMMIT_RE,
    BASELINE_PATH,
    BLOB_SHA256_KEY,
    HEX40,
    HEX64,
    HISTORICAL_PROMPT_ALGORITHMS,
    LEDGER_HEADER,
    LEDGER_HEADER_V2,
    LEDGER_PATH,
    LEDGER_SEPARATOR,
    MANIFEST_ROOT,
    Finding,
    Git,
    Incomplete,
    LedgerRecord,
    Pin,
    PinCollection,
    PolicyFinding,
    Violation,
    _YAML_LOADER,
    _load_yaml,
    add_finding,
    git_blob_sha,
)
from manifest_blob_pin_verify import verify  # noqa: E402
from manifest_blob_pins_batch import (  # noqa: E402
    fetch_manifest_blobs_for_revisions,
    iter_changed_manifest_pin_maps,
    parse_manifest_bytes_to_pin_map,
)

def scan_failure_set(
    root: Path,
    commit: str,
    allow_legacy_prompt_pairs: bool = False,
    *,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
) -> list[Failure]:
    """Measure one commit and return structured, stable-key findings.

    An incomplete measurement never becomes a clean failure set. The
    relaxations are explicit and are only ever used for a historical base
    scan; the candidate side keeps the strict defaults.
    """
    findings: list[Finding] = []
    status = verify(
        root,
        commit,
        verbose=False,
        allow_missing_ledger=allow_missing_ledger,
        allow_missing_reference_mode=allow_missing_reference_mode,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
        findings=findings,
    )
    if status == 2:
        raise Incomplete(f"cannot completely measure manifest pins at {commit}")
    return [finding.as_failure() for finding in findings]


def diff_failure_sets(root: Path, base_ref: str, candidate_ref: str) -> int:
    try:
        git = Git(root)
        base = git.resolve_commit(base_ref, "diff base commit")
        candidate = git.resolve_commit(candidate_ref, "candidate commit")

        # A historical base is advisory: it may predate the ledger, explicit
        # reference modes, and the current prompt-pair rule. These are the
        # same relaxations the workflow applies to its own base measurement.
        try:
            base_failures = scan_failure_set(
                root,
                base,
                allow_legacy_prompt_pairs=True,
                allow_missing_ledger=True,
                allow_missing_reference_mode=True,
            )
        except Incomplete as exc:
            # A partial base set is unsafe: dropping an existing base
            # violation would let the candidate inherit it silently. Use an
            # empty set instead, which can only over-report, never hide.
            print(
                "WARNING: base manifest blob-pin measurement is incomplete; "
                f"using an empty base failure set (commit={base}): {exc}",
                file=sys.stderr,
            )
            base_failures = []

        # Candidate verification deliberately keeps the strict defaults:
        # status 2 must still become exit 2.
        candidate_failures = scan_failure_set(root, candidate)

        new_failures = compare_failure_sets(base_failures, candidate_failures)
        for failure in new_failures:
            print(
                "NEW: "
                + json.dumps(
                    failure.to_dict(),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        return 1 if new_failures else 0
    except (FailureSetError, Incomplete) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument(
        "--commit",
        required=True,
        help="Commit to measure; when --diff-base is set, this is the candidate.",
    )
    parser.add_argument(
        "--diff-base",
        help="Compare structured findings at this base commit against --commit.",
    )
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification. This option is forbidden "
             "with --diff-base because differential scans apply base-side "
             "relaxations internally while keeping the candidate strict.",
    )
    parser.add_argument(
        "--allow-missing-reference-mode",
        action="store_true",
        help="Treat an absent related_evidence.reference_mode as legacy "
             "current mode for base measurement only; invalid values still fail.",
    )
    parser.add_argument(
        "--allow-legacy-prompt-pairs",
        action="store_true",
        help="Allow historical prompt-pair inconsistencies when measuring a "
             "base tree; never use for candidate verification. This option is "
             "forbidden with --diff-base because differential scans apply "
             "base-side relaxations internally while keeping the candidate "
             "strict.",
    )
    args = parser.parse_args(argv)

    if args.diff_base and args.allow_missing_ledger:
        parser.error(
            "--diff-base cannot be combined with --allow-missing-ledger: "
            "differential scans apply base-side relaxations internally; "
            "the candidate side must remain strict"
        )

    if args.diff_base and args.allow_legacy_prompt_pairs:
        parser.error(
            "--diff-base cannot be combined with --allow-legacy-prompt-pairs: "
            "the candidate side of a differential scan must stay strict"
        )

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        if args.diff_base:
            return diff_failure_sets(args.root, args.diff_base, commit)
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
            allow_missing_reference_mode=args.allow_missing_reference_mode,
            allow_legacy_prompt_pairs=args.allow_legacy_prompt_pairs,
        )
    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())



