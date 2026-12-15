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
#
# Version 2026-12-13.1:
# Admit only trusted-roots/approval-signers.json, the exact offline KMS
# signer registry consumed by check_approval_dsse.py and named by the APR
# preapproval contract. This does not admit sibling or nested trusted-root
# files and does not grant directory-wide JSON admission.
CHECK_VERSION = "2026-12-13.1"
DERUST_CUTOFF_COMMIT = "858b0ca823d97bb715ff71c214cf31b658b41359"

# Repository-root-relative paths, written with a leading slash.
PROHIBITED_PATHS = (
    "/_dm.txt",
)

# Fixed source-code allowlist. Do not infer this set from the base tree.
ALLOWED_SOURCE_SUFFIXES = frozenset({
    ".py",
    ".sh",
    ".bash",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".kts",
    ".rb",
    ".pl",
    ".sql",
    ".html",
    ".css",
    ".scss",
    # Windows-native tooling. The repository forbids WSL, so PowerShell is the
    # only scripting runtime available for the race harness.
    ".ps1",
})

ALLOWED_DOCUMENT_SUFFIXES = frozenset({
    ".md",
    ".rst",
    ".adoc",
})

# Exact configuration filenames. JSON is intentionally limited to named
# configuration files; arbitrary JSON data and snapshots are not admitted.
ALLOWED_CONFIG_PATHS = frozenset({
    ".editorconfig",
    ".gitattributes",
    ".github/dependabot.yml",
    ".github/zizmor.yml",
    ".gitignore",
    "Dockerfile",
    "Makefile",
    "scripts/ci/config/main-required-contexts.json",
    "package.json",
    "pyproject.toml",
    "pytest.ini",
    "setup.cfg",
    "tox.ini",
    "tsconfig.json",
})

# The AC4 legacy ratchet is data, but only these exact report paths are admitted.
# `work-item-manifest-ac4-baseline.json` is retained: it is the legacy
# grandfather baseline consumed by check_work_item_manifest_schema.py, which is
# a different gate with a different data contract from the review ratchet.
ALLOWED_DATA_PATHS = frozenset({
    "14-ai-development/reports/work-item-manifest-ac4-baseline.json",
    "14-ai-development/reports/steward-adoption-baseline.json",
    "14-ai-development/reports/work-item-legacy-cohort.json",
    "14-ai-development/reports/work-item-legacy-disposition.json",
    "14-ai-development/work-items/AID-2026-291/baseline.json",
    "scripts/ci/baselines/protection-fingerprint.json",
    # AID-2026-1350: admit only the two classification ledgers consumed by
    # test_scope_classification_ledgers.py. No directory-wide TXT allowance.
    "scripts/ci/ledgers/no-scope.txt",
    "scripts/ci/ledgers/unverifiable.txt",
    # AID-2026-382: the claim policy file. Exact path, not a scripts/**/*.yaml
    # allowance.
    "scripts/ci/aid-claims/schema.yaml",
    # AID-2026-477: the expiring required-context baseline consumed by
    # check_required_context_drift.py. Exact path, not a scripts/**/*.yaml
    # allowance.
    "scripts/ci/config/required-context-drift-baseline.yaml",
    # AID-2026-514: admit the base-health exemption data consumed only by
    # check_base_branch_health.py. Exact path; no directory-wide YAML allowance.
    "scripts/ci/config/base-health-allowlist.yaml",
    # AID-2027-1083: admit the V3 freeze SSOT index consumed by
    # scripts/check_v3_freeze_ssot.py. Exact path; no directory-wide YAML allowance.
    "13-engineering-decisions/v3-freeze-ssot-index.yaml",
})

# AID-2026-345: admit only the carrier data file required by this work item.
# This is deliberately an exact path, not a work-item-wide YAML allowance.
AID_293_CARRIER_DATA_PATH = (
    "14-ai-development/work-items/AID-2026-345/carrier-data.yaml"
)

# #262 AC6 (AID-2026-345): the claim carrier is data, and only this exact path
# is admitted. A directory pattern would admit any future YAML beside it, which
# is how an unreviewed data file becomes evidence.
CLAIM_CARRIER_DATA_PATH = (
    "reviews/architecture/claim-verification/claims.yaml"
)

REQUIREMENTS_FILE_RE = re.compile(r"requirements(?:-[A-Za-z0-9_.-]+)?\.txt\Z")
FULL_SHA_RE = re.compile(r"[0-9a-fA-F]{40}\Z")

