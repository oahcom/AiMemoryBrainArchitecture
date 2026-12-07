#!/usr/bin/env python3
"""Check committed repository hygiene and PR new-file admission.

INDEX membership exempts identity-valid manifests only. Full manifest-schema
compliance is evaluated independently by the Work Item manifest schema check.
"""

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

import yaml
from yaml.nodes import MappingNode, ScalarNode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from traceability_helpers import manifest_identity_error, stage0_nested_scalars


# Version note: 2026-11-27.1 is not a rule change -- the allowlist below is
# unchanged -- but it is a contract change and it has to be distinguishable in
# a log. A run that omits --base/--head used to print the same "passed" line as
# a run that performed new-file admission; a reader cannot tell the two
# 2026-11-24.8 PASSes apart. From this version the unqualified run exits 2 with
# SKIPPED and the head-tree half must be requested with --head-tree-only, so a
# 2026-11-27.1 PASS with no "SKIPPED" in it means admission actually ran.
#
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
# 2026-12-03.2 admits two explicitly named RT evidence capture families
# directly under scripts/ci/rt-evidence/: numbered rt-NN-<slug>.log files
# and batch m09-rtNN-NN-run.log / m09-rtNN-NN-verdict.txt files.
# These are the repository's recurring RT execution capture artifacts.
# This is not a directory-wide LOG/TXT allowance: the anchored filename
# grammar, fixed directory, lowercase spelling, two-digit identifiers and
# fixed suffixes exclude arbitrary logs, text files, nested files and other
# extensions. Root-level gate-output.log remains refused.
#
# Version 2026-12-04.1:
# Added a narrowly scoped admission rule for canonical approval records
# under 09-security-governance/approval-records/.
# The rule admits only direct APR-YYYY-NNNN.yaml files and does not
# introduce a general YAML admission exception.
CHECK_VERSION = "2026-12-04.1"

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
    ".gitignore",
    "Cargo.toml",
    # RT-02 (#2182): the auditable NT-05 budget defaults brain-cli embeds with
    # include_str!. Exact path; a `.conf` suffix allowance would admit every
    # future configuration file.
    "crates/brain-cli/recall-limits.defaults.conf",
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

# RT evidence capture admission (2026-12-03.2).
#
# The RT execution workflow repeatedly produces two repository evidence
# families: individually numbered raw test logs and m09 batch capture pairs.
# These files are retained as reviewable execution records, not as RT gate
# verdict inputs. The RT registry continues to require its existing evidence
# contract; admission here does not make a gate Passed.
#
# Keep this grammar deliberately narrower than a directory-wide LOG/TXT
# allowance:
# - one exact directory level;
# - lowercase filenames only;
# - rt-NN-<slug>.log for individual captures;
# - m09-rtNN-NN-run.log or m09-rtNN-NN-verdict.txt for batch captures;
# - fixed two-digit RT identifiers and fixed extensions.
#
# The numeric batch range is intentionally not pinned to today's batches:
# future batches such as m09-rt21-27 use the same reviewed naming contract.
# Arbitrary logs, arbitrary TXT files, nested files and other extensions
# remain refused. In particular, root-level gate-output.log remains refused.
RT_EVIDENCE_CAPTURE_RE = re.compile(
    r"scripts/ci/rt-evidence/"
    r"(?:"
    r"rt-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*\.log"
    r"|"
    r"m09-rt[0-9]{2}-[0-9]{2}-(?:run\.log|verdict\.txt)"
    r")\Z"
)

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

# A4: each crate owns exactly one manifest at crates/<name>/Cargo.toml.
# Workspace members are flat, so no deeper Cargo.toml is admitted.
CRATE_MANIFEST_RE = re.compile(r"crates/[^/]+/Cargo\.toml")

# A4b: benchmark crates use a dedicated root. Admit only one manifest level
# below benchmarks/, matching the flat workspace crate-manifest convention.
# Deeper Cargo.toml files remain refused.
BENCHMARK_MANIFEST_RE = re.compile(r"benchmarks/[^/]+/Cargo\.toml")

# A5: governance-register evidence captures, flat under evidence/.
GOVERNANCE_EVIDENCE_RE = re.compile(
    r"14-ai-development/governance-register/evidence/[^/]+\.json"
)

# A6: each crate's VERIFICATION.txt sits beside its Cargo.toml, not deeper.
CRATE_VERIFICATION_RE = re.compile(r"crates/[^/]+/VERIFICATION\.txt")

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


def tree_paths(root, commit):
    """Return UTF-8 repository-relative paths from a committed Git tree."""
    raw = run_git([
        "-C",
        root,
        "ls-tree",
        "-r",
        "-z",
        "--full-tree",
        "--name-only",
        commit,
    ])

    paths = set()
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        try:
            paths.add(entry.decode("utf-8", errors="strict"))
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                "tree contains a path that is not valid UTF-8; "
                "cannot apply the admission policy safely"
            ) from exc

    return paths


def is_allowed_new_path(path):
    """Apply the fixed, positive admission policy to one new tree path."""
    pure = PurePosixPath(path)
    name = pure.name
    suffix = pure.suffix.lower()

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

    if CRATE_MANIFEST_RE.fullmatch(path):
        return True

    if BENCHMARK_MANIFEST_RE.fullmatch(path):
        return True

    if GOVERNANCE_EVIDENCE_RE.fullmatch(path):
        return True

    if CRATE_VERIFICATION_RE.fullmatch(path):
        return True

    if BASELINE_FILE_RE.fullmatch(path):
        return True

    if RT_EVIDENCE_CAPTURE_RE.fullmatch(path):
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

    if WORK_ITEM_REGISTRY_SCHEMA_RE.fullmatch(path):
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
    head_paths = tree_paths(root, head)
    new_paths = sorted(head_paths - baseline_paths)

    rejected = []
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


