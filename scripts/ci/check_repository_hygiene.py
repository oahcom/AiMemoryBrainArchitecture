#!/usr/bin/env python3
"""Check committed repository hygiene and PR new-file admission."""

import argparse
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parents[1])
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from ci.hygiene_manifest_checks import (
    COMMENT_RE,
    FENCE_RE,
    LOCAL_LINK_RE,
    MANIFEST_SCHEMA_REGISTRY,
    SCHEMA_REGISTRY_DISPOSITION,
    SCHEMA_REGISTRY_FIELDS,
    SCHEMA_REGISTRY_VERSION,
    WORK_ITEMS_DIR,
    WORK_ITEMS_INDEX,
    _implementation_mapping,
    _manifest_identity_is_valid,
    _mapping_scalar,
    _strip_yaml_scalar,
    _top_level_manifest_scalar,
    check_index_membership as _check_index_membership_impl,
    check_work_item_manifest_consistency as _check_work_item_manifest_consistency_impl,
    index_entry_directories,
    load_manifest_schema_registry as _load_manifest_schema_registry_impl,
    work_item_directories,
)
from ci.hygiene_path_admission import (
    AID_293_CARRIER_DATA_PATH,
    AID_REFERENCE_MODEL_GITIGNORE_RE,
    AID_SOURCE_SNAPSHOT_RE,
    ALLOWED_CONFIG_PATHS,
    ALLOWED_DATA_PATHS,
    ALLOWED_DOCUMENT_SUFFIXES,
    ALLOWED_SOURCE_SUFFIXES,
    APPROVAL_RECORD_ADMISSION_RE,
    ARCHITECTURE_METADATA_SCHEMA_RE,
    BASELINE_FILE_RE,
    CHECK_VERSION,
    CLAIM_CARRIER_DATA_PATH,
    CONFORMANCE_PACKAGE_FILES_RE,
    CONFORMANCE_PROVIDER_REQUIREMENTS_RE,
    CONFORMANCE_VECTOR_RE,
    DOCUMENT_SCOPE_REGISTRY_RE,
    FULL_SHA_RE,
    GOV_DOC_001_INHERITANCE_RE,
    GOVERNANCE_EVIDENCE_RE,
    GOVERNANCE_SUPERSESSION_INDEX_RE,
    MANIFEST_SCHEMA_REGISTRY_RE,
    PROHIBITED_PATHS,
    PROTOCOL_SCHEMA_RE,
    REGISTRY_ADJUDICATION_SCHEMA_RE,
    REGISTRY_MIGRATION_INVENTORY_RE,
    REMOTE_WORKER_INVENTORY_RE,
    REQUIREMENTS_FILE_RE,
    ROOT_SCRATCH_PREFIXES,
    TRUSTED_ROOT_SIGNERS_PATH,
    WORK_ITEM_MANIFEST_RE,
    WORK_ITEM_MANIFEST_SCHEMA_RE,
    WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE,
    WORK_ITEM_REGISTRY_SCHEMA_RE,
    _is_trusted_roots_namespace_path,
    check_new_paths,
    check_prohibited_head_paths,
    error,
    is_allowed_new_path,
    is_root_scratch_path,
    repository_root,
    resolve_commit,
    run_git,
    tree_entries,
    tree_paths,
)
from ci.hygiene_review_parser import (
    REVIEW_BASELINE_HEADER,
    REVIEW_BASELINE_PATH,
    REVIEW_BASELINE_VERSION,
    REVIEW_CONTRACT_ENFORCED_BY,
    REVIEW_CONTRACT_FIELDS,
    REVIEW_CONTRACT_FREEZE_COMMIT,
    REVIEW_CONTRACT_FROZEN_FINDING_COUNT,
    REVIEW_CONTRACT_STATUSES,
    REVIEW_EVIDENCE_URL_RE,
    REVIEW_IDENTITY_SENTINELS,
    REVIEW_INVALID,
    REVIEW_INVALID_IDENTITIES,
    REVIEW_MISSING_OBJECT,
    REVIEW_RETIRED_IDENTITY_LITERALS,
    REVIEW_SHA_RE,
    REVIEW_VIOLATION_CODES,
    _parse_review_node,
    _review_node,
    _review_scalar,
    _review_violation_codes,
)
from ci.hygiene_review_ratchet import (
    DERUST_CUTOFF_COMMIT,
    DERUST_CUTOFF_DATE,
    _extract_manifest_iso_date,
    _is_git_ancestor,
    _is_pre_derust_review_fallback_allowed,
    _parse_review_baseline,
    _read_review_baseline,
    _review_findings,
    _review_scan_summary,
    _serialize_review_baseline,
    check_review_contract as _check_review_contract_impl,
    evaluate_review_ratchet,
    write_review_baseline,
)
from ci.hygiene_schema_rules import is_allowed_hygiene_schema_path
from traceability_helpers import (
    check_work_item_index_membership,
    manifest_identity_is_valid,
)


def check_index_membership(root, commit, head_paths):
    return _check_index_membership_impl(
        root, commit, head_paths, run_git_fn=run_git
    )


def load_manifest_schema_registry(root, commit):
    return _load_manifest_schema_registry_impl(
        root, commit, run_git_fn=run_git
    )


def check_work_item_manifest_consistency(root, commit, head_paths):
    return _check_work_item_manifest_consistency_impl(
        root, commit, head_paths, run_git_fn=run_git
    )