# Work-item manifests are YAML, so no suffix rule can admit them without
# widening .yaml globally. This anchored path shape admits exactly the
# registry's own file and nothing else: one AID-YYYY-NNN directory level
# under work-items/, the literal name manifest.yaml, no nesting, no case
# variants.
#
# The ID segment is a four-digit year, a hyphen, and a three-digit sequence.
# It is not an arbitrary alnum run: AID-<anything> would admit spellings the
# registry cannot allocate, so a typo in a directory name would create a work
# item the index step then cannot resolve. The year is a shape, not a
# constant -- pinning it to one value would reject next year's first item,
# which is a rule nobody would remember to edit.
WORK_ITEM_MANIFEST_RE = re.compile(
    r"14-ai-development/work-items/AID-\d{4}-\d{3,4}/manifest\.yaml"
)

# The schema registry is the one file directly under work-items/ that is not a
# work-item directory. The path is exact: the exclusion list has to stay a
# single file a reviewer can read in one diff, not a directory of fragments
# that accumulate without anyone seeing the whole policy.
MANIFEST_SCHEMA_REGISTRY_RE = re.compile(
    r"14-ai-development/work-items/manifest-schema-registry\.yaml"
)

# AID-2026-251: the one normative Work Item manifest schema file.
WORK_ITEM_MANIFEST_SCHEMA_RE = re.compile(
    r"14-ai-development/work-items/work-item-manifest\.schema\.yaml"
)

# D7: one explicitly approved nested conformance dependency pin.
# Do not merge this into REQUIREMENTS_FILE_RE: that rule remains root-only.
CONFORMANCE_PROVIDER_REQUIREMENTS_RE = re.compile(
    r"08-bmcp-protocol/tests/conformance/provider_outcome/requirements\.txt"
)

# D17: the conformance harness has its own package manifest and lockfile.
# Keep both exact paths under the conformance directory; this is not a
# general nested package.json or package-lock.json admission rule.
CONFORMANCE_PACKAGE_FILES_RE = re.compile(
    r"08-bmcp-protocol/tests/conformance/package(?:-lock)?\.json"
)

# D19: source snapshots are admitted only directly inside an AID work-item
# directory. The filename must end in .source.txt; nested directories and
# other work-item ID families are not admitted.
AID_SOURCE_SNAPSHOT_RE = re.compile(
    r"14-ai-development/work-items/AID-[0-9]{4}-[0-9]{3,4}/[^/]+\.source\.txt"
)

# D20: only the reference-model .gitignore directly under an AID work item
# is admitted. No other nested .gitignore path is covered.
AID_REFERENCE_MODEL_GITIGNORE_RE = re.compile(
    r"14-ai-development/work-items/AID-[0-9]{4}-[0-9]{3,4}/reference-model/\.gitignore"
)

# A1: protocol schema files live directly under schemas/. One level only;
# schemas/<sub>/x.schema.json is not admitted.
#
# Version note: this rule set is 2026-11-24.5, not .4. #891 reached main first
# and took .4 for the work-item index membership check, which is a different
# policy change. Two different policies must not share a version string: the
# whole point of printing it in the log is that a reader can say which rules
# produced a given PASS, and a shared number makes that unanswerable.
PROTOCOL_SCHEMA_RE = re.compile(r"08-bmcp-protocol/schemas/[^/]+\.schema\.json")

# A2: conformance vectors are JSON anywhere below the conformance root, with
# one carve-out. package.json and package-lock.json belong to D17 only at the
# conformance root; the same names one level down stay refused. The negative
# lookahead is load-bearing -- dropping it turns this into conformance/**/*.json
# and silently admits the nested package files D17 deliberately excluded.
CONFORMANCE_VECTOR_RE = re.compile(
    r"08-bmcp-protocol/tests/conformance/(?:[^/]+/)*(?!package(?:-lock)?\.json\Z)[^/]+\.json"
)

# A5: governance-register evidence captures, flat under evidence/.
GOVERNANCE_EVIDENCE_RE = re.compile(
    r"14-ai-development/governance-register/evidence/[^/]+\.json"
)

# A8: two baselines with two shapes -- the root bilingual baseline and the
# per-check baselines directory. Both branches are exercised by tests.
BASELINE_FILE_RE = re.compile(
    r"(?:scripts/bilingual-baseline\.txt|scripts/ci/baselines/[^/]+\.txt)"
)