WORK_ITEMS_DIR = "14-ai-development/work-items"
WORK_ITEMS_INDEX = "14-ai-development/work-items/INDEX.md"
MANIFEST_SCHEMA_REGISTRY = (
    "14-ai-development/work-items/manifest-schema-registry.yaml"
)
SCHEMA_REGISTRY_VERSION = "1"
SCHEMA_REGISTRY_DISPOSITION = "EXCLUDED_FROM_MANIFEST_CONSISTENCY_GATE"
SCHEMA_REGISTRY_FIELDS = frozenset(
    {"path", "record_type", "disposition", "rationale"}
)
LOCAL_LINK_RE = re.compile(r"\]\(([^)#?\s]+)")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

def work_item_directories(head_paths):
    """Names of the directories directly under work-items/, from the tree."""
    names = set()
    for path in head_paths:
        if not path.startswith(WORK_ITEMS_DIR + "/"):
            continue
        name, sep, _ = path[len(WORK_ITEMS_DIR) + 1:].partition("/")
        if sep and name:
            names.add(name)
    return names

def index_entry_directories(text):
    """First path segment of every repository-relative link in a table row.

    Only a table row registers: a line whose first non-space character is `|`,
    after HTML comment spans are removed and outside a fenced code block. A
    link in prose, in an `<!-- -->` comment or in a fence is not a registry
    entry and registers nothing. Before this rule any link anywhere in the
    file counted, so a row commented out kept the check green while the row
    was gone from the table (#944).

    What this deliberately does NOT verify: that the row is in the work-item
    registry table, or that any cell in it says something true. A row in the
    file's other, unrelated table counts the same, and cell contents are not
    read at all. Two ceilings are accepted rather than handled: an `<!--` with
    no `-->` removes nothing, so the text after it is still read, and an
    unbalanced fence inverts the in-fence test for the rest of the file.
    """
    names = set()
    in_fence = False
    # A comment span is removed before lines are read, so a commented-out row
    # is not a row. Newlines inside the span are kept, so removing a comment
    # cannot splice the lines on either side into one.
    uncommented = COMMENT_RE.sub(
        lambda match: "\n" * match.group(0).count("\n"), text
    )
    for line in uncommented.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or not line.lstrip().startswith("|"):
            continue
        for target in LOCAL_LINK_RE.findall(line):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            name, sep, _ = target.partition("/")
            if sep and name not in {".", ".."}:
                names.add(name)
    return names


def _manifest_identity_is_valid(text, aid):
    """Return whether a committed manifest is identity-valid for INDEX exemption.

    This checks YAML shape and shared identity rules, not the complete manifest
    schema. Full schema compliance belongs to the independent Work Item
    manifest schema check and is not an INDEX membership prerequisite.
    """
    try:
        data = yaml.safe_load(text)
        root_node = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return False

    if not isinstance(data, dict) or not isinstance(root_node, MappingNode):
        return False

    identity_keys = {
        "work_item_id",
        "aid",
        "record_type",
        "registration_status",
        "date",
        "title",
    }
    fields = {}
    for key_node, value_node in root_node.value:
        if (
            not isinstance(key_node, ScalarNode)
            or key_node.value not in identity_keys
        ):
            continue
        key = key_node.value
        if key in fields or not isinstance(value_node, ScalarNode):
            return False
        value = data.get(key)
        if value is not None and not isinstance(value, str):
            return False
        fields[key] = value

    try:
        fields.update(stage0_nested_scalars(text.splitlines()))
    except ValueError:
        return False

    return manifest_identity_error(aid, fields) is None


