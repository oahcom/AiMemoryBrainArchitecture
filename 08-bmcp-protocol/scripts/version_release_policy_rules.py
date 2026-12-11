"""Schema constants and validation primitives for BMCP version release policy."""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable


POLICY_RELATIVE_PATH = Path("08-bmcp-protocol/version-release-policy.yaml")
SCHEMAS_RELATIVE_PATH = Path("08-bmcp-protocol/schemas")

ROOT_KEYS = {
    "policy_version",
    "policy_status",
    "format",
    "version_ordering",
    "artifact_identity",
    "default_artifact_status",
    "allowed_artifact_statuses",
    "allowed_lifecycle_states",
    "required_signatories",
    "signature_requirements",
    "decision_references",
    "phase1_baseline_declaration",
    "canonical_current_declaration",
    "supersession_records",
    "equivalence_required_families",
    "phase_scope",
    "families",
}
VERSION_ORDERING_KEYS = {
    "scheme",
    "comparison",
    "components",
    "allow_lexicographic_comparison",
    "require_ascending_registration",
    "require_contiguous_patch_series",
}
ARTIFACT_IDENTITY_KEYS = {
    "filename_pattern",
    "digest_algorithm",
    "digest_encoding",
    "digest_input",
    "schema_id_validation",
}
SIGNATURE_REQUIREMENT_KEYS = {
    "require_distinct_signer_records",
    "require_signer_identity",
    "require_signing_date",
    "require_signature_evidence_reference",
    "require_decision_evidence_reference",
    "require_record_signature",
    "cryptographic_verification",
    "verification_contract",
}
VERIFICATION_CONTRACT_KEYS = {
    "trust_root", "identity_binding", "key_versioning", "algorithm_policy",
    "revocation", "freshness", "anti_replay", "verification_service_unavailable",
    "indeterminate_result", "runtime_implementation_status",
}
DECISION_REFERENCE_KEYS = {
    "id",
    "ruling_name",
    "date",
    "applicable_scope",
    "basis",
    "evidence_anchor",
}
FAMILY_KEYS = {"family", "artifacts"}
ARTIFACT_KEYS = {
    "artifact_path",
    "version",
    "filename",
    "schema_id",
    "status",
    "lifecycle_state",
    "sha256",
    "frozen_at_utc",
    "decision_reference",
    "signers",
}
SIGNER_KEYS = {"role", "identity", "signed_on", "signature_ref"}
CANONICAL_KEYS = {
    "artifact",
    "status",
    "decision_reference",
    "signed_on",
    "evidence_refs",
    "signers",
}
PHASE1_BASELINE_KEYS = CANONICAL_KEYS
CANONICAL_CURRENT_KEYS = {
    "status",
    "artifact",
    "decision_reference",
}
CANONICAL_CURRENT_UNASSIGNED = "UNASSIGNED"
CANONICAL_CURRENT_DECLARED = "DECLARED"
CANONICAL_CURRENT_ALLOWED_STATUSES = frozenset({
    CANONICAL_CURRENT_UNASSIGNED,
    CANONICAL_CURRENT_DECLARED,
})
ALLOWED_LIFECYCLE_STATES = (
    "DRAFT",
    "CANDIDATE",
    "ACTIVE",
    "DEPRECATED",
    "RETIRED",
    "SUPERSEDED",
)
FROZEN_LIFECYCLE_STATES = frozenset({"ACTIVE", "DEPRECATED", "RETIRED", "SUPERSEDED"})
ALLOWED_CRYPTO_VERIFICATION_STATUSES = frozenset({"DIGEST_AND_ANCHOR_ENFORCED", "ENFORCED"})
ALLOWED_RUNTIME_IMPL_STATUSES = frozenset({"DEFERRED_TO_RUNTIME_REPO", "ENFORCED"})
POLICY_VERSION_REQUIRED = "1.1.0"
SUPERSESSION_KEYS = {
    "record_id",
    "artifact",
    "successor",
    "signed_on",
    "evidence_refs",
    "content_summary",
    "superseded_sha256",
    "successor_sha256",
    "record_signature",
    "signers",
    "compatibility_diff_ref",
    "migration_guide_ref",
    "conformance_vector_ref",
    "equivalence_evidence_refs",
}
PHASE_SCOPE_KEYS = {"phase_1", "phase_2_candidates"}
PHASE_1_KEYS = {
    "baseline_artifact",
    "decision_reference",
    "exclusive_decided_baseline",
}
PHASE_2_CANDIDATE_KEYS = {
    "feature_scope",
    "version_line",
    "status",
    "phase",
    "phase_1_blocking",
    "registered_schema_artifact",
    "decision_reference",
}

