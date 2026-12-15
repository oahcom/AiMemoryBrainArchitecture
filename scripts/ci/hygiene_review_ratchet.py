"""Review ratchet, baseline generation, and derust cutoff checks."""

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

try:
    from .hygiene_path_admission import (_effective_attr, CHECK_VERSION, PROHIBITED_PATHS, ALLOWED_SOURCE_SUFFIXES, ALLOWED_DOCUMENT_SUFFIXES, ALLOWED_CONFIG_PATHS, ALLOWED_DATA_PATHS, AID_293_CARRIER_DATA_PATH, CLAIM_CARRIER_DATA_PATH, REQUIREMENTS_FILE_RE, FULL_SHA_RE, WORK_ITEM_MANIFEST_RE, MANIFEST_SCHEMA_REGISTRY_RE, WORK_ITEM_MANIFEST_SCHEMA_RE, CONFORMANCE_PROVIDER_REQUIREMENTS_RE, CONFORMANCE_PACKAGE_FILES_RE, AID_SOURCE_SNAPSHOT_RE, AID_REFERENCE_MODEL_GITIGNORE_RE, PROTOCOL_SCHEMA_RE, CONFORMANCE_VECTOR_RE, GOVERNANCE_EVIDENCE_RE, BASELINE_FILE_RE, GOV_DOC_001_INHERITANCE_RE, GOVERNANCE_SUPERSESSION_INDEX_RE, ARCHITECTURE_METADATA_SCHEMA_RE, DOCUMENT_SCOPE_REGISTRY_RE, WORK_ITEM_REGISTRY_SCHEMA_RE, REGISTRY_ADJUDICATION_SCHEMA_RE, REGISTRY_MIGRATION_INVENTORY_RE, WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE, REMOTE_WORKER_INVENTORY_RE, APPROVAL_RECORD_ADMISSION_RE, error, run_git, repository_root, resolve_commit, tree_paths, is_allowed_new_path, ROOT_SCRATCH_PREFIXES, is_root_scratch_path, check_prohibited_head_paths, check_new_paths)
    from .hygiene_work_item_consistency import (WORK_ITEMS_DIR, WORK_ITEMS_INDEX, MANIFEST_SCHEMA_REGISTRY, SCHEMA_REGISTRY_VERSION, SCHEMA_REGISTRY_DISPOSITION, SCHEMA_REGISTRY_FIELDS, LOCAL_LINK_RE, FENCE_RE, COMMENT_RE, work_item_directories, index_entry_directories, _manifest_identity_is_valid, check_index_membership, _mapping_scalar, _strip_yaml_scalar, _implementation_mapping, _top_level_manifest_scalar, load_manifest_schema_registry, check_work_item_manifest_consistency)
    from .hygiene_review_parser import (REVIEW_BASELINE_PATH, REVIEW_BASELINE_VERSION, REVIEW_CONTRACT_ENFORCED_BY, REVIEW_CONTRACT_FREEZE_COMMIT, REVIEW_CONTRACT_FROZEN_FINDING_COUNT, REVIEW_CONTRACT_FIELDS, REVIEW_CONTRACT_STATUSES, REVIEW_SHA_RE, REVIEW_INVALID, REVIEW_IDENTITY_SENTINELS, REVIEW_RETIRED_IDENTITY_LITERALS, REVIEW_INVALID_IDENTITIES, REVIEW_EVIDENCE_URL_RE, REVIEW_MISSING_OBJECT, REVIEW_VIOLATION_CODES, REVIEW_BASELINE_HEADER, _review_scalar, _review_node, _review_violation_codes, _parse_review_node)