def check_index_membership(root, commit, head_paths):
    """Validate the logical union of manifest-backed AIDs and legacy INDEX rows.

    #858 is the standing evidence that a hand-kept list drifts: the directory
    is the fact and the index is the claim about it. Both directions are
    checked, so a deleted row and a deleted directory each fail. The set of
    directories is read from the committed tree, like the denylist above, so a
    working-copy edit cannot launder a missing entry.

    A manifest exempts its AID directory from a physical INDEX row only when it
    is identity-valid under the shared identity policy. This is deliberately
    not full schema validation; the independent Work Item manifest schema
    check owns that requirement. Directories without identity-valid manifests
    remain legacy/non-manifest entries and still require INDEX rows.

    What this deliberately does NOT verify: membership only. It does not check
    that a row's Status/Review/Acceptance text agrees with the item's own
    manifest. That is a different relation and it is not cheap here: measured
    on main at b40463cd, a naive `status:`-prefixes-cell comparison fails on
    24 of 46 rows. Cells carry dated activity assertions (`PR OPEN`,
    `MERGED 2026-11-19T18:11:20Z`) while manifests carry lifecycle states
    (`VERIFIED`, `REMEDIATION_IN_PROGRESS`), and ten indexed items have no
    `manifest.yaml` at all -- a fix item's `authorization-manifest.yaml` is a
    different document. A gate that red on half the registry the day it landed
    would be switched off, so this one does not pretend to cover it.

    The separate manifest-consistency check verifies only internal lifecycle
    field combinations in work-item manifests. It does not compare INDEX.md
    Status cells with manifest lifecycle fields, and does not verify external
    PR or GitHub state.

    Both sides fail closed when absent (#1212). An empty side is not a satisfied
    relation, it is an unbound one: with no directories the summary printed
    `directories=0 linked=N` and reported every entry missing, and with no index
    it printed nothing at all and returned no violations. Either way, renaming
    `work-items/` or deleting a Canonical index silenced the check, and a
    silent pass is indistinguishable from a real one in the log. `RuntimeError`
    is this file's "cannot be determined" channel, so `main()` turns it into
    exit 2, the same answer the other checks give for a missing input.
    """
    directories = work_item_directories(head_paths)
    if not directories:
        raise RuntimeError(
            f"no work-item directories under '{WORK_ITEMS_DIR}'; the membership "
            "relation has no directory side to verify, so a renamed or deleted "
            "directory must not read as a pass"
        )

    if WORK_ITEMS_INDEX not in head_paths:
        raise RuntimeError(
            f"the work-item index '{WORK_ITEMS_INDEX}' is absent from the tree; "
            "the index side of the membership relation cannot be read, and its "
            "absence is not a pass"
        )

    try:
        text = run_git(
            ["-C", root, "show", f"{commit}:{WORK_ITEMS_INDEX}"]
        ).decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(
            f"'{WORK_ITEMS_INDEX}' is not valid UTF-8"
        ) from exc
    except RuntimeError as exc:
        raise RuntimeError(f"cannot read '{WORK_ITEMS_INDEX}': {exc}") from exc

    entries = index_entry_directories(text)
    manifest_paths = sorted(
        path
        for path in head_paths
        if path.startswith(WORK_ITEMS_DIR + "/AID-")
        and path.endswith("/manifest.yaml")
        and len(path.split("/")) == 4
    )
    manifests = set()
    if manifest_paths:
        try:
            archive_bytes = run_git([
                "-C", root, "archive", "--format=tar", commit,
                "--", *manifest_paths,
            ])
            with tarfile.open(
                fileobj=io.BytesIO(archive_bytes), mode="r:"
            ) as archive:
                for member in archive.getmembers():
                    parts = member.name.split("/")
                    if len(parts) != 4 or not member.isfile():
                        continue
                    source = archive.extractfile(member)
                    if source is None:
                        continue
                    try:
                        manifest_text = source.read().decode(
                            "utf-8", errors="strict"
                        )
                    except UnicodeDecodeError:
                        continue
                    aid = parts[2]
                    if _manifest_identity_is_valid(manifest_text, aid):
                        manifests.add(aid)
        except (tarfile.TarError, EOFError, OSError) as exc:
            raise RuntimeError(
                f"cannot parse Work Item manifest archive for '{commit}': {exc}"
            ) from exc
    required_rows = {
        name for name in directories
        if not (name.startswith("AID-") and name in manifests)
    }

    violations = [
        f"index membership violation: directory present, no manifest or index entry: "
        f"{WORK_ITEMS_DIR}/{name}"
        for name in sorted(required_rows - entries)
    ]
    violations += [
        f"index membership violation: index entry present, no directory: "
        f"{WORK_ITEMS_DIR}/{name}"
        for name in sorted(entries - directories)
    ]

    print(
        "Work-item logical registry "
        f"version={CHECK_VERSION} "
        f"directories={len(directories)} "
        f"manifest_backed={len(manifests)} "
        f"indexed={len(entries)} "
        f"rows_required={len(required_rows)} "
        "exemption_basis=identity-valid-only "
        "full_schema_validation=independent"
    )

    return violations

def _mapping_scalar(lines, key, indent):
    """Return a scalar only when key is a direct child at the exact indent."""
    pattern = re.compile(
        rf"^{{0}}{re.escape(key)}\s*:\s*(.*?)\s*$".format(" " * indent)
    )

    for line in lines:
        match = pattern.match(line)
        if match:
            return _strip_yaml_scalar(match.group(1))

    return None


def _strip_yaml_scalar(value):
    """Strip a simple YAML comment and matching scalar quotes."""
    value = value.strip()

    if not value:
        return None

    if value.startswith("'") and value.endswith("'") and len(value) >= 2:
        return value[1:-1]

    if value.startswith('"') and value.endswith('"') and len(value) >= 2:
        return value[1:-1]

    # Comments are only recognized when preceded by whitespace.
    value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
    return value or None


def _implementation_mapping(lines):
    """Return direct scalar children of the top-level implementation mapping."""
    implementation_indent = 0
    implementation_line = None

    for index, line in enumerate(lines):
        if re.match(r"^implementation\s*:\s*(?:#.*)?$", line):
            implementation_line = index
            break

    if implementation_line is None:
        return None

    block = []
    for line in lines[implementation_line + 1:]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))
        if indent <= implementation_indent:
            break

        block.append((indent, line))

    if not block:
        return {}

    # Direct children use the minimum indentation in this mapping.
    child_indent = min(indent for indent, _ in block)

    direct_lines = [
        line[child_indent:]
        for indent, line in block
        if indent == child_indent
    ]

    return {
        "status": _mapping_scalar(direct_lines, "status", 0),
        "pull_request": _mapping_scalar(direct_lines, "pull_request", 0),
        "merge_commit_sha": _mapping_scalar(
            direct_lines, "merge_commit_sha", 0
        ),
    }


def _top_level_manifest_scalar(lines, key):
    """Read a scalar from a top-level YAML mapping key only."""
    return _mapping_scalar(lines, key, 0)