VERSION_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
FILENAME_RE = re.compile(
    r"^bmcp\.(?P<family>[a-z0-9-]+)-"
    r"(?P<version>(?:0|[1-9][0-9]*)\."
    r"(?:0|[1-9][0-9]*)\."
    r"(?:0|[1-9][0-9]*))"
    r"(?:-(?P<suffix>[a-z0-9-]+))?\.schema\.json$"
)
DECISION_REFERENCE_RE = re.compile(r"OWNER_RULING_(\d{8})#([1-9][0-9]*)")
SHA256_RE = re.compile(r"[0-9a-f]{64}")
UTC_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$"
)
REQUIRED_ROLES = {"H_OWNER", "ARCHITECTURE_OWNER"}

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_EXPLICIT_ANCHOR_RE = re.compile(
    r"""<a\s+[^>]*(?:id|name)\s*=\s*["']([^"']+)["']""", re.IGNORECASE
)
EXTERNAL_UNVERIFIED_PREFIX = "EXTERNAL_UNVERIFIED:"

HeadFileReader = Callable[[Path, str], str | None]


class DuplicateKeyError(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate policy key: {key}")
        result[key] = value
    return result


def _load_policy(path: Path) -> tuple[Any | None, list[str]]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, [f"cannot read policy file {path}: {exc}"]

    try:
        return json.loads(raw, object_pairs_hook=_reject_duplicate_keys), []
    except (json.JSONDecodeError, DuplicateKeyError) as exc:
        return None, [f"policy is not valid restricted JSON-compatible YAML: {exc}"]


def _is_object(value: Any) -> bool:
    return isinstance(value, dict)


def _check_keys(
    value: Any,
    required: set[str],
    allowed: set[str],
    where: str,
    errors: list[str],
) -> bool:
    if not _is_object(value):
        errors.append(f"{where} must be an object")
        return False

    missing = sorted(required - value.keys())
    unknown = sorted(value.keys() - allowed)
    for key in missing:
        errors.append(f"{where} is missing required key: {key}")
    for key in unknown:
        errors.append(f"{where} contains unknown key: {key}")
    return not missing and not unknown


def _valid_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is not None


def _valid_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    if UTC_TIMESTAMP_RE.fullmatch(value) is None:
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _parse_version(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str):
        return None
    match = VERSION_RE.fullmatch(value)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def _artifact_key(family: str, version: str) -> str:
    return f"{family}-{version}"


def _heading_slug(title: str) -> str:
    """GitHub heading slug: lowercase, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", title).strip().lower()
    kept = "".join(ch for ch in text if ch.isalnum() or ch in "-_ ")
    return kept.replace(" ", "-")


def _resolve_anchor(markdown: str, fragment: str) -> bool:
    for match in _EXPLICIT_ANCHOR_RE.finditer(markdown):
        if match.group(1) == fragment:
            return True
    for line in markdown.splitlines():
        heading = _HEADING_RE.match(line)
        if heading and _heading_slug(heading.group(2)) == fragment:
            return True
    return False


def _validate_repository_ref(
    root: Path,
    ref: Any,
    where: str,
    errors: list[str],
    warnings: list[str],
    *,
    require_fragment: bool,
    head_file_reader: HeadFileReader,
) -> bool:
    """A reference is either EXTERNAL_UNVERIFIED:<id> or path[#anchor] present in HEAD."""
    if not isinstance(ref, str) or not ref.strip():
        errors.append(f"{where} must be a non-empty evidence reference")
        return False
    ref = ref.strip()
    if ref.startswith(EXTERNAL_UNVERIFIED_PREFIX):
        external_id = ref[len(EXTERNAL_UNVERIFIED_PREFIX):].strip()
        if not external_id:
            errors.append(f"{where} has an empty external evidence identifier")
            return False
        warnings.append(f"{where} is EXTERNAL_UNVERIFIED: {external_id}")
        return True

    relative, _, fragment = ref.partition("#")
    ref_path = Path(relative)
    if not relative or ref_path.is_absolute() or ".." in ref_path.parts:
        errors.append(
            f"{where} must be a repository-relative path or EXTERNAL_UNVERIFIED:<id>"
        )
        return False
    if require_fragment and not fragment:
        errors.append(f"{where} must name a resolvable anchor (path#anchor)")
        return False

    markdown = head_file_reader(root, relative)
    if markdown is None:
        errors.append(f"{where} does not exist in HEAD: {relative}")
        return False
    if fragment and not _resolve_anchor(markdown, fragment):
        errors.append(f"{where} anchor does not resolve in HEAD: {relative}#{fragment}")
        return False
    return True


def _validate_signers(
    signers: Any,
    required_signatories: list[str],
    where: str,
    errors: list[str],
    root: Path,
    warnings: list[str],
    *,
    head_file_reader: HeadFileReader,
) -> bool:
    if not isinstance(signers, list):
        errors.append(f"{where}.signers must be an array")
        return False

    roles: list[str] = []
    identities: list[str] = []
    signature_refs: list[tuple[str, str]] = []
    valid = True

    for index, signer in enumerate(signers):
        location = f"{where}.signers[{index}]"
        # signed_on is checked below so a missing date receives the same
        # date-validation diagnostic as a malformed date.
        if not _check_keys(
            signer, {"role", "identity"}, SIGNER_KEYS, location, errors
        ):
            valid = False
            continue

        role = signer.get("role")
        identity = signer.get("identity")
        signed_on = signer.get("signed_on")
        signature_ref = signer.get("signature_ref")

        if not isinstance(role, str) or role not in required_signatories:
            errors.append(f"{location}.role is not a required signatory role")
            valid = False
        else:
            roles.append(role)

        if not isinstance(identity, str) or not identity.strip():
            errors.append(f"{location}.identity must be a non-empty string")
            valid = False
        else:
            identities.append(identity.strip())

        if not _valid_date(signed_on):
            errors.append(f"{location}.signed_on must be a valid YYYY-MM-DD date")
            valid = False

        if not isinstance(signature_ref, str) or not signature_ref.strip():
            errors.append(f"{location}.signature_ref must be a non-empty evidence reference")
            valid = False
            continue

        signature_ref = signature_ref.strip()

        if not _validate_repository_ref(
            root,
            signature_ref,
            f"{location}.signature_ref",
            errors,
            warnings,
            require_fragment=False,
            head_file_reader=head_file_reader,
        ):
            valid = False

        signature_refs.append(
            (
                signature_ref,
                identity.strip() if isinstance(identity, str) else "",
            )
        )

    ref_identities: dict[str, set[str]] = {}
    for signature_ref, identity in signature_refs:
        ref_identities.setdefault(signature_ref, set()).add(identity)

    duplicated_refs = sorted(
        ref for ref, ref_identity_set in ref_identities.items()
        if len(ref_identity_set) > 1
    )
    for signature_ref in duplicated_refs:
        errors.append(
            f"{where}.signers reuses signature_ref across different identities: "
            f"{signature_ref}"
        )
        valid = False

    if len(roles) != len(set(roles)):
        errors.append(f"{where}.signers contains duplicate signatory roles")
        valid = False

    if len(identities) != len(set(identities)):
        errors.append(f"{where}.signers reuses the same signer identity")
        valid = False

    non_empty_refs = [
        signer.get("signature_ref").strip()
        for signer in signers
        if isinstance(signer, dict)
        and isinstance(signer.get("signature_ref"), str)
        and signer.get("signature_ref").strip()
    ]

    if len(non_empty_refs) != len(set(non_empty_refs)):
        errors.append(
            f"{where}.signers reuses the same signature evidence reference"
        )
        valid = False

    missing_roles = sorted(set(required_signatories) - set(roles))
    if missing_roles:
        errors.append(
            f"{where}.signers does not cover required signatories: "
            + ", ".join(missing_roles)
        )
        valid = False

    if set(roles) != set(required_signatories):
        errors.append(
            f"{where}.signers roles must exactly match required_signatories"
        )
        valid = False

    return valid


def _validate_evidence_refs(value: Any, where: str, errors: list[str]) -> bool:
    if not isinstance(value, list) or not value:
        errors.append(f"{where} must be a non-empty evidence-reference array")
        return False
    valid = True
    for index, ref in enumerate(value):
        if not isinstance(ref, str) or not ref.strip():
            errors.append(f"{where}[{index}] must be a non-empty string")
            valid = False
    if valid and len(value) != len(set(value)):
        errors.append(f"{where} contains duplicate evidence references")
        valid = False
    return valid


def _next_contiguous_version(
    previous: tuple[int, int, int], current: tuple[int, int, int]
) -> bool:
    major, minor, patch = previous
    return current in {
        (major, minor, patch + 1),
        (major, minor + 1, 0),
        (major + 1, 0, 0),
    }
