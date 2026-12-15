#!/usr/bin/env python3
"""Check committed repository hygiene and PR new-file admission."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci.hygiene_schema_rules import is_allowed_hygiene_schema_path
from traceability_helpers import (
    check_work_item_index_membership, manifest_identity_is_valid,
)


# Version note: 2026-11-27.1 is not a rule change -- the allowlist below is
# unchanged -- but it is a contract change and it has to be distinguishable in
# a log. A run that omits --base/--head used to print the same "passed" line as
# a run that performed new-file admission; a reader cannot tell the two
# 2026-11-24.8 PASSes apart. From this version the unqualified run exits 2 with
# SKIPPED and the head-tree half must be requested with --head-tree-only, so a
# 2026-11-27.1 PASS with no "SKIPPED" in it means admission actually ran.
# 2026-11-27.2 is a rule change on the head-tree half: index membership fails
# closed when either side of the relation is absent, where it used to return no
# violations over an empty set (AID-2026-199, #1212). The two versions are
# separate numbers on purpose -- one changed the contract, the other the rules.
# 2026-11-28.1 is a rule change on two fronts. One exact path,
# `00-governance/schemas/work-item-registry.schema.json`, joins the admission
# allowlist for the canonical work-item registry (AID-2026-293): the schema is
# JSON, and JSON was admitted only at named configuration paths, so the new file
# could not land without this line. The same version admits the two registry
# migration artifacts by exact path (D21, AID-2026-297). No existing path
# changes verdict.
#
#
# 2026-11-28.3 is a combined rule change incorporating two independently
# developed admission changes that both used 2026-11-28.2 on their respective
# branches. It admits the exact legacy work-item ledger report paths
# `14-ai-development/reports/work-item-legacy-cohort.json` and
# `14-ai-development/reports/work-item-legacy-disposition.json` for the
# repository hygiene legacy ledger workflow. It also preserves exact-path
# admission for `00-governance/schemas/work-item-registry.schema.json` and
# adds fixture-only admission for direct children of
# `00-governance/schemas/fixtures/` ending in `.yaml` or `.expected.json`.
# These are separately scoped asset classes; the fixture rule does not admit
# arbitrary JSON or YAML files elsewhere under `00-governance/schemas/` or
# anywhere else in the repository. The version is advanced to .3 because the
# merged checker contains both independently versioned rule changes.
#
# 2026-11-28.3 also carries the two registry migration artifacts by exact path
# (D21, AID-2026-297): `00-governance/registry-adjudications/schema.json` and
# `00-governance/registry-migration/inventory.yaml`. Exact paths, not directory
# patterns, so a second JSON or YAML in those directories stays refused.
#
# The same merged .3 also carries the AID-2026-345 rule change: admit only the
# exact AID-2026-345 carrier-data.yaml path; other YAML files remain denied.
# 2026-11-28.4 is a contract change: the `review:` record is validated
# structurally and a base-to-head finding ratchet reports only newly introduced
# `(manifest_path, violation_code)` identities (AID-2026-361). The admission
# rules above are unchanged.
#
# 2026-11-29.1 is a rule change on one exact path: the #262 AC6 claim carrier
# `reviews/architecture/claim-verification/claims.yaml` is admitted so the
# review it records can be re-run from the tree. Sibling YAML in the same
# directory stays refused, and the M24/M25 pair below pins both halves.
#
# 2026-11-29.2 is a rule change on one exact path:
# `.governance/supersession-index.json` is admitted as the generated
# supersession index required by the document-management policy.
# This is an exact-path rule, not a directory allowance. Other JSON
# files under `.governance/` remain refused. The change does not alter
# the verdict for any previously admitted or rejected path.
#
# 2026-11-29.3 is a rule change on one exact configuration path:
# `scripts/ci/config/main-required-contexts.json` is admitted for the
# required-context inventory. Arbitrary JSON files remain refused.
#
# 2026-11-29.4 is a rule change on the review contract: the nine-key node is
# validated against an explicit historical-debt baseline
# (scripts/ci/baselines/review-contract.txt) instead of treating the base
# tree's findings as a silent grandfather set. The bare `review: PENDING`
# scalar stops being compliant, every finding carries a stable violation code,
# and the baseline may only shrink (AID-2026-361 follow-up). Bootstrap is
# anchored to the immutable freeze commit recorded beside the baseline, so a
# violation introduced on main after the freeze stays a regression instead of
# becoming history.
# 2026-12-03.1 is a rule change on one exact path:
# `crates/brain-cli/recall-limits.defaults.conf` is admitted as the auditable
# NT-05 budget defaults that brain-cli embeds with include_str!. The path is
# exact, not a `.conf` suffix allowance, so other configuration files remain
# refused.
# Version 2026-12-04.1:
# Added a narrowly scoped admission rule for canonical approval records
# under 09-security-governance/approval-records/.
# The rule admits only direct APR-YYYY-NNNN.yaml files and does not
# introduce a general YAML admission exception.

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

try:
    from .hygiene_path_admission import (
        _register_facade,
        CHECK_VERSION,
        PROHIBITED_PATHS,
        ALLOWED_SOURCE_SUFFIXES,
        ALLOWED_DOCUMENT_SUFFIXES,
        ALLOWED_CONFIG_PATHS,
        ALLOWED_DATA_PATHS,
        AID_293_CARRIER_DATA_PATH,
        CLAIM_CARRIER_DATA_PATH,
        REQUIREMENTS_FILE_RE,
        FULL_SHA_RE,
        WORK_ITEM_MANIFEST_RE,
        MANIFEST_SCHEMA_REGISTRY_RE,
        WORK_ITEM_MANIFEST_SCHEMA_RE,
        CONFORMANCE_PROVIDER_REQUIREMENTS_RE,
        CONFORMANCE_PACKAGE_FILES_RE,
        AID_SOURCE_SNAPSHOT_RE,
        AID_REFERENCE_MODEL_GITIGNORE_RE,
        PROTOCOL_SCHEMA_RE,
        CONFORMANCE_VECTOR_RE,
        GOVERNANCE_EVIDENCE_RE,
        BASELINE_FILE_RE,
        GOV_DOC_001_INHERITANCE_RE,
        GOVERNANCE_SUPERSESSION_INDEX_RE,
        ARCHITECTURE_METADATA_SCHEMA_RE,
        DOCUMENT_SCOPE_REGISTRY_RE,
        WORK_ITEM_REGISTRY_SCHEMA_RE,
        REGISTRY_ADJUDICATION_SCHEMA_RE,
        REGISTRY_MIGRATION_INVENTORY_RE,
        WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE,
        REMOTE_WORKER_INVENTORY_RE,
        APPROVAL_RECORD_ADMISSION_RE,
        error,
        run_git,
        repository_root,
        resolve_commit,
        tree_paths,
        is_allowed_new_path,
        ROOT_SCRATCH_PREFIXES,
        is_root_scratch_path,
        check_prohibited_head_paths,
        check_new_paths,
    )
    from .hygiene_work_item_consistency import (
        WORK_ITEMS_DIR,
        WORK_ITEMS_INDEX,
        MANIFEST_SCHEMA_REGISTRY,
        SCHEMA_REGISTRY_VERSION,
        SCHEMA_REGISTRY_DISPOSITION,
        SCHEMA_REGISTRY_FIELDS,
        LOCAL_LINK_RE,
        FENCE_RE,
        COMMENT_RE,
        work_item_directories,
        index_entry_directories,
        _manifest_identity_is_valid,
        check_index_membership,
        _mapping_scalar,
        _strip_yaml_scalar,
        _implementation_mapping,
        _top_level_manifest_scalar,
        load_manifest_schema_registry,
        check_work_item_manifest_consistency,
    )
    from .hygiene_review_parser import (
        REVIEW_BASELINE_PATH,
        REVIEW_BASELINE_VERSION,
        REVIEW_CONTRACT_ENFORCED_BY,
        REVIEW_CONTRACT_FREEZE_COMMIT,
        REVIEW_CONTRACT_FROZEN_FINDING_COUNT,
        REVIEW_CONTRACT_FIELDS,
        REVIEW_CONTRACT_STATUSES,
        REVIEW_SHA_RE,
        REVIEW_INVALID,
        REVIEW_IDENTITY_SENTINELS,
        REVIEW_RETIRED_IDENTITY_LITERALS,
        REVIEW_INVALID_IDENTITIES,
        REVIEW_EVIDENCE_URL_RE,
        REVIEW_MISSING_OBJECT,
        REVIEW_VIOLATION_CODES,
        REVIEW_BASELINE_HEADER,
        _review_scalar,
        _review_node,
        _review_violation_codes,
        _parse_review_node,
    )
    from .hygiene_review_ratchet import (
        DERUST_CUTOFF_DATE,
        DERUST_CUTOFF_COMMIT,
        _ISO_DATE_RE,
        _MANIFEST_DATE_LINE_RE,
        _extract_manifest_iso_date,
        _is_git_ancestor,
        _is_pre_derust_review_fallback_allowed,
        _review_findings,
        _parse_review_baseline,
        _serialize_review_baseline,
        evaluate_review_ratchet,
        _read_review_baseline,
        _review_scan_summary,
        check_review_contract,
        write_review_baseline,
    )
except ImportError:
    from hygiene_path_admission import (
        _register_facade,
        CHECK_VERSION,
        PROHIBITED_PATHS,
        ALLOWED_SOURCE_SUFFIXES,
        ALLOWED_DOCUMENT_SUFFIXES,
        ALLOWED_CONFIG_PATHS,
        ALLOWED_DATA_PATHS,
        AID_293_CARRIER_DATA_PATH,
        CLAIM_CARRIER_DATA_PATH,
        REQUIREMENTS_FILE_RE,
        FULL_SHA_RE,
        WORK_ITEM_MANIFEST_RE,
        MANIFEST_SCHEMA_REGISTRY_RE,
        WORK_ITEM_MANIFEST_SCHEMA_RE,
        CONFORMANCE_PROVIDER_REQUIREMENTS_RE,
        CONFORMANCE_PACKAGE_FILES_RE,
        AID_SOURCE_SNAPSHOT_RE,
        AID_REFERENCE_MODEL_GITIGNORE_RE,
        PROTOCOL_SCHEMA_RE,
        CONFORMANCE_VECTOR_RE,
        GOVERNANCE_EVIDENCE_RE,
        BASELINE_FILE_RE,
        GOV_DOC_001_INHERITANCE_RE,
        GOVERNANCE_SUPERSESSION_INDEX_RE,
        ARCHITECTURE_METADATA_SCHEMA_RE,
        DOCUMENT_SCOPE_REGISTRY_RE,
        WORK_ITEM_REGISTRY_SCHEMA_RE,
        REGISTRY_ADJUDICATION_SCHEMA_RE,
        REGISTRY_MIGRATION_INVENTORY_RE,
        WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE,
        REMOTE_WORKER_INVENTORY_RE,
        APPROVAL_RECORD_ADMISSION_RE,
        error,
        run_git,
        repository_root,
        resolve_commit,
        tree_paths,
        is_allowed_new_path,
        ROOT_SCRATCH_PREFIXES,
        is_root_scratch_path,
        check_prohibited_head_paths,
        check_new_paths,
    )
    from hygiene_work_item_consistency import (
        WORK_ITEMS_DIR,
        WORK_ITEMS_INDEX,
        MANIFEST_SCHEMA_REGISTRY,
        SCHEMA_REGISTRY_VERSION,
        SCHEMA_REGISTRY_DISPOSITION,
        SCHEMA_REGISTRY_FIELDS,
        LOCAL_LINK_RE,
        FENCE_RE,
        COMMENT_RE,
        work_item_directories,
        index_entry_directories,
        _manifest_identity_is_valid,
        check_index_membership,
        _mapping_scalar,
        _strip_yaml_scalar,
        _implementation_mapping,
        _top_level_manifest_scalar,
        load_manifest_schema_registry,
        check_work_item_manifest_consistency,
    )
    from hygiene_review_parser import (
        REVIEW_BASELINE_PATH,
        REVIEW_BASELINE_VERSION,
        REVIEW_CONTRACT_ENFORCED_BY,
        REVIEW_CONTRACT_FREEZE_COMMIT,
        REVIEW_CONTRACT_FROZEN_FINDING_COUNT,
        REVIEW_CONTRACT_FIELDS,
        REVIEW_CONTRACT_STATUSES,
        REVIEW_SHA_RE,
        REVIEW_INVALID,
        REVIEW_IDENTITY_SENTINELS,
        REVIEW_RETIRED_IDENTITY_LITERALS,
        REVIEW_INVALID_IDENTITIES,
        REVIEW_EVIDENCE_URL_RE,
        REVIEW_MISSING_OBJECT,
        REVIEW_VIOLATION_CODES,
        REVIEW_BASELINE_HEADER,
        _review_scalar,
        _review_node,
        _review_violation_codes,
        _parse_review_node,
    )
    from hygiene_review_ratchet import (
        DERUST_CUTOFF_DATE,
        DERUST_CUTOFF_COMMIT,
        _ISO_DATE_RE,
        _MANIFEST_DATE_LINE_RE,
        _extract_manifest_iso_date,
        _is_git_ancestor,
        _is_pre_derust_review_fallback_allowed,
        _review_findings,
        _parse_review_baseline,
        _serialize_review_baseline,
        evaluate_review_ratchet,
        _read_review_baseline,
        _review_scan_summary,
        check_review_contract,
        write_review_baseline,
    )

_register_facade(sys.modules[__name__])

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