def load_manifest_schema_registry(root, commit):
    """Return {path: record_type} of records explicitly excluded from the gate.

    Exact pairs only. A record_type on its own excludes nothing: otherwise a
    future manifest could opt out of the gate simply by declaring a type, and
    the registry would become a naming convention rather than a decision.
    Wildcards, directory-level exemptions and filename prefixes are not
    implemented, for the same reason.

    The registry is read from the same committed tree as the manifests, so a
    working-copy edit cannot widen the exclusion set.

    A missing or malformed registry is an error, not an empty registry. "No
    policy declared" and "policy unreadable" must not produce the same output:
    only one of them means the gate legitimately has nothing to exclude.
    """
    try:
        raw = run_git(
            ["-C", root, "show", f"{commit}:{MANIFEST_SCHEMA_REGISTRY}"]
        )
    except RuntimeError as exc:
        raise RuntimeError(
            f"cannot read '{MANIFEST_SCHEMA_REGISTRY}': {exc}"
        ) from exc

    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}' is not valid UTF-8"
        ) from exc

    version = None
    entries = []
    current = None
    in_records = False
    dash_indent = None

    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        where = f"'{MANIFEST_SCHEMA_REGISTRY}' line {lineno}"

        if not line[0].isspace():
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            current = None
            if key == "schema_registry_version":
                version = _strip_yaml_scalar(value)
                in_records = False
                continue
            if key == "excluded_records":
                if value:
                    raise RuntimeError(
                        f"{where}: 'excluded_records' must be a block "
                        "sequence, not an inline value"
                    )
                in_records = True
                continue
            raise RuntimeError(
                f"{where}: unexpected top-level key '{key}'"
            )

        if not in_records:
            raise RuntimeError(
                f"{where}: indented content outside 'excluded_records'"
            )

        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        if stripped.startswith("- "):
            dash_indent = indent
            current = {}
            entries.append(current)
            stripped = stripped[2:].strip()
            if not stripped:
                continue
        elif current is None or dash_indent is None or indent <= dash_indent:
            raise RuntimeError(
                f"{where}: entry field is not indented under a list item"
            )

        key, _, value = stripped.partition(":")
        key = key.strip()
        if key not in SCHEMA_REGISTRY_FIELDS:
            raise RuntimeError(f"{where}: unexpected entry field '{key}'")
        if key in current:
            raise RuntimeError(f"{where}: duplicate entry field '{key}'")
        current[key] = _strip_yaml_scalar(value)

    if version != SCHEMA_REGISTRY_VERSION:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}': schema_registry_version must be "
            f"'{SCHEMA_REGISTRY_VERSION}', found {version!r}"
        )

    if not in_records:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}': 'excluded_records' is missing"
        )

    exclusions = {}
    for entry in entries:
        path = entry.get("path")
        record_type = entry.get("record_type")
        disposition = entry.get("disposition")

        if not path or not record_type or not disposition:
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': every entry needs path, "
                "record_type and disposition"
            )

        if disposition != SCHEMA_REGISTRY_DISPOSITION:
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' has disposition "
                f"'{disposition}', which this gate does not implement"
            )

        if not WORK_ITEM_MANIFEST_RE.fullmatch(path):
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' is not a path this "
                "gate inspects, so excluding it would have no effect"
            )

        if path in exclusions:
            if exclusions[path] == record_type:
                raise RuntimeError(
                    f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' is registered "
                    "twice with the same record_type"
                )
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' is registered with "
                f"two different record_type values ('{exclusions[path]}' and "
                f"'{record_type}'); a record has one type"
            )

        exclusions[path] = record_type

    return exclusions


def check_work_item_manifest_consistency(root, commit, head_paths):
    """Check internal lifecycle consistency in committed work-item manifests.

    This is deliberately a static, repository-local check. It does not verify
    that a PR exists, that a SHA exists in Git, or that a SHA is reachable
    from a target branch.

    Reading is scoped, not global: the top-level `status` is taken only from
    an unindented key, and `status` / `pull_request` / `merge_commit_sha` are
    taken only from direct children of the top-level `implementation` mapping.
    A first-match-wins scan over the whole file would let a nested cell such
    as `status: "FROZEN"` impersonate the lifecycle status; two manifests in
    this repository have exactly that shape.

    Each manifest lands in exactly one of three buckets. `in_scope` items are
    checked. `excluded_by_record_type` items match a registered path and
    record_type pair exactly, and are a different record type living at a
    manifest path, not a manifest with missing fields. `unrecognized` items
    are neither, and are reported by path: not a pass, just not read.

    What this deliberately does NOT check, and why: a full SHA in
    `implementation.merge_commit_sha` is not by itself evidence that
    `implementation.status` must be MERGED. From the manifest alone the same
    pair of fields cannot distinguish an implementation merge from a merged
    registration or measurement package, and at least one work item records
    the latter under `implementation.merge_commit_sha` with an Owner-
    authorised revision entry behind it. Rejecting NOT_STARTED solely because
    a SHA is present would therefore reject a recorded fact, so that rule is
    withdrawn rather than narrowed. A replacement needs an independently
    established field contract, not a stronger guess.
    """
    manifest_paths = sorted(
        path for path in head_paths
        if WORK_ITEM_MANIFEST_RE.fullmatch(path)
    )

    exclusions = load_manifest_schema_registry(root, commit)

    stale = sorted(set(exclusions) - set(manifest_paths))
    if stale:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}' excludes "
            f"{len(stale)} path(s) absent from this commit: "
            + ", ".join(stale)
        )

    violations = []
    in_scope = 0
    excluded = 0
    unrecognized = []

    for path in manifest_paths:
        try:
            raw = run_git(["-C", root, "show", f"{commit}:{path}"])
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                f"'{path}' is not valid UTF-8"
            ) from exc
        except RuntimeError as exc:
            raise RuntimeError(
                f"cannot read '{path}': {exc}"
            ) from exc

        lines = text.splitlines()

        record_type = _top_level_manifest_scalar(lines, "record_type")
        registered = exclusions.get(path)
        if registered is not None and registered == record_type:
            excluded += 1
            continue

        top_status = _top_level_manifest_scalar(lines, "status")
        implementation = _implementation_mapping(lines) or {}
        implementation_status = implementation.get("status")
        implementation_pull_request = implementation.get("pull_request")
        implementation_merge_commit_sha = implementation.get(
            "merge_commit_sha"
        )

        if top_status is None and implementation_status is None:
            unrecognized.append(path)
            continue

        in_scope += 1

        # R20-01: either PR_OPEN lifecycle field requires a positive,
        # unquoted YAML integer in implementation.pull_request.
        if (
            top_status == "PR_OPEN"
            or implementation_status == "PR_OPEN"
        ):
            if (
                implementation_pull_request is None
                or not re.fullmatch(
                    r"[1-9][0-9]*", implementation_pull_request
                )
            ):
                violations.append(
                    "manifest consistency violation: "
                    f"'{path}': PR_OPEN requires pull_request to be "
                    "a positive integer"
                )

        # R20-02: NOT_MERGED cannot coexist with a lifecycle state that
        # asserts implementation has already merged or been verified.
        if implementation_merge_commit_sha == "NOT_MERGED":
            if (
                top_status in {"MERGED", "VERIFIED"}
                or implementation_status == "MERGED"
            ):
                violations.append(
                    "manifest consistency violation: "
                    f"'{path}': merge_commit_sha is NOT_MERGED while "
                    "the lifecycle status asserts merged implementation"
                )

        # R20-03 is withdrawn, not narrowed. See the docstring: a full SHA
        # in implementation.merge_commit_sha does not prove that
        # implementation.status must be MERGED, and this check must not
        # reject NOT_STARTED on the strength of that field alone.

    if len(manifest_paths) != in_scope + excluded + len(unrecognized):
        raise RuntimeError(
            "manifest consistency accounting is broken: "
            f"{len(manifest_paths)} manifests but "
            f"in_scope={in_scope} excluded={excluded} "
            f"unrecognized={len(unrecognized)}"
        )

    print(
        "Work-item manifest consistency "
        f"version={CHECK_VERSION} "
        f"manifests={len(manifest_paths)} "
        f"in_scope={in_scope} "
        f"excluded_by_record_type={excluded} "
        f"unrecognized={len(unrecognized)} "
        f"violations={len(violations)}"
    )

    for path in unrecognized:
        print(
            "Work-item manifest consistency unrecognized shape: "
            f"{path}",
            file=sys.stderr,
        )

    return violations


