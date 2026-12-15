"""Review contract parser and schema validation for repository hygiene."""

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
except ImportError:
    from hygiene_path_admission import (_effective_attr, CHECK_VERSION, PROHIBITED_PATHS, ALLOWED_SOURCE_SUFFIXES, ALLOWED_DOCUMENT_SUFFIXES, ALLOWED_CONFIG_PATHS, ALLOWED_DATA_PATHS, AID_293_CARRIER_DATA_PATH, CLAIM_CARRIER_DATA_PATH, REQUIREMENTS_FILE_RE, FULL_SHA_RE, WORK_ITEM_MANIFEST_RE, MANIFEST_SCHEMA_REGISTRY_RE, WORK_ITEM_MANIFEST_SCHEMA_RE, CONFORMANCE_PROVIDER_REQUIREMENTS_RE, CONFORMANCE_PACKAGE_FILES_RE, AID_SOURCE_SNAPSHOT_RE, AID_REFERENCE_MODEL_GITIGNORE_RE, PROTOCOL_SCHEMA_RE, CONFORMANCE_VECTOR_RE, GOVERNANCE_EVIDENCE_RE, BASELINE_FILE_RE, GOV_DOC_001_INHERITANCE_RE, GOVERNANCE_SUPERSESSION_INDEX_RE, ARCHITECTURE_METADATA_SCHEMA_RE, DOCUMENT_SCOPE_REGISTRY_RE, WORK_ITEM_REGISTRY_SCHEMA_RE, REGISTRY_ADJUDICATION_SCHEMA_RE, REGISTRY_MIGRATION_INVENTORY_RE, WORK_ITEM_REGISTRY_SCHEMA_ASSET_RE, REMOTE_WORKER_INVENTORY_RE, APPROVAL_RECORD_ADMISSION_RE, error, run_git, repository_root, resolve_commit, tree_paths, is_allowed_new_path, ROOT_SCRATCH_PREFIXES, is_root_scratch_path, check_prohibited_head_paths, check_new_paths)
    from hygiene_work_item_consistency import (WORK_ITEMS_DIR, WORK_ITEMS_INDEX, MANIFEST_SCHEMA_REGISTRY, SCHEMA_REGISTRY_VERSION, SCHEMA_REGISTRY_DISPOSITION, SCHEMA_REGISTRY_FIELDS, LOCAL_LINK_RE, FENCE_RE, COMMENT_RE, work_item_directories, index_entry_directories, _manifest_identity_is_valid, check_index_membership, _mapping_scalar, _strip_yaml_scalar, _implementation_mapping, _top_level_manifest_scalar, load_manifest_schema_registry, check_work_item_manifest_consistency)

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
        return None if allow_empty else _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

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
                    return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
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
        return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

    if not value:
        return None if allow_empty else _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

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
            return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

        decoded = []
        index = 1
        end = len(value) - 1

        while index < end:
            char = value[index]
            if char == "'":
                if index + 1 >= end or value[index + 1] != "'":
                    return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
                decoded.append("'")
                index += 2
                continue
            decoded.append(char)
            index += 1

        return "".join(decoded)

    if value.startswith('"'):
        if len(value) < 2 or not value.endswith('"'):
            return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

        # This contract supports only the two escapes needed to represent
        # a quote or backslash. Reject other JSON/YAML escape forms rather
        # than silently broadening the accepted scalar language.
        index = 1
        end = len(value) - 1
        while index < end:
            char = value[index]

            if char == "\\":
                if index + 1 >= end or value[index + 1] not in {'"', "\\"}:
                    return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
                index += 2
                continue

            if char == '"':
                return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

            index += 1

        try:
            decoded = json.loads(value)
        except (TypeError, ValueError):
            return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

        return decoded if isinstance(decoded, str) else _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

    if value.startswith(("[", "{", "|", ">", "&", "*", "!")):
        return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

    if re.fullmatch(r"[-+]?[0-9]+(?:\.[0-9]+)?", value):
        return _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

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
    if first_value is _effective_attr("REVIEW_INVALID", REVIEW_INVALID) or first_value is not None:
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

            if key not in _effective_attr("REVIEW_CONTRACT_FIELDS", REVIEW_CONTRACT_FIELDS):
                codes.add("REVIEW_FIELD_UNKNOWN")
                continue
            if key in values:
                codes.add("REVIEW_FIELD_DUPLICATE")
                continue

            if key == "evidence_refs":
                parsed = _review_scalar(raw_value, allow_empty=True)
                if parsed is _effective_attr("REVIEW_INVALID", REVIEW_INVALID) or parsed not in ([], None):
                    codes.add("REVIEW_EVIDENCE_REFS_INVALID")
                    values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
                    continue
                if parsed == []:
                    values[key] = []
                    continue
                raw_evidence_value = raw_value.strip()
                if raw_evidence_value and not raw_evidence_value.startswith("#"):
                    codes.add("REVIEW_EVIDENCE_REFS_INVALID")
                    values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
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
                if parsed is _effective_attr("REVIEW_INVALID", REVIEW_INVALID):
                    codes.add(
                        "REVIEW_SHA_INVALID"
                        if key.endswith("_sha")
                        else "REVIEW_STATE_INVARIANT"
                    )
                    values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
                    continue
                values[key] = parsed
                continue

            parsed = _review_scalar(raw_value)
            if parsed is _effective_attr("REVIEW_INVALID", REVIEW_INVALID):
                if key == "status":
                    codes.add("REVIEW_STATUS_INVALID")
                elif key == "required":
                    codes.add("REVIEW_REQUIRED_INVALID")
                else:
                    codes.add("REVIEW_IDENTITY_INVALID")
                values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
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
        values["evidence_refs"] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

    for field in _effective_attr("REVIEW_CONTRACT_FIELDS", REVIEW_CONTRACT_FIELDS):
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
        required = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
    if "status" in values and (
        not isinstance(status, str) or status not in _effective_attr("REVIEW_CONTRACT_STATUSES", REVIEW_CONTRACT_STATUSES)
    ):
        codes.add("REVIEW_STATUS_INVALID")
        status = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

    for key, value in (
        ("implementation_identity", implementation),
        ("reviewer_identity", reviewer),
    ):
        if key in values and (not isinstance(value, str) or not value):
            codes.add("REVIEW_IDENTITY_INVALID")
            values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
    implementation = values.get("implementation_identity")
    reviewer = values.get("reviewer_identity")

    # An identity field accepts a real identity string or its own sentinel and
    # nothing else. The retired literal and the other field's sentinel are both
    # "an absent identity wearing a name" and are rejected here, in every
    # status, so the same manifest cannot pass one status and fail another
    # purely because the gate stopped reading the field.
    for key, own_sentinel in _effective_attr("REVIEW_IDENTITY_SENTINELS", REVIEW_IDENTITY_SENTINELS).items():
        value = values.get(key)
        if not isinstance(value, str):
            continue
        if value in _effective_attr("REVIEW_RETIRED_IDENTITY_LITERALS", REVIEW_RETIRED_IDENTITY_LITERALS):
            codes.add("REVIEW_IDENTITY_INVALID")
        elif (
            value in _effective_attr("REVIEW_IDENTITY_SENTINELS", REVIEW_IDENTITY_SENTINELS).values()
            and value != own_sentinel
        ):
            codes.add("REVIEW_IDENTITY_INVALID")

    if "evidence_refs" in values and not isinstance(evidence_refs, list):
        codes.add("REVIEW_EVIDENCE_REFS_INVALID")
        evidence_refs = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
    if isinstance(evidence_refs, list) and any(
        not isinstance(item, str) or not item for item in evidence_refs
    ):
        codes.add("REVIEW_EVIDENCE_REFS_INVALID")
        evidence_refs = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)

    for key in ("blocker_reason", "exception_ref"):
        value = values.get(key)
        if key in values and value is not None and (
            not isinstance(value, str) or not value
        ):
            codes.add("REVIEW_STATE_INVARIANT")
            values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
    blocker_reason = values.get("blocker_reason")
    exception_ref = values.get("exception_ref")

    for key in ("reviewed_base_sha", "reviewed_head_sha"):
        value = values.get(key)
        if key in values and value is not None and (
            not isinstance(value, str)
            or _effective_attr("REVIEW_SHA_RE", REVIEW_SHA_RE).fullmatch(value) is None
        ):
            codes.add("REVIEW_SHA_INVALID")
            values[key] = _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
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
                implementation in (_effective_attr("REVIEW_INVALID", REVIEW_INVALID), None)
                or reviewer in (_effective_attr("REVIEW_INVALID", REVIEW_INVALID), None)
                or (
                    isinstance(implementation, str)
                    and implementation in _effective_attr("REVIEW_INVALID_IDENTITIES", REVIEW_INVALID_IDENTITIES)
                )
                or (
                    isinstance(reviewer, str)
                    and reviewer in _effective_attr("REVIEW_INVALID_IDENTITIES", REVIEW_INVALID_IDENTITIES)
                )
                or implementation == reviewer
                or evidence_refs is _effective_attr("REVIEW_INVALID", REVIEW_INVALID)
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