# B9-B12: four singleton governance files. Each is an exact path, not a
# pattern; a sibling with a different name must stay refused.
GOV_DOC_001_INHERITANCE_RE = re.compile(r"\.governance/GOV-DOC-001-inheritance\.json")

# The derived supersession index is admitted by exact path only.
# This is not a directory pattern: other JSON files under .governance
# remain refused until separately reviewed and explicitly admitted.
GOVERNANCE_SUPERSESSION_INDEX_RE = re.compile(
    r"\.governance/supersession-index\.json"
)

ARCHITECTURE_METADATA_SCHEMA_RE = re.compile(
    r"00-governance/architecture-document-metadata\.schema\.yaml"
)
DOCUMENT_SCOPE_REGISTRY_RE = re.compile(r"00-governance/document-scope-registry\.yaml")

# AID-2026-293: the canonical work-item registry record schema. One exact path,
# for the same reason as the two governance singletons above: JSON is admitted
# only at named configuration paths, and a sibling `.schema.json` in the same
# directory is a different document, not this one.
WORK_ITEM_REGISTRY_SCHEMA_RE = re.compile(
    r"00-governance/schemas/work-item-registry\.schema\.json"
)

# D21: the registry migration program's two non-Markdown artifacts. Each is an
# exact path, not a directory pattern: a second JSON under
# registry-adjudications/ or a second YAML under registry-migration/ must stay
# refused until a reviewer admits it deliberately.
REGISTRY_ADJUDICATION_SCHEMA_RE = re.compile(
    r"00-governance/registry-adjudications/schema\.json"
)
REGISTRY_MIGRATION_INVENTORY_RE = re.compile(
    r"00-governance/registry-migration/inventory\.yaml"
)

# AID-2026-293: fixture assets for the canonical work-item registry.
# Admit only direct fixture files with the explicitly supported suffixes.
# Do not admit arbitrary YAML or JSON elsewhere in the schema subtree.
WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE = re.compile(
    r"00-governance/schemas/fixtures/[^/]+\.(?:yaml|expected\.json)"
)
REMOTE_WORKER_INVENTORY_RE = re.compile(r"14-ai-development/remote-worker-inventory\.yaml")

# B13: Canonical approval records required by the approved-status provenance gate.
# The storage location is fixed by the schema enforced in
# check_approved_status_provenance.py: records must live directly under
# 09-security-governance/approval-records/.
# Filenames are constrained to the APR-YYYY-NNNN format, using [0-9]{4}
# explicitly rather than \d to admit only ASCII decimal digits.
# Admit only this narrow direct-file shape. This is not a directory-level
# relaxation and must not allow arbitrary YAML files into the repository.
APPROVAL_RECORD_ADMISSION_RE = re.compile(
    r"^09-security-governance/approval-records/APR-[0-9]{4}-[0-9]{4}\.yaml$"
)

# Exact trust-root registry consumed by the APR-v2 DSSE verifier. Do not
# generalize this to trusted-roots/**/*.json: the directory is security
# sensitive and each future trust-root artifact requires separate review.
TRUSTED_ROOT_SIGNERS_PATH = "trusted-roots/approval-signers.json"


def error(message):
    print(f"::error::{message}", file=sys.stderr)


def run_git(args, *, cwd=None):
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise RuntimeError(f"cannot execute git: {exc}") from exc

    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"git {' '.join(args)} failed"
            + (f": {detail}" if detail else "")
        )

    return result.stdout


def repository_root():
    output = run_git(["rev-parse", "--show-toplevel"])
    root = output.decode("utf-8", errors="strict").strip()
    if not root:
        raise RuntimeError("git returned an empty repository root")
    return root


def resolve_commit(root, sha, label):
    if not FULL_SHA_RE.fullmatch(sha):
        raise RuntimeError(
            f"{label} must be a full 40-character commit SHA"
        )

    resolved = run_git(
        ["-C", root, "rev-parse", "--verify", f"{sha}^{{commit}}"]
    ).decode("ascii").strip()

    if resolved.lower() != sha.lower():
        raise RuntimeError(
            f"{label} did not resolve to the supplied commit SHA"
        )

    return resolved