REVIEW_BASELINE_PATH = "scripts/ci/baselines/review-contract.txt"
REVIEW_BASELINE_VERSION = 1
# The AC4 manifest-schema grandfather report
# (`14-ai-development/reports/work-item-manifest-ac4-baseline.json`) is an
# independent schema-gate input. It is not a review-contract baseline, is not
# parsed by the review-contract ratchet, and its presence or absence does not
# determine review-contract bootstrap mode. The two files share a word and
# nothing else: a name does not decide a file's duty, its consumers and their
# data contract do.
REVIEW_CONTRACT_ENFORCED_BY = "Repository hygiene (hard gate)"
# The debt boundary is a moment, not a moving branch. Bootstrap compares the
# inventory with the findings of this immutable snapshot; a violation that
# lands on main afterwards is a regression, not newly discovered history.
# The snapshot is scanned with this checker's nine-key taxonomy, and the
# recorded size is the drift sentinel: any taxonomy change that alters the
# frozen count stops bootstrap as INCOMPLETE instead of silently redefining
# history. Neither the count nor the baseline is ever updated automatically.
REVIEW_CONTRACT_FREEZE_COMMIT = (
    "9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5"
)
REVIEW_CONTRACT_FROZEN_FINDING_COUNT = 1137
REVIEW_CONTRACT_FIELDS = frozenset({
    "required",
    "status",
    "implementation_identity",
    "reviewer_identity",
    "evidence_refs",
    "blocker_reason",
    "exception_ref",
    "reviewed_base_sha",
    "reviewed_head_sha",
})
REVIEW_CONTRACT_STATUSES = frozenset({
    "NOT_REQUIRED",
    "PENDING",
    "BLOCKED",
    "PASSED",
})
REVIEW_SHA_RE = re.compile(r"[0-9a-f]{40}\Z")
REVIEW_INVALID = object()

# An absent identity is a statement, and each field owns exactly one statement.
# `NOT_RECORDED` is not a statement the contract recognises: it says "we do not
# know whether anyone was assigned", which is neither "nobody was assigned" nor
# "the identity is unobtainable". Tolerating it let a `PASSED` review name a
# reviewer the gate had never been told about, so it is rejected outright
# rather than promoted to a fourth state.
REVIEW_IDENTITY_SENTINELS = {
    "reviewer_identity": "NOT_ASSIGNED",
    "implementation_identity": "NOT_AVAILABLE",
}
REVIEW_RETIRED_IDENTITY_LITERALS = frozenset({"NOT_RECORDED"})
# At PASSED both identities must be real; every sentinel and the invalid
# marker are equally disqualified there.
REVIEW_INVALID_IDENTITIES = frozenset({
    "NOT_AVAILABLE",
    "NOT_ASSIGNED",
    "NOT_RECORDED",
})
# External evidence is allowed only as a link to this repository's own PR,
# issue or commit. Anything else is prose wearing a URL, or a foreign source
# the gate cannot verify.
REVIEW_EVIDENCE_URL_RE = re.compile(
    r"https://github\.com/oahcom/AiMemoryBrainArchitecture/"
    r"(?:pull|issues|commit)/[A-Za-z0-9._-]+"
    r"(?:#issuecomment-[0-9]+)?\Z"
)
# `git cat-file --batch-check` prints this token instead of an object type when
# the object does not exist.
REVIEW_MISSING_OBJECT = "missing"

# The violation-code taxonomy is part of the baseline identity protocol. A code
# is a stable name: renaming one silently re-admits debt, so a semantic change
# needs a version migration, and a code that did not exist before is a new
# violation that no recorded baseline can cover.
REVIEW_VIOLATION_CODES = frozenset({
    "REVIEW_NODE_MISSING",
    "REVIEW_NODE_NOT_MAPPING",
    "REVIEW_STRUCTURE_INVALID",
    "REVIEW_FIELD_UNKNOWN",
    "REVIEW_FIELD_DUPLICATE",
    "REVIEW_REQUIRED_INVALID",
    "REVIEW_STATUS_INVALID",
    "REVIEW_EVIDENCE_REFS_INVALID",
    "REVIEW_IDENTITY_INVALID",
    "REVIEW_SHA_INVALID",
    "REVIEW_STATE_INVARIANT",
}) | frozenset(
    f"REVIEW_FIELD_MISSING_{field.upper()}"
    for field in REVIEW_CONTRACT_FIELDS
)