except ImportError:
    from hygiene_path_admission import (_effective_attr, CHECK_VERSION, PROHIBITED_PATHS, ALLOWED_SOURCE_SUFFIXES, ALLOWED_DOCUMENT_SUFFIXES, ALLOWED_CONFIG_PATHS, ALLOWED_DATA_PATHS, AID_293_CARRIER_DATA_PATH, CLAIM_CARRIER_DATA_PATH, REQUIREMENTS_FILE_RE, FULL_SHA_RE, WORK_ITEM_MANIFEST_RE, MANIFEST_SCHEMA_REGISTRY_RE, WORK_ITEM_MANIFEST_SCHEMA_RE, CONFORMANCE_PROVIDER_REQUIREMENTS_RE, CONFORMANCE_PACKAGE_FILES_RE, AID_SOURCE_SNAPSHOT_RE, AID_REFERENCE_MODEL_GITIGNORE_RE, PROTOCOL_SCHEMA_RE, CONFORMANCE_VECTOR_RE, GOVERNANCE_EVIDENCE_RE, BASELINE_FILE_RE, GOV_DOC_001_INHERITANCE_RE, GOVERNANCE_SUPERSESSION_INDEX_RE, ARCHITECTURE_METADATA_SCHEMA_RE, DOCUMENT_SCOPE_REGISTRY_RE, WORK_ITEM_REGISTRY_SCHEMA_RE, REGISTRY_ADJUDICATION_SCHEMA_RE, REGISTRY_MIGRATION_INVENTORY_RE, WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE, REMOTE_WORKER_INVENTORY_RE, APPROVAL_RECORD_ADMISSION_RE, error, run_git, repository_root, resolve_commit, tree_paths, is_allowed_new_path, ROOT_SCRATCH_PREFIXES, is_root_scratch_path, check_prohibited_head_paths, check_new_paths)
    from hygiene_work_item_consistency import (WORK_ITEMS_DIR, WORK_ITEMS_INDEX, MANIFEST_SCHEMA_REGISTRY, SCHEMA_REGISTRY_VERSION, SCHEMA_REGISTRY_DISPOSITION, SCHEMA_REGISTRY_FIELDS, LOCAL_LINK_RE, FENCE_RE, COMMENT_RE, work_item_directories, index_entry_directories, _manifest_identity_is_valid, check_index_membership, _mapping_scalar, _strip_yaml_scalar, _implementation_mapping, _top_level_manifest_scalar, load_manifest_schema_registry, check_work_item_manifest_consistency)
    from hygiene_review_parser import (REVIEW_BASELINE_PATH, REVIEW_BASELINE_VERSION, REVIEW_CONTRACT_ENFORCED_BY, REVIEW_CONTRACT_FREEZE_COMMIT, REVIEW_CONTRACT_FROZEN_FINDING_COUNT, REVIEW_CONTRACT_FIELDS, REVIEW_CONTRACT_STATUSES, REVIEW_SHA_RE, REVIEW_INVALID, REVIEW_IDENTITY_SENTINELS, REVIEW_RETIRED_IDENTITY_LITERALS, REVIEW_INVALID_IDENTITIES, REVIEW_EVIDENCE_URL_RE, REVIEW_MISSING_OBJECT, REVIEW_VIOLATION_CODES, REVIEW_BASELINE_HEADER, _review_scalar, _review_node, _review_violation_codes, _parse_review_node)

DERUST_CUTOFF_DATE = "2026-12-13"
DERUST_CUTOFF_COMMIT = "858b0ca823d97bb715ff71c214cf31b658b41359"
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_MANIFEST_DATE_LINE_RE = re.compile(
    r"^date:\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s#]+))\s*(?:#.*)?$"
)


def _extract_manifest_iso_date(text):
    """Return the top-level manifest date only when it is a strict YYYY-MM-DD."""
    for line in text.splitlines():
        match = _effective_attr("_MANIFEST_DATE_LINE_RE", _MANIFEST_DATE_LINE_RE).fullmatch(line)
        if match:
            raw = next((g for g in match.groups() if g is not None), "")
            return raw if _effective_attr("_ISO_DATE_RE", _ISO_DATE_RE).fullmatch(raw) else None
    return None