def tree_entries(root, commit):
    """Return committed UTF-8 paths and their Git tree modes.

    Keep the raw ls-tree records: --name-only discards the mode needed to
    distinguish regular files from symlinks and gitlinks in security-sensitive
    admission paths. Malformed records fail closed.
    """
    raw = run_git([
        "-C",
        root,
        "ls-tree",
        "-r",
        "-z",
        "--full-tree",
        commit,
    ])

    entries = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        metadata, separator, raw_path = record.partition(b"\t")
        fields = metadata.split(b" ")
        if not separator or len(fields) != 3:
            raise RuntimeError(
                "git ls-tree returned a malformed entry; "
                "cannot apply the admission policy safely"
            )
        raw_mode, raw_type, raw_object = fields
        if (
            not re.fullmatch(rb"[0-7]{6}", raw_mode)
            or raw_type not in {b"blob", b"commit"}
            or not re.fullmatch(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})", raw_object)
        ):
            raise RuntimeError(
                "git ls-tree returned invalid entry metadata; "
                "cannot apply the admission policy safely"
            )
        try:
            path = raw_path.decode("utf-8", errors="strict")
            mode = raw_mode.decode("ascii", errors="strict")
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                "tree contains a path or mode that is not valid UTF-8/ASCII; "
                "cannot apply the admission policy safely"
            ) from exc
        if path in entries:
            raise RuntimeError(
                f"git ls-tree returned duplicate path '{path}'; "
                "cannot apply the admission policy safely"
            )
        entries[path] = mode

    return entries


def tree_paths(root, commit):
    """Return UTF-8 repository-relative paths from a committed Git tree."""
    return set(tree_entries(root, commit))


def _is_trusted_roots_namespace_path(path):
    """Recognize trust-root path components across case, separator, and leading/trailing whitespace or dot aliases."""
    components = path.replace("\\", "/").split("/")
    return any(
        re.sub(r"^[\s.]+|[\s.]+$", "", component).casefold() == "trusted-roots"
        for component in components
    )


def is_allowed_new_path(path):
    """Apply the fixed, positive admission policy to one new tree path."""
    pure = PurePosixPath(path)
    name = pure.name
    suffix = pure.suffix.lower()

    # Fence every spelling of the trust-root namespace before generic suffix
    # rules. Only the exact canonical POSIX path may be introduced.
    if _is_trusted_roots_namespace_path(path):
        return path == TRUSTED_ROOT_SIGNERS_PATH

    if suffix in ALLOWED_DOCUMENT_SUFFIXES:
        return True

    if suffix in ALLOWED_SOURCE_SUFFIXES:
        return True

    if path in ALLOWED_CONFIG_PATHS:
        return True

    if path in ALLOWED_DATA_PATHS:
        return True

    if (
        pure.parent == PurePosixPath(".")
        and REQUIREMENTS_FILE_RE.fullmatch(name)
    ):
        return True

    if (
        path.startswith(".github/workflows/")
        and suffix in {".yml", ".yaml"}
    ):
        return True

    if (
        path.startswith(".github/actions/")
        and name in {"action.yml", "action.yaml"}
    ):
        return True

    if WORK_ITEM_MANIFEST_RE.fullmatch(path):
        return True

    if MANIFEST_SCHEMA_REGISTRY_RE.fullmatch(path):
        return True

    if WORK_ITEM_MANIFEST_SCHEMA_RE.fullmatch(path):
        return True

    if CONFORMANCE_PROVIDER_REQUIREMENTS_RE.fullmatch(path):
        return True

    if CONFORMANCE_PACKAGE_FILES_RE.fullmatch(path):
        return True

    if AID_SOURCE_SNAPSHOT_RE.fullmatch(path):
        return True

    if AID_REFERENCE_MODEL_GITIGNORE_RE.fullmatch(path):
        return True

    if PROTOCOL_SCHEMA_RE.fullmatch(path):
        return True

    if CONFORMANCE_VECTOR_RE.fullmatch(path):
        return True

    if GOVERNANCE_EVIDENCE_RE.fullmatch(path):
        return True

    if BASELINE_FILE_RE.fullmatch(path):
        return True

    if GOV_DOC_001_INHERITANCE_RE.fullmatch(path):
        return True

    if GOVERNANCE_SUPERSESSION_INDEX_RE.fullmatch(path):
        return True

    if ARCHITECTURE_METADATA_SCHEMA_RE.fullmatch(path):
        return True

    if DOCUMENT_SCOPE_REGISTRY_RE.fullmatch(path):
        return True

    if path == AID_293_CARRIER_DATA_PATH:
        return True

    if path == CLAIM_CARRIER_DATA_PATH:
        return True

    if WORK_ITEM_REGISTRY_SCHEMA_RE.fullmatch(path) or is_allowed_hygiene_schema_path(path):
        return True

    if REGISTRY_ADJUDICATION_SCHEMA_RE.fullmatch(path):
        return True

    if REGISTRY_MIGRATION_INVENTORY_RE.fullmatch(path):
        return True

    if WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE.fullmatch(path):
        return True

    if REMOTE_WORKER_INVENTORY_RE.fullmatch(path):
        return True

    if APPROVAL_RECORD_ADMISSION_RE.fullmatch(path):
        return True

    if path == TRUSTED_ROOT_SIGNERS_PATH:
        return True

    return False