# The baseline is a machine input, not a document: one fixed header, one
# identity per line, nothing else. Every line is `<manifest-path>\t<code>`.
REVIEW_BASELINE_HEADER = (
    "# Review Contract Baseline v1",
    "# Generated by: scripts/ci/check_repository_hygiene.py "
    "--write-review-baseline --bootstrap-review-baseline --base-ref REF",
    "# Ratchet rule: baseline may only shrink; "
    "grandfathered violations are not accepted.",
    "# Gate input: base-tree baseline intersect base-tree findings.",
    "# Identity: <manifest-path><TAB><violation-code>",
    "# Encoding: UTF-8; line endings: LF; final newline required.",
)


def _review_scalar(raw, *, allow_empty=False):
    """Parse one deliberately small YAML scalar subset; reject other shapes."""
    value = raw.strip()
    if not value:
        return None if allow_empty else REVIEW_INVALID

    # Recognize comments only outside quotes. In YAML, a plain-scalar '#'
    # starts a comment only when separated from the preceding text.
    quote = None
    index = 0
    while index < len(value):
        char = value[index]

        if quote == "'":
            if char == "'":
                if index + 1 < len(value) and value[index + 1] == "'":
                    index += 2
                    continue
                quote = None
            index += 1
            continue

        if quote == '"':
            if char == "\\":
                if index + 1 >= len(value):
                    return REVIEW_INVALID
                index += 2
                continue
            if char == '"':
                quote = None
            index += 1
            continue

        if index == 0 and char == "'":
            quote = "'"
            index += 1
            continue

        if index == 0 and char == '"':
            quote = '"'
            index += 1
            continue

        if char == "#" and (
            index == 0 or value[index - 1].isspace()
        ):
            value = value[:index].rstrip()
            break

        index += 1

    if quote is not None:
        return REVIEW_INVALID

    if not value:
        return None if allow_empty else REVIEW_INVALID

    if value == "[]":
        return []

    if value in {"null", "Null", "NULL", "~"}:
        return None
    if value in {"true", "True", "TRUE"}:
        return True
    if value in {"false", "False", "FALSE"}:
        return False

    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            return REVIEW_INVALID

        decoded = []
        index = 1
        end = len(value) - 1

        while index < end:
            char = value[index]
            if char == "'":
                if index + 1 >= end or value[index + 1] != "'":
                    return REVIEW_INVALID
                decoded.append("'")
                index += 2
                continue
            decoded.append(char)
            index += 1

        return "".join(decoded)

    if value.startswith('"'):
        if len(value) < 2 or not value.endswith('"'):
            return REVIEW_INVALID

        # This contract supports only the two escapes needed to represent
        # a quote or backslash. Reject other JSON/YAML escape forms rather
        # than silently broadening the accepted scalar language.
        index = 1
        end = len(value) - 1
        while index < end:
            char = value[index]

            if char == "\\":
                if index + 1 >= end or value[index + 1] not in {'"', "\\"}:
                    return REVIEW_INVALID
                index += 2
                continue

            if char == '"':
                return REVIEW_INVALID

            index += 1

        try:
            decoded = json.loads(value)
        except (TypeError, ValueError):
            return REVIEW_INVALID

        return decoded if isinstance(decoded, str) else REVIEW_INVALID

    if value.startswith(("[", "{", "|", ">", "&", "*", "!")):
        return REVIEW_INVALID

    if re.fullmatch(r"[-+]?[0-9]+(?:\.[0-9]+)?", value):
        return REVIEW_INVALID

    return value

