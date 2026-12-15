#!/usr/bin/env python3
"""Helper module split from check_repository_hygiene.py."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from traceability_helpers import (
    check_work_item_index_membership, manifest_identity_is_valid,
)


def _hygiene_mod():
    for name in ("check_repository_hygiene", "ci.check_repository_hygiene", "__main__"):
        mod = sys.modules.get(name)
        if mod is not None and hasattr(mod, "run_git"):
            return mod
    import ci.check_repository_hygiene as mod
    return mod


def run_git(args, *, cwd=None):
    return _hygiene_mod().run_git(args, cwd=cwd)


def error(message):
    return _hygiene_mod().error(message)


def tree_paths(root, commit):
    return _hygiene_mod().tree_paths(root, commit)


def resolve_commit(root, sha, label):
    return _hygiene_mod().resolve_commit(root, sha, label)

from ci.hygiene_work_items import (
    COMMENT_RE,
    FENCE_RE,
    LOCAL_LINK_RE,
    MANIFEST_SCHEMA_REGISTRY,
    WORK_ITEMS_DIR,
    _strip_yaml_scalar,
)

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


DERUST_CUTOFF_DATE = "2026-12-13"
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_MANIFEST_DATE_LINE_RE = re.compile(
    r"^date:\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s#]+))\s*(?:#.*)?$"
)


def _extract_manifest_iso_date(text):
    """Return the top-level manifest date only when it is a strict YYYY-MM-DD."""
    for line in text.splitlines():
        match = _MANIFEST_DATE_LINE_RE.fullmatch(line)
        if match:
            raw = next((g for g in match.groups() if g is not None), "")
            return raw if _ISO_DATE_RE.fullmatch(raw) else None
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
    if _is_git_ancestor(root, reviewed_head, _hygiene_mod().DERUST_CUTOFF_COMMIT, ancestor_cache):
        return True
    manifest_date = _extract_manifest_iso_date(text)
    return manifest_date is not None and manifest_date < DERUST_CUTOFF_DATE