def _is_git_ancestor(root, ancestor_sha, descendant_sha, cache):
    """True iff ancestor_sha is a Git ancestor of descendant_sha (fail-closed)."""
    key = (ancestor_sha, descendant_sha)
    if key not in cache:
        try:
            res = subprocess.run(
                [
                    "git", "-C", root, "merge-base", "--is-ancestor",
                    ancestor_sha, descendant_sha,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            cache[key] = res.returncode == 0
        except OSError:
            cache[key] = False
    return cache[key]


def _is_pre_derust_review_fallback_allowed(root, reviewed_head, text, ancestor_cache):
    """Allow reviewed_head_sha fallback only for pre-De-Rust historical manifests."""
    if _is_git_ancestor(root, reviewed_head, _effective_attr("DERUST_CUTOFF_COMMIT", DERUST_CUTOFF_COMMIT), ancestor_cache):
        return True
    manifest_date = _extract_manifest_iso_date(text)
    return manifest_date is not None and manifest_date < _effective_attr("DERUST_CUTOFF_DATE", DERUST_CUTOFF_DATE)


def _review_findings(root, commit, paths):
    """Return finding identities, not prose, for one committed tree.

    All manifest blobs are read in one cat-file batch. The input is derived
    only from committed tree paths; no working-tree content is consulted.
    """
    pure_arch = (
        "Cargo.toml" not in paths
        and not (Path(root) / "Cargo.toml").exists()
    )
    ancestor_cache = {}
    manifest_paths = sorted(
        path for path in paths
        if _effective_attr("WORK_ITEM_MANIFEST_RE", WORK_ITEM_MANIFEST_RE).fullmatch(path)
    )
    if not manifest_paths:
        return set()

    request = "".join(
        f"{commit}:{path}\n"
        for path in manifest_paths
    ).encode("utf-8")

    try:
        result = subprocess.run(
            ["git", "-C", root, "cat-file", "--batch"],
            input=request,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise RuntimeError(
            f"cannot start git cat-file --batch: {exc}"
        ) from exc

    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            "git cat-file --batch failed while reading review manifests"
            + (f": {detail}" if detail else "")
        )

    output = result.stdout
    offset = 0
    findings = set()
    lookups = []
    lookup_meta = []

    for path in manifest_paths:
        header_end = output.find(b"\n", offset)
        if header_end < 0:
            raise RuntimeError(
                f"git cat-file --batch returned a truncated header for '{path}'"
            )

        header = output[offset:header_end].split()
        offset = header_end + 1

        if len(header) != 3 or header[1] != b"blob":
            raise RuntimeError(
                f"git cat-file --batch could not resolve review manifest '{path}'"
            )

        try:
            size = int(header[2])
        except ValueError as exc:
            raise RuntimeError(
                f"git cat-file --batch returned an invalid blob size for '{path}'"
            ) from exc

        if size < 0 or offset + size >= len(output):
            raise RuntimeError(
                f"git cat-file --batch returned a truncated blob for '{path}'"
            )

        raw = output[offset:offset + size]
        offset += size

        if output[offset:offset + 1] != b"\n":
            raise RuntimeError(
                f"git cat-file --batch returned an invalid blob boundary for '{path}'"
            )
        offset += 1

        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                f"'{path}' is not valid UTF-8; review contract cannot be read"
            ) from exc

        codes, values = _review_node(text)
        for code in codes:
            findings.add((path, code))

        # A string is not evidence and a 40-hex string is not a commit. Both
        # are resolved against the same committed tree the codes came from, so
        # "the reference exists" means "the reference exists in what is being
        # reviewed", not "the author's working copy once contained it".
        refs = values.get("evidence_refs")
        if isinstance(refs, list):
            for ref in refs:
                if not isinstance(ref, str) or not ref:
                    continue
                if ref.startswith(("http://", "https://")):
                    if _effective_attr("REVIEW_EVIDENCE_URL_RE", REVIEW_EVIDENCE_URL_RE).fullmatch(ref) is None:
                        findings.add((path, "REVIEW_EVIDENCE_REFS_INVALID"))
                    continue
                if ref.startswith("/") or "\\" in ref or ".." in ref.split("/"):
                    findings.add((path, "REVIEW_EVIDENCE_REFS_INVALID"))
                    continue
                # Repository-relative is the canonical spelling; a manifest may
                # also name evidence beside itself. Both resolve against the
                # reviewed tree, so neither can pass on a working-copy file.
                group = ("evidence", path, len(lookups))
                lookups.append(f"{commit}:{ref}")
                lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))
                lookups.append(f"{commit}:{path.rsplit('/', 1)[0]}/{ref}")
                lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))
                reviewed_head = values.get("reviewed_head_sha")
                if (
                    pure_arch
                    and isinstance(reviewed_head, str)
                    and len(reviewed_head) == 40
                    and all(c in "0123456789abcdefABCDEF" for c in reviewed_head)
                    and ref.startswith(("crates/", "benchmarks/"))
                    and _is_pre_derust_review_fallback_allowed(
                        root, reviewed_head, text, ancestor_cache
                    )
                ):
                    lookups.append(f"{reviewed_head}:{ref}")
                    lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))

        for key in ("reviewed_base_sha", "reviewed_head_sha"):
            value = values.get(key)
            if not isinstance(value, str):
                continue
            group = ("sha", path, len(lookups))
            lookups.append(f"{value}^{{commit}}")
            lookup_meta.append((path, "REVIEW_SHA_INVALID", group))

    if offset != len(output):
        raise RuntimeError(
            "git cat-file --batch returned unexpected trailing output"
        )

    if lookups:
        request = "".join(f"{spec}\n" for spec in lookups).encode("utf-8")
        try:
            checked = subprocess.run(
                ["git", "-C", root, "cat-file", "--batch-check"],
                input=request,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise RuntimeError(
                "cannot start git cat-file --batch-check: "
                f"{exc}"
            ) from exc
        if checked.returncode != 0:
            detail = checked.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(
                "git cat-file --batch-check failed while resolving review "
                "evidence and SHAs"
                + (f": {detail}" if detail else "")
            )
        resolved = checked.stdout.decode("utf-8", errors="replace").splitlines()
        if len(resolved) != len(lookups):
            raise RuntimeError(
                "git cat-file --batch-check returned "
                f"{len(resolved)} lines for {len(lookups)} references"
            )
        missing = []
        present = set()
        for (path, code, group), line in zip(lookup_meta, resolved):
            if line.rstrip().endswith(f" {_effective_attr('REVIEW_MISSING_OBJECT', REVIEW_MISSING_OBJECT)}"):
                missing.append((path, code, group))
            else:
                present.add(group)
        for path, code, group in missing:
            if group not in present:
                findings.add((path, code))

    return findings


def _parse_review_baseline(text):
    """Parse the baseline, or raise: an unreadable baseline is never empty."""
    if text.startswith("\ufeff"):
        raise RuntimeError(
            "review contract baseline must not start with a BOM"
        )
    if "\r" in text:
        raise RuntimeError(
            "review contract baseline must use LF line endings"
        )
    if not text.endswith("\n"):
        raise RuntimeError(
            "review contract baseline must end with a newline"
        )

    lines = text.split("\n")[:-1]
    header_length = len(_effective_attr("REVIEW_BASELINE_HEADER", REVIEW_BASELINE_HEADER))
    if len(lines) < header_length:
        raise RuntimeError(
            "review contract baseline is missing its fixed header"
        )
    if tuple(lines[:header_length]) != _effective_attr("REVIEW_BASELINE_HEADER", REVIEW_BASELINE_HEADER):
        raise RuntimeError(
            "review contract baseline header does not match the fixed "
            f"{header_length} lines"
        )

    entries = []
    for number, line in enumerate(lines[header_length:], start=header_length + 1):
        parts = line.split("\t")
        if len(parts) != 2:
            raise RuntimeError(
                f"review contract baseline line {number} must contain exactly "
                "one TAB"
            )
        path, code = parts
        if code != code.rstrip():
            raise RuntimeError(
                f"review contract baseline line {number} has trailing whitespace"
            )
        if not path:
            raise RuntimeError(
                f"review contract baseline line {number} has an empty path"
            )
        if not code:
            raise RuntimeError(
                f"review contract baseline line {number} has an empty code"
            )
        if code not in _effective_attr("REVIEW_VIOLATION_CODES", REVIEW_VIOLATION_CODES):
            raise RuntimeError(
                f"review contract baseline line {number} names an unknown "
                f"violation code '{code}'"
            )
        if _effective_attr("WORK_ITEM_MANIFEST_RE", WORK_ITEM_MANIFEST_RE).fullmatch(path) is None:
            raise RuntimeError(
                f"review contract baseline line {number} path '{path}' is not "
                "a work-item manifest path"
            )
        entries.append((path, code))

    if entries != sorted(entries):
        raise RuntimeError(
            "review contract baseline entries are not sorted by identity"
        )
    if len(set(entries)) != len(entries):
        raise RuntimeError(
            "review contract baseline contains a duplicate identity"
        )
    return frozenset(entries)


def _serialize_review_baseline(findings):
    lines = list(_effective_attr("REVIEW_BASELINE_HEADER", REVIEW_BASELINE_HEADER))
    lines.extend(f"{path}\t{code}" for path, code in sorted(findings))
    return "\n".join(lines) + "\n"


def evaluate_review_ratchet(
    baseline_base,
    baseline_head,
    findings_base,
    findings_head,
):
    """Return the set relations of the review ratchet; no Git, no I/O."""
    baseline_base = frozenset(baseline_base)
    baseline_head = frozenset(baseline_head)
    findings_base = frozenset(findings_base)
    findings_head = frozenset(findings_head)

    effective_baseline = baseline_base & findings_base
    new_findings = findings_head - effective_baseline
    baseline_growth = baseline_head - baseline_base

    return {
        "effective_baseline": effective_baseline,
        "new_findings": new_findings,
        "baseline_growth": baseline_growth,
        "stale_baseline": baseline_base - findings_base,
        "passed": not new_findings and not baseline_growth,
    }


def _read_review_baseline(root, commit, paths):
    """Read the baseline from one committed tree; None when it is absent."""
    if _effective_attr("REVIEW_BASELINE_PATH", REVIEW_BASELINE_PATH) not in paths:
        return None
    try:
        raw = _effective_attr("run_git", run_git)([
            "-C",
            root,
            "show",
            f"{commit}:{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}",
        ])
    except RuntimeError as exc:
        raise RuntimeError(
            f"cannot read '{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}': {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(
            f"'{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}' is not valid UTF-8"
        ) from exc
    return _parse_review_baseline(text)


def _review_scan_summary(
    merge_base,
    event_base_commit,
    head_commit,
    baseline_base,
    findings_base,
    findings_head,
    result,
):
    print(f"review_contract_baseline_version={_effective_attr('REVIEW_BASELINE_VERSION', REVIEW_BASELINE_VERSION)}")
    print(f"review_contract_base={merge_base}")
    print(f"review_contract_event_base={event_base_commit}")
    print(f"review_contract_head={head_commit}")
    print(f"review_contract_baseline_entries={len(baseline_base)}")
    print(f"review_contract_base_findings={len(findings_base)}")
    print(
        "review_contract_effective_baseline_entries="
        f"{len(result['effective_baseline'])}"
    )
    print(
        "review_contract_stale_baseline_entries="
        f"{len(result['stale_baseline'])}"
    )
    print(f"review_contract_head_findings={len(findings_head)}")
    print(f"review_contract_new_findings={len(result['new_findings'])}")
    print(f"review_contract_baseline_growth={len(result['baseline_growth'])}")
    print("review_contract_scan_complete=true")


def check_review_contract(root, base_commit, head_commit, head_paths):
    """Enforce the review contract against its recorded historical debt.

    The base tree's baseline is the only recorded authority; the base tree's
    findings decide which recorded entries still exempt anything; the head
    tree is the candidate. The baseline file may shrink but never grow, and no
    manifest is skipped because it appears in it.
    """
    merge_base = _effective_attr("run_git", run_git)([
        "-C",
        root,
        "merge-base",
        base_commit,
        head_commit,
    ]).decode("ascii").strip()

    if not _effective_attr("FULL_SHA_RE", FULL_SHA_RE).fullmatch(merge_base):
        raise RuntimeError("git merge-base returned an invalid commit SHA")

    base_paths = tree_paths(root, merge_base)

    baseline_base = _read_review_baseline(root, merge_base, base_paths)
    baseline_head = _read_review_baseline(root, head_commit, head_paths)

    findings_base = _review_findings(root, merge_base, base_paths)
    findings_head = _review_findings(root, head_commit, head_paths)

    if baseline_base is None and baseline_head is None:
        raise RuntimeError(
            f"'{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}' is absent from both the base tree and "
            "the head tree; the review contract has no recorded baseline"
        )

    violations = []

    if baseline_base is None:
        # One-time bootstrap transition. The debt boundary is the immutable
        # freeze commit, never the moving base branch: deriving history from
        # today's main would silently grandfather every violation that landed
        # after the freeze. A snapshot that cannot be scanned or does not
        # reproduce its recorded size is INCOMPLETE (exit 2) -- there is no
        # fallback to base-tree findings. The AC4 schema grandfather report is
        # an independent gate input and neither helps nor blocks bootstrap.
        #
        # Four conditions, all required:
        #   B_head == F_C            the file is exactly the frozen inventory
        #   F_base subset of F_C     the base tree carries no post-freeze debt
        #   F_head subset of B_head & F_base
        #                            the head neither introduces a violation nor
        #                            resurrects one the base tree repaired
        freeze_commit = _effective_attr("resolve_commit", resolve_commit)(
            root,
            _effective_attr("REVIEW_CONTRACT_FREEZE_COMMIT", REVIEW_CONTRACT_FREEZE_COMMIT),
            "review contract freeze commit",
        )
        freeze_findings = _review_findings(
            root,
            freeze_commit,
            tree_paths(root, freeze_commit),
        )
        if len(freeze_findings) != _effective_attr("REVIEW_CONTRACT_FROZEN_FINDING_COUNT", REVIEW_CONTRACT_FROZEN_FINDING_COUNT):
            raise RuntimeError(
                "review-contract freeze snapshot is incomplete: "
                f"{freeze_commit} yields {len(freeze_findings)} findings, "
                f"expected {_effective_attr('REVIEW_CONTRACT_FROZEN_FINDING_COUNT', REVIEW_CONTRACT_FROZEN_FINDING_COUNT)}"
            )

        for path, code in sorted(freeze_findings - baseline_head):
            violations.append(
                f"review baseline bootstrap: '{path}': {code} was left out "
                "of the baseline"
            )
        for path, code in sorted(baseline_head - freeze_findings):
            violations.append(
                f"review baseline bootstrap: '{path}': {code} is not in the "
                "frozen debt snapshot"
            )
        for path, code in sorted(findings_base - freeze_findings):
            violations.append(
                f"review baseline bootstrap: '{path}': {code} is a "
                "post-freeze violation on the base tree, not historical debt"
            )
        for path, code in sorted(
            findings_head - (baseline_head & findings_base)
        ):
            if (path, code) in baseline_head:
                reason = (
                    "is absent from the base tree; a repaired violation "
                    "cannot reappear"
                )
            else:
                reason = (
                    "appeared after the freeze commit and is not historical "
                    "debt"
                )
            violations.append(
                f"review baseline bootstrap: '{path}': {code} {reason}"
            )

        print(f"review_contract_baseline_version={_effective_attr('REVIEW_BASELINE_VERSION', REVIEW_BASELINE_VERSION)}")
        print(f"review_contract_base={merge_base}")
        print(f"review_contract_event_base={base_commit}")
        print(f"review_contract_head={head_commit}")
        print(f"review_contract_freeze={freeze_commit}")
        print(f"review_contract_bootstrap_entries={len(baseline_head)}")
        print(f"review_contract_freeze_findings={len(freeze_findings)}")
        print(f"review_contract_base_findings={len(findings_base)}")
        print(f"review_contract_head_findings={len(findings_head)}")
        print("review_contract_scan_complete=true")

        for message in violations:
            error(message)
        return violations

    if baseline_head is None:
        raise RuntimeError(
            f"'{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}' was deleted; a baseline may only "
            "shrink and must never be removed"
        )

    result = evaluate_review_ratchet(
        baseline_base,
        baseline_head,
        findings_base,
        findings_head,
    )
    _review_scan_summary(
        merge_base,
        base_commit,
        head_commit,
        baseline_base,
        findings_base,
        findings_head,
        result,
    )

    for path, code in sorted(result["baseline_growth"]):
        message = f"review baseline growth: '{path}': {code}"
        violations.append(message)
        error(message)

    for path, code in sorted(result["new_findings"]):
        message = f"review contract regression: '{path}': {code}"
        violations.append(message)
        error(message)

    try:
        validator_dir = Path(__file__).resolve().parent
        validator_hasher = hashlib.sha256()
        for validator_name in sorted((
            "check_repository_hygiene.py",
            "hygiene_path_admission.py",
            "hygiene_work_item_consistency.py",
            "hygiene_review_parser.py",
            "hygiene_review_ratchet.py",
        )):
            validator_path = validator_dir / validator_name
            validator_hasher.update(f"{validator_name}\0".encode("utf-8"))
            validator_hasher.update(validator_path.read_bytes())
        validator_sha256 = validator_hasher.hexdigest()
    except OSError as exc:
        raise RuntimeError(
            f"cannot hash review validator source: {exc}"
        ) from exc

    print(
        "Review contract "
        f"review_contract_enforced_by={_effective_attr('REVIEW_CONTRACT_ENFORCED_BY', REVIEW_CONTRACT_ENFORCED_BY)!r} "
        f"review_contract_head_sha={head_commit} "
        f"review_validator_sha256={validator_sha256} "
        f"review_contract_violation_count={len(violations)} "
        "baseline_source=base "
        "baseline_policy=base_inventory_intersect_base_findings"
    )

    return violations


def write_review_baseline(root, base_ref):
    """Create the review baseline once, from one explicit commit."""
    commit = _effective_attr('resolve_commit', resolve_commit)(root, base_ref, "bootstrap base ref")
    paths = tree_paths(root, commit)

    if _effective_attr("REVIEW_BASELINE_PATH", REVIEW_BASELINE_PATH) in paths:
        raise RuntimeError(
            f"'{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}' already exists at {commit}; bootstrap "
            "must not overwrite an existing baseline"
        )
    target = Path(root) / _effective_attr("REVIEW_BASELINE_PATH", REVIEW_BASELINE_PATH)
    if target.exists():
        raise RuntimeError(
            f"'{_effective_attr('REVIEW_BASELINE_PATH', REVIEW_BASELINE_PATH)}' already exists in the working tree; "
            "the baseline is created once"
        )

    findings = _review_findings(root, commit, paths)
    text = _serialize_review_baseline(findings)
    if _parse_review_baseline(text) != frozenset(findings):
        raise RuntimeError(
            "review baseline serialization did not round-trip; refusing to "
            "write it"
        )

    manifest_paths = [
        path for path in paths if _effective_attr("WORK_ITEM_MANIFEST_RE", WORK_ITEM_MANIFEST_RE).fullmatch(path)
    ]
    indebted = {path for path, _ in findings}

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))

    print(f"review_baseline_bootstrap_ref={commit}")
    print(f"review_baseline_manifest_count={len(manifest_paths)}")
    print(
        "review_baseline_compliant_count="
        f"{len(manifest_paths) - len(indebted)}"
    )
    print(f"review_baseline_debt_count={len(findings)}")
    print("review_baseline_serialization_verified=true")
    return 0