def _review_node(text):
    """Return `(violation codes, parsed values)` for one manifest's review node."""
    if text.startswith("\ufeff"):
        text = text[1:]

    lines = text.splitlines()

    # A malformed separator such as `review:PENDING` still declares the node,
    # so it cannot be read as absent.
    review_lines = [
        index for index, line in enumerate(lines)
        if re.match(r"^review[ \t]*:", line)
    ]
    if not review_lines:
        return frozenset({"REVIEW_NODE_MISSING"}), {}
    if len(review_lines) > 1:
        return frozenset({"REVIEW_NODE_NOT_MAPPING"}), {}

    start = review_lines[0]
    first = re.fullmatch(r"review:(?: +(.*))?", lines[start])
    if first is None:
        return frozenset({"REVIEW_NODE_NOT_MAPPING"}), {}

    first_value = _review_scalar(first.group(1) or "", allow_empty=True)
    if first_value is REVIEW_INVALID or first_value is not None:
        return frozenset({"REVIEW_NODE_NOT_MAPPING"}), {}

    block = []
    for line in lines[start + 1:]:
        if "\t" in line:
            return frozenset({"REVIEW_STRUCTURE_INVALID"}), {}
        if not line.strip() or line.lstrip().startswith("#"):
            block.append(line)
            continue
        if len(line) == len(line.lstrip(" ")):
            break
        block.append(line)

    meaningful = [
        line for line in block
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not meaningful:
        return frozenset({"REVIEW_STRUCTURE_INVALID"}), {}

    codes = set()
    values = {}
    evidence = False
    evidence_block_sequence = False
    evidence_item_count = 0

    for line in meaningful:
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.lstrip(" ")

        if indent == 2:
            match = re.fullmatch(
                r"([A-Za-z_][A-Za-z0-9_]*):(?: +(.*))?",
                stripped,
            )
            if match is None:
                codes.add("REVIEW_STRUCTURE_INVALID")
                evidence = False
                continue

            key = match.group(1)
            raw_value = match.group(2) or ""
            evidence = False

            if key not in REVIEW_CONTRACT_FIELDS:
                codes.add("REVIEW_FIELD_UNKNOWN")
                continue
            if key in values:
                codes.add("REVIEW_FIELD_DUPLICATE")
                continue

            if key == "evidence_refs":
                parsed = _review_scalar(raw_value, allow_empty=True)
                if parsed is REVIEW_INVALID or parsed not in ([], None):
                    codes.add("REVIEW_EVIDENCE_REFS_INVALID")
                    values[key] = REVIEW_INVALID
                    continue
                if parsed == []:
                    values[key] = []
                    continue
                raw_evidence_value = raw_value.strip()
                if raw_evidence_value and not raw_evidence_value.startswith("#"):
                    codes.add("REVIEW_EVIDENCE_REFS_INVALID")
                    values[key] = REVIEW_INVALID
                    continue
                values[key] = []
                evidence = True
                evidence_block_sequence = True
                continue

            if key in {
                "blocker_reason",
                "exception_ref",
                "reviewed_base_sha",
                "reviewed_head_sha",
            }:
                parsed = _review_scalar(raw_value, allow_empty=True)
                if parsed is REVIEW_INVALID:
                    codes.add(
                        "REVIEW_SHA_INVALID"
                        if key.endswith("_sha")
                        else "REVIEW_STATE_INVARIANT"
                    )
                    values[key] = REVIEW_INVALID
                    continue
                values[key] = parsed
                continue

            parsed = _review_scalar(raw_value)
            if parsed is REVIEW_INVALID:
                if key == "status":
                    codes.add("REVIEW_STATUS_INVALID")
                elif key == "required":
                    codes.add("REVIEW_REQUIRED_INVALID")
                else:
                    codes.add("REVIEW_IDENTITY_INVALID")
                values[key] = REVIEW_INVALID
                continue
            values[key] = parsed
            continue

        if indent == 4 and evidence and stripped.startswith("- "):
            item = _review_scalar(stripped[2:])
            if not isinstance(item, str) or not item:
                codes.add("REVIEW_EVIDENCE_REFS_INVALID")
                continue
            values["evidence_refs"].append(item)
            evidence_item_count += 1
            continue

        codes.add("REVIEW_STRUCTURE_INVALID")
        evidence = False

    if evidence_block_sequence and evidence_item_count == 0:
        # An empty block sequence is YAML null, not an empty list. `[]` is the
        # only accepted spelling of "no evidence".
        codes.add("REVIEW_EVIDENCE_REFS_INVALID")
        values["evidence_refs"] = REVIEW_INVALID

    for field in REVIEW_CONTRACT_FIELDS:
        if field not in values:
            codes.add(f"REVIEW_FIELD_MISSING_{field.upper()}")

    required = values.get("required")
    status = values.get("status")
    implementation = values.get("implementation_identity")
    reviewer = values.get("reviewer_identity")
    evidence_refs = values.get("evidence_refs")
    blocker_reason = values.get("blocker_reason")
    exception_ref = values.get("exception_ref")
    reviewed_base = values.get("reviewed_base_sha")
    reviewed_head = values.get("reviewed_head_sha")

    if "required" in values and not isinstance(required, bool):
        codes.add("REVIEW_REQUIRED_INVALID")
        required = REVIEW_INVALID
    if "status" in values and (
        not isinstance(status, str) or status not in REVIEW_CONTRACT_STATUSES
    ):
        codes.add("REVIEW_STATUS_INVALID")
        status = REVIEW_INVALID

    for key, value in (
        ("implementation_identity", implementation),
        ("reviewer_identity", reviewer),
    ):
        if key in values and (not isinstance(value, str) or not value):
            codes.add("REVIEW_IDENTITY_INVALID")
            values[key] = REVIEW_INVALID
    implementation = values.get("implementation_identity")
    reviewer = values.get("reviewer_identity")

    # An identity field accepts a real identity string or its own sentinel and
    # nothing else. The retired literal and the other field's sentinel are both
    # "an absent identity wearing a name" and are rejected here, in every
    # status, so the same manifest cannot pass one status and fail another
    # purely because the gate stopped reading the field.
    for key, own_sentinel in REVIEW_IDENTITY_SENTINELS.items():
        value = values.get(key)
        if not isinstance(value, str):
            continue
        if value in REVIEW_RETIRED_IDENTITY_LITERALS:
            codes.add("REVIEW_IDENTITY_INVALID")
        elif (
            value in REVIEW_IDENTITY_SENTINELS.values()
            and value != own_sentinel
        ):
            codes.add("REVIEW_IDENTITY_INVALID")

    if "evidence_refs" in values and not isinstance(evidence_refs, list):
        codes.add("REVIEW_EVIDENCE_REFS_INVALID")
        evidence_refs = REVIEW_INVALID
    if isinstance(evidence_refs, list) and any(
        not isinstance(item, str) or not item for item in evidence_refs
    ):
        codes.add("REVIEW_EVIDENCE_REFS_INVALID")
        evidence_refs = REVIEW_INVALID

    for key in ("blocker_reason", "exception_ref"):
        value = values.get(key)
        if key in values and value is not None and (
            not isinstance(value, str) or not value
        ):
            codes.add("REVIEW_STATE_INVARIANT")
            values[key] = REVIEW_INVALID
    blocker_reason = values.get("blocker_reason")
    exception_ref = values.get("exception_ref")

    for key in ("reviewed_base_sha", "reviewed_head_sha"):
        value = values.get(key)
        if key in values and value is not None and (
            not isinstance(value, str)
            or REVIEW_SHA_RE.fullmatch(value) is None
        ):
            codes.add("REVIEW_SHA_INVALID")
            values[key] = REVIEW_INVALID
    reviewed_base = values.get("reviewed_base_sha")
    reviewed_head = values.get("reviewed_head_sha")

    # State invariants are only judged when the fields they depend on are
    # readable; a missing field is already its own code and must not be
    # reported twice under a second name.
    if isinstance(status, str) and isinstance(required, bool):
        if status == "NOT_REQUIRED":
            if required is not False:
                codes.add("REVIEW_STATE_INVARIANT")
        elif required is not True:
            codes.add("REVIEW_STATE_INVARIANT")
        elif status == "BLOCKED":
            if not (
                isinstance(blocker_reason, str)
                and blocker_reason
                and isinstance(exception_ref, str)
                and exception_ref
            ):
                codes.add("REVIEW_STATE_INVARIANT")
        elif status == "PASSED":
            if (
                implementation in (REVIEW_INVALID, None)
                or reviewer in (REVIEW_INVALID, None)
                or (
                    isinstance(implementation, str)
                    and implementation in REVIEW_INVALID_IDENTITIES
                )
                or (
                    isinstance(reviewer, str)
                    and reviewer in REVIEW_INVALID_IDENTITIES
                )
                or implementation == reviewer
                or evidence_refs is REVIEW_INVALID
                or not evidence_refs
                or not isinstance(reviewed_base, str)
                or not isinstance(reviewed_head, str)
            ):
                codes.add("REVIEW_STATE_INVARIANT")

    return frozenset(codes), values


def _review_violation_codes(text):
    """Return the violation codes one manifest's `review:` node carries.

    Codes, not prose: each code is one baseline identity, so the ratchet can
    tell "the same debt" from "debt that changed shape". A manifest may carry
    several codes at once and the same code is reported once. The nine-key
    mapping is the only compliant form -- the bare scalar `review: PENDING`
    that used to be accepted is `REVIEW_NODE_NOT_MAPPING`.
    """
    return _review_node(text)[0]


def _parse_review_node(text):
    """True only when the manifest carries no review-contract violation."""
    return not _review_violation_codes(text)


def _review_findings(root, commit, paths):
    """Return finding identities, not prose, for one committed tree.

    All manifest blobs are read in one cat-file batch. The input is derived
    only from committed tree paths; no working-tree content is consulted.
    """
    manifest_paths = sorted(
        path for path in paths
        if WORK_ITEM_MANIFEST_RE.fullmatch(path)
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
                    if REVIEW_EVIDENCE_URL_RE.fullmatch(ref) is None:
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
            if line.rstrip().endswith(f" {REVIEW_MISSING_OBJECT}"):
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
    header_length = len(REVIEW_BASELINE_HEADER)
    if len(lines) < header_length:
        raise RuntimeError(
            "review contract baseline is missing its fixed header"
        )
    if tuple(lines[:header_length]) != REVIEW_BASELINE_HEADER:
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
        if code not in REVIEW_VIOLATION_CODES:
            raise RuntimeError(
                f"review contract baseline line {number} names an unknown "
                f"violation code '{code}'"
            )
        if WORK_ITEM_MANIFEST_RE.fullmatch(path) is None:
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
    lines = list(REVIEW_BASELINE_HEADER)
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
    if REVIEW_BASELINE_PATH not in paths:
        return None
    try:
        raw = run_git([
            "-C",
            root,
            "show",
            f"{commit}:{REVIEW_BASELINE_PATH}",
        ])
    except RuntimeError as exc:
        raise RuntimeError(
            f"cannot read '{REVIEW_BASELINE_PATH}': {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' is not valid UTF-8"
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
    print(f"review_contract_baseline_version={REVIEW_BASELINE_VERSION}")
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
    merge_base = run_git([
        "-C",
        root,
        "merge-base",
        base_commit,
        head_commit,
    ]).decode("ascii").strip()

    if not FULL_SHA_RE.fullmatch(merge_base):
        raise RuntimeError("git merge-base returned an invalid commit SHA")

    base_paths = tree_paths(root, merge_base)

    baseline_base = _read_review_baseline(root, merge_base, base_paths)
    baseline_head = _read_review_baseline(root, head_commit, head_paths)

    findings_base = _review_findings(root, merge_base, base_paths)
    findings_head = _review_findings(root, head_commit, head_paths)

    if baseline_base is None and baseline_head is None:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' is absent from both the base tree and "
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
        freeze_commit = resolve_commit(
            root,
            REVIEW_CONTRACT_FREEZE_COMMIT,
            "review contract freeze commit",
        )
        freeze_findings = _review_findings(
            root,
            freeze_commit,
            tree_paths(root, freeze_commit),
        )
        if len(freeze_findings) != REVIEW_CONTRACT_FROZEN_FINDING_COUNT:
            raise RuntimeError(
                "review-contract freeze snapshot is incomplete: "
                f"{freeze_commit} yields {len(freeze_findings)} findings, "
                f"expected {REVIEW_CONTRACT_FROZEN_FINDING_COUNT}"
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

        print(f"review_contract_baseline_version={REVIEW_BASELINE_VERSION}")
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
            f"'{REVIEW_BASELINE_PATH}' was deleted; a baseline may only "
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
        with open(__file__, "rb") as checker_file:
            validator_sha256 = hashlib.sha256(
                checker_file.read()
            ).hexdigest()
    except OSError as exc:
        raise RuntimeError(
            f"cannot hash review validator source: {exc}"
        ) from exc

    print(
        "Review contract "
        f"review_contract_enforced_by={REVIEW_CONTRACT_ENFORCED_BY!r} "
        f"review_contract_head_sha={head_commit} "
        f"review_validator_sha256={validator_sha256} "
        f"review_contract_violation_count={len(violations)} "
        "baseline_source=base "
        "baseline_policy=base_inventory_intersect_base_findings"
    )

    return violations


def write_review_baseline(root, base_ref):
    """Create the review baseline once, from one explicit commit."""
    commit = resolve_commit(root, base_ref, "bootstrap base ref")
    paths = tree_paths(root, commit)

    if REVIEW_BASELINE_PATH in paths:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' already exists at {commit}; bootstrap "
            "must not overwrite an existing baseline"
        )
    target = Path(root) / REVIEW_BASELINE_PATH
    if target.exists():
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' already exists in the working tree; "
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
        path for path in paths if WORK_ITEM_MANIFEST_RE.fullmatch(path)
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