# A root-level underscore or dot file is a working-copy artifact, not
# repository content: `_pr_body.md` and `_tmp_pr_create.py` reached main's
# review queue that way. The rule is root-scoped on purpose -- a leading
# underscore in a subdirectory is ordinary (a private module, an internal
# fixture), and widening this to the whole tree would refuse both.
ROOT_SCRATCH_PREFIXES = ("_", ".")


def is_root_scratch_path(path):
    """True for a new path directly at the repository root, _ or . prefixed."""
    pure = PurePosixPath(path)
    return (
        pure.parent == PurePosixPath(".")
        and pure.name.startswith(ROOT_SCRATCH_PREFIXES)
    )


def check_prohibited_head_paths(head_paths):
    violations = []
    for prohibited_path in PROHIBITED_PATHS:
        tree_path = prohibited_path.lstrip("/")
        if tree_path in head_paths:
            violations.append(prohibited_path)
    return violations


def check_new_paths(root, base_sha, head_sha):
    """Check new paths in head tree relative to the merge-base tree."""
    base = resolve_commit(root, base_sha, "base SHA")
    head = resolve_commit(root, head_sha, "head SHA")

    merge_base = run_git([
        "-C",
        root,
        "merge-base",
        base,
        head,
    ]).decode("ascii").strip()

    if not FULL_SHA_RE.fullmatch(merge_base):
        raise RuntimeError("git merge-base returned an invalid commit SHA")

    baseline_paths = tree_paths(root, merge_base)
    head_entries = tree_entries(root, head)
    head_paths = set(head_entries)
    new_paths = sorted(head_paths - baseline_paths)

    rejected = []
    for path, mode in sorted(head_entries.items()):
        if (
            _is_trusted_roots_namespace_path(path)
            and mode not in {"100644", "100755"}
        ):
            rejected.append((
                path,
                f"'{path}' has non-regular Git tree mode '{mode}' under "
                "trusted-roots/; expected 100644 or 100755",
            ))
    for path in new_paths:
        if is_root_scratch_path(path):
            rejected.append((
                path,
                f"'{path}' is a root-level underscore/dot file; "
                "scratch files do not belong at the repository root",
            ))
        elif not is_allowed_new_path(path):
            rejected.append((path, f"no allowlist rule for '{path}'"))

    print(
        "Repository new-file admission "
        f"version={CHECK_VERSION} "
        f"base={base} "
        f"head={head} "
        f"merge_base={merge_base}"
    )

    if rejected:
        for _, reason in rejected:
            error(f"new-file admission violation: {reason}")
        return 1

    print(
        "Repository new-file admission passed: "
        f"{len(new_paths)} new path(s) checked."
    )
    return 0



from ci.hygiene_work_items import (  # noqa: E402, F401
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
    check_index_membership,
    check_work_item_manifest_consistency,
    index_entry_directories,
    load_manifest_schema_registry,
    work_item_directories,
)
from ci.hygiene_review_parser import (  # noqa: E402, F401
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
    _extract_manifest_iso_date,
    _is_git_ancestor,
    _is_pre_derust_review_fallback_allowed,
    _parse_review_node,
    _review_node,
    _review_scalar,
    _review_violation_codes,
)
from ci.hygiene_review_contract import (  # noqa: E402, F401
    _parse_review_baseline,
    _read_review_baseline,
    _review_findings,
    _review_scan_summary,
    _serialize_review_baseline,
    check_review_contract,
    evaluate_review_ratchet,
    write_review_baseline,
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