def check_review_contract(
    root,
    base_commit,
    head_commit,
    head_paths,
    *,
    freeze_commit=None,
    frozen_finding_count=None,
):
    return _check_review_contract_impl(
        root,
        base_commit,
        head_commit,
        head_paths,
        freeze_commit=(
            REVIEW_CONTRACT_FREEZE_COMMIT
            if freeze_commit is None
            else freeze_commit
        ),
        frozen_finding_count=(
            REVIEW_CONTRACT_FROZEN_FINDING_COUNT
            if frozen_finding_count is None
            else frozen_finding_count
        ),
    )


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", help="full base commit SHA")
    parser.add_argument("--head", help="full final head commit SHA")
    # The head-tree half -- prohibited paths, INDEX membership, manifest
    # consistency -- is real work that needs no range. New-file admission is
    # the half that cannot run without one. Before this option existed the two
    # were indistinguishable from the outside: a caller that omitted
    # --base/--head received the same "passed" line as a run that had performed
    # admission, so a CI step that had degraded to the head-tree half stayed
    # green (repository-hygiene.yml ran this script twice, once without a
    # range). The weaker half is no longer the default: it has to be named,
    # and an unqualified run is refused rather than downgraded.
    parser.add_argument(
        "--write-review-baseline",
        action="store_true",
        help=(
            "write the review baseline from --base-ref; only valid with "
            "--bootstrap-review-baseline"
        ),
    )
    parser.add_argument(
        "--bootstrap-review-baseline",
        action="store_true",
        help="create the review baseline once, from --base-ref",
    )
    parser.add_argument(
        "--base-ref",
        help="commit SHA the review baseline is generated from",
    )
    parser.add_argument(
        "--head-tree-only",
        action="store_true",
        help=(
            "run only the checks that need no --base/--head; new-file "
            "admission is reported SKIPPED, never reported as passed"
        ),
    )
    args = parser.parse_args()

    if bool(args.base) != bool(args.head):
        parser.error("--base and --head must be supplied together")

    if args.head_tree_only and (args.base or args.head):
        parser.error(
            "--head-tree-only cannot be combined with --base and --head"
        )

    if (
        args.write_review_baseline
        or args.bootstrap_review_baseline
        or args.base_ref is not None
    ):
        if args.base or args.head or args.head_tree_only:
            parser.error(
                "review baseline generation cannot be combined with "
                "--base, --head or --head-tree-only"
            )
        if not args.bootstrap_review_baseline:
            parser.error(
                "--bootstrap-review-baseline is required to write the review "
                "baseline"
            )
        if not args.write_review_baseline:
            parser.error(
                "--write-review-baseline is required with "
                "--bootstrap-review-baseline"
            )
        if not args.base_ref:
            parser.error(
                "--base-ref is required with --bootstrap-review-baseline"
            )

    return args


def main():
    args = parse_args()

    if args.bootstrap_review_baseline:
        try:
            return write_review_baseline(repository_root(), args.base_ref)
        except RuntimeError as exc:
            error(f"review baseline bootstrap cannot be determined: {exc}")
            return 2

    # Refuse an unqualified run before touching the repository. The most this
    # script can say without a range is "admission did not run", and a check
    # that did not run must not report success. Exit 2 is the INCOMPLETE code
    # this script already uses when a condition cannot be determined, so a
    # caller that forgot the range fails closed instead of reading green.
    if not (args.base and args.head) and not args.head_tree_only:
        print(
            "Repository new-file admission SKIPPED "
            "(new-file admission requires --base and --head)."
        )
        error(
            "repository hygiene cannot be determined: "
            "new-file admission requires --base and --head"
        )
        return 2

    try:
        root = repository_root()

        # The original committed-HEAD denylist remains active on PR and push.
        head_for_denylist = (
            resolve_commit(root, args.head, "head SHA")
            if args.head
            else "HEAD"
        )
        head_paths = tree_paths(root, head_for_denylist)

        # The ranged invocation compares the PR head with the exact base
        # commit supplied by the CI event. Head-tree-only is explicitly a
        # weaker mode and cannot claim that the review ratchet ran.
        if args.base and args.head:
            base_commit = resolve_commit(root, args.base, "base SHA")
            changed_paths = run_git([
                "-C",
                root,
                "diff",
                "--name-only",
                f"{base_commit}...{head_for_denylist}",
            ]).decode("utf-8").splitlines()

            review_contract_paths = [
                path
                for path in changed_paths
                if WORK_ITEM_MANIFEST_RE.fullmatch(path)
                or path == REVIEW_BASELINE_PATH
            ]

            if review_contract_paths:
                review_violations = check_review_contract(
                    root,
                    base_commit,
                    head_for_denylist,
                    head_paths,
                )
                if review_violations:
                    return 1

        prohibited = check_prohibited_head_paths(head_paths)

        if prohibited:
            for path in prohibited:
                error(
                    "repository hygiene violation: "
                    f"prohibited committed file '{path}'"
                )
            return 1

        membership = check_index_membership(root, head_for_denylist, head_paths)
        if membership:
            for violation in membership:
                error(violation)
            return 1

        manifest_consistency = check_work_item_manifest_consistency(
            root,
            head_for_denylist,
            head_paths,
        )
        if manifest_consistency:
            for violation in manifest_consistency:
                error(violation)
            return 1

        if args.base and args.head:
            return check_new_paths(root, args.base, args.head)

    except RuntimeError as exc:
        error(f"repository hygiene cannot be determined: {exc}")
        return 2

    print(
        "Repository hygiene head-tree checks complete "
        f"(version={CHECK_VERSION}). "
        "New-file admission SKIPPED "
        "(new-file admission requires --base and --head)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
