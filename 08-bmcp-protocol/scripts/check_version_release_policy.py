from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any


POLICY_RELATIVE_PATH = Path("08-bmcp-protocol/version-release-policy.yaml")
SCHEMAS_RELATIVE_PATH = Path("08-bmcp-protocol/schemas")

ROOT_KEYS = {
    "policy_version",
    "policy_status",
    "decision_state",
    "format",
    "version_ordering",
    "artifact_identity",
    "default_artifact_status",
    "allowed_artifact_statuses",
    "required_signatories",
    "signature_requirements",
    "decision_references",
    "canonical_declaration",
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
}
DECISION_REFERENCE_KEYS = {
    "id",
    "ruling_name",
    "date",
    "applicable_scope",
    "basis",
}
FAMILY_KEYS = {"family", "artifacts"}
ARTIFACT_KEYS = {
    "version",
    "filename",
    "schema_id",
    "status",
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
DECISION_STATE_DECIDED = "DECIDED"
DECISION_STATE_WITHDRAWN = "WITHDRAWN"
WITHDRAWAL_REASON_UNVERIFIABLE_APPROVAL_EVIDENCE = "UNVERIFIABLE_APPROVAL_EVIDENCE"
WITHDRAWAL_EXTERNAL_PREFIX = "EXTERNAL_UNVERIFIED:"
WITHDRAWAL_KEYS = {
    "artifact",
    "withdrawn_on",
    "reason_code",
    "reason",
    "prior_decision_reference",
    "withdrawal_evidence_ref",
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
REQUIRED_ROLES = {"H_OWNER", "ARCHITECTURE_OWNER"}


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


def _path_exists_in_head(root: Path, relative: str) -> bool | None:
    """True/False when git answers, None when git itself is unavailable."""
    try:
        result = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", "HEAD", "--", relative],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return bool(result.stdout.strip())


def _validate_withdrawal_anchor(
    root: Path, ref: Any, errors: list[str], warnings: list[str]
) -> None:
    where = "withdrawal_record.withdrawal_evidence_ref"
    if not isinstance(ref, str) or not ref.strip():
        errors.append(f"{where} must be a non-empty string")
        return
    if ref.startswith(WITHDRAWAL_EXTERNAL_PREFIX):
        external_id = ref[len(WITHDRAWAL_EXTERNAL_PREFIX):].strip()
        if not external_id:
            errors.append(f"{where} has an empty external evidence identifier")
        else:
            warnings.append(f"{where} is EXTERNAL_UNVERIFIED: {external_id}")
        return
    ref_path = Path(ref)
    if ref_path.is_absolute() or ".." in ref_path.parts:
        errors.append(
            f"{where} must be a repository-relative path or EXTERNAL_UNVERIFIED:<id>"
        )
        return
    if ref_path.suffix != ".md":
        errors.append(f"{where} must point at a repository markdown record")
        return
    exists = _path_exists_in_head(root, ref)
    if exists is None:
        errors.append(f"{where} cannot be verified in git")
    elif not exists:
        errors.append(f"{where} does not exist in HEAD: {ref}")


def _parse_version(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str):
        return None
    match = VERSION_RE.fullmatch(value)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def _artifact_key(family: str, version: str) -> str:
    return f"{family}-{version}"


def _validate_signers(
    signers: Any,
    required_signatories: list[str],
    where: str,
    errors: list[str],
    root: Path,
    warnings: list[str],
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

        if signature_ref.startswith("EXTERNAL_UNVERIFIED:"):
            external_id = signature_ref[len("EXTERNAL_UNVERIFIED:"):].strip()
            if not external_id:
                errors.append(
                    f"{location}.signature_ref has an empty external evidence identifier"
                )
                valid = False
            else:
                warnings.append(
                    f"{location}.signature_ref is EXTERNAL_UNVERIFIED: {external_id}"
                )
        else:
            ref_path = Path(signature_ref)
            if (
                ref_path.is_absolute()
                or ".." in ref_path.parts
                or not signature_ref
            ):
                errors.append(
                    f"{location}.signature_ref must be a repository-relative path "
                    "or EXTERNAL_UNVERIFIED:<id>"
                )
                valid = False
            else:
                try:
                    result = subprocess.run(
                        [
                            "git",
                            "ls-tree",
                            "-r",
                            "--name-only",
                            "HEAD",
                            "--",
                            signature_ref,
                        ],
                        cwd=root,
                        capture_output=True,
                        text=True,
                        timeout=10,
                        check=False,
                    )
                except (OSError, subprocess.TimeoutExpired) as exc:
                    errors.append(
                        f"{location}.signature_ref cannot be verified in git: "
                        f"{type(exc).__name__}"
                    )
                    valid = False
                else:
                    if not result.stdout.strip():
                        errors.append(
                            f"{location}.signature_ref does not exist in HEAD: "
                            f"{signature_ref}"
                        )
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


def audit_repository(root: Path) -> dict[str, Any]:
    """Audit policy registrations against schemas/ without consulting the index."""
    root = Path(root)
    errors: list[str] = []
    warnings: list[str] = []
    policy_path = root / POLICY_RELATIVE_PATH
    schemas_dir = root / SCHEMAS_RELATIVE_PATH

    policy, load_errors = _load_policy(policy_path)
    errors.extend(load_errors)
    if load_errors:
        return {
            "errors": errors,
            "warnings": warnings,
            "families": 0,
            "artifacts": 0,
            "decided": 0,
            "canonical": "<none>",
            "supersession_records": 0,
            "phase_2_candidates": 0,
        }

    if not _check_keys(
        policy, ROOT_KEYS, ROOT_KEYS | {"withdrawal_record"}, "policy", errors
    ):
        return {
            "errors": errors,
            "warnings": warnings,
            "families": 0,
            "artifacts": 0,
            "decided": 0,
            "canonical": "<none>",
            "supersession_records": 0,
            "phase_2_candidates": 0,
        }

    decision_state = policy.get("decision_state")
    withdrawn = decision_state == DECISION_STATE_WITHDRAWN
    if decision_state not in {DECISION_STATE_DECIDED, DECISION_STATE_WITHDRAWN}:
        errors.append("decision_state must be DECIDED or WITHDRAWN")

    withdrawal: dict[str, Any] | None = None
    if withdrawn:
        withdrawal_candidate = policy.get("withdrawal_record")
        if _check_keys(
            withdrawal_candidate,
            WITHDRAWAL_KEYS,
            WITHDRAWAL_KEYS,
            "withdrawal_record",
            errors,
        ):
            withdrawal = withdrawal_candidate
            if (
                not isinstance(withdrawal.get("artifact"), str)
                or not withdrawal["artifact"].strip()
            ):
                errors.append("withdrawal_record.artifact must be a non-empty string")
            if not _valid_date(withdrawal.get("withdrawn_on")):
                errors.append(
                    "withdrawal_record.withdrawn_on must be a valid YYYY-MM-DD date"
                )
            if (
                withdrawal.get("reason_code")
                != WITHDRAWAL_REASON_UNVERIFIABLE_APPROVAL_EVIDENCE
            ):
                errors.append(
                    "withdrawal_record.reason_code must be "
                    "UNVERIFIABLE_APPROVAL_EVIDENCE"
                )
            if (
                not isinstance(withdrawal.get("reason"), str)
                or not withdrawal["reason"].strip()
            ):
                errors.append("withdrawal_record.reason must be a non-empty string")
            prior_ref = withdrawal.get("prior_decision_reference")
            if not isinstance(prior_ref, str) or not DECISION_REFERENCE_RE.fullmatch(
                prior_ref
            ):
                errors.append(
                    "withdrawal_record.prior_decision_reference has invalid format"
                )
            _validate_withdrawal_anchor(
                root, withdrawal.get("withdrawal_evidence_ref"), errors, warnings
            )

    if policy.get("format") != "restricted-json-compatible-yaml":
        errors.append("policy.format must be restricted-json-compatible-yaml")

    ordering = policy.get("version_ordering")
    if _check_keys(
        ordering, VERSION_ORDERING_KEYS, VERSION_ORDERING_KEYS,
        "version_ordering", errors
    ):
        expected_ordering = {
            "scheme": "semver-major-minor-patch",
            "comparison": "numeric-tuple",
            "components": ["major", "minor", "patch"],
            "allow_lexicographic_comparison": False,
            "require_ascending_registration": True,
            "require_contiguous_patch_series": True,
        }
        if ordering != expected_ordering:
            errors.append("version_ordering does not match the required numeric contiguous SemVer policy")

    identity = policy.get("artifact_identity")
    if _check_keys(
        identity, ARTIFACT_IDENTITY_KEYS, ARTIFACT_IDENTITY_KEYS,
        "artifact_identity", errors
    ):
        if (
            identity.get("digest_algorithm") != "sha256"
            or identity.get("digest_encoding") != "lowercase-hex"
            or identity.get("digest_input") != "exact-artifact-file-bytes"
            or identity.get("schema_id_validation") != "exact-registered-value"
        ):
            errors.append("artifact_identity contains unsupported digest or schema-id settings")

    allowed_statuses = policy.get("allowed_artifact_statuses")
    if (
        not isinstance(allowed_statuses, list)
        or not allowed_statuses
        or any(not isinstance(item, str) for item in allowed_statuses)
        or len(allowed_statuses) != len(set(allowed_statuses))
    ):
        errors.append("allowed_artifact_statuses must be a unique non-empty string array")
        allowed_statuses = []

    required_signatories = policy.get("required_signatories")
    if (
        not isinstance(required_signatories, list)
        or set(required_signatories) != REQUIRED_ROLES
        or len(required_signatories) != len(REQUIRED_ROLES)
    ):
        errors.append("required_signatories must contain H_OWNER and ARCHITECTURE_OWNER exactly")
        required_signatories = sorted(REQUIRED_ROLES)

    signature_requirements = policy.get("signature_requirements")
    if _check_keys(
        signature_requirements,
        SIGNATURE_REQUIREMENT_KEYS,
        SIGNATURE_REQUIREMENT_KEYS,
        "signature_requirements",
        errors,
    ):
        required_true = {
            "require_distinct_signer_records",
            "require_signer_identity",
            "require_signing_date",
            "require_signature_evidence_reference",
            "require_decision_evidence_reference",
            "require_record_signature",
        }
        for key in required_true:
            if signature_requirements.get(key) is not True:
                errors.append(f"signature_requirements.{key} must be true")
        if signature_requirements.get("cryptographic_verification") != "NOT_IMPLEMENTED":
            errors.append("signature_requirements.cryptographic_verification must be NOT_IMPLEMENTED")

    # External ruling files may live outside the repository. Their symbolic IDs,
    # not filesystem paths, are the auditable policy references.
    decision_registry: dict[str, dict[str, Any]] = {}
    decision_refs = policy.get("decision_references")
    if not isinstance(decision_refs, list):
        errors.append("decision_references must be an array")
        decision_refs = []
    for index, record in enumerate(decision_refs):
        where = f"decision_references[{index}]"
        if not _check_keys(record, DECISION_REFERENCE_KEYS, DECISION_REFERENCE_KEYS, where, errors):
            continue
        ref_id = record.get("id")
        match = DECISION_REFERENCE_RE.fullmatch(ref_id) if isinstance(ref_id, str) else None
        if not match:
            errors.append(f"{where}.id has invalid OWNER_RULING_YYYYMMDD#n format")
        elif not _valid_date(record.get("date")) or record.get("date") != (
            f"{match.group(1)[:4]}-{match.group(1)[4:6]}-{match.group(1)[6:]}"
        ):
            errors.append(f"{where}.date does not match its decision reference date")
        for field in ("ruling_name", "applicable_scope", "basis"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{where}.{field} must be a non-empty string")
        if isinstance(ref_id, str):
            if ref_id in decision_registry:
                errors.append(f"duplicate decision reference registration: {ref_id}")
            decision_registry[ref_id] = record

    families = policy.get("families")
    if not isinstance(families, list):
        errors.append("families must be an array")
        families = []

    registered: dict[str, dict[str, Any]] = {}
    registered_filenames: set[str] = set()
    family_names: set[str] = set()
    decided_count = 0

    for family_index, family_record in enumerate(families):
        where = f"families[{family_index}]"
        if not _check_keys(family_record, FAMILY_KEYS, FAMILY_KEYS, where, errors):
            continue
        family = family_record.get("family")
        artifacts = family_record.get("artifacts")
        if not isinstance(family, str) or not family.startswith("bmcp.") or not re.fullmatch(
            r"bmcp\.[a-z0-9-]+", family
        ):
            errors.append(f"{where}.family is invalid")
            continue
        if family in family_names:
            errors.append(f"duplicate family registration: {family}")
        family_names.add(family)

        if not isinstance(artifacts, list) or not artifacts:
            errors.append(f"{where}.artifacts must be a non-empty array")
            continue

        parsed_versions: list[tuple[int, int, int]] = []
        seen_versions: set[str] = set()

        for artifact_index, artifact in enumerate(artifacts):
            artifact_where = f"{where}.artifacts[{artifact_index}]"
            # status is validated below rather than treated as a structural key:
            # this keeps an otherwise identifiable artifact registered for the
            # disk inventory comparison even when its status is absent.
            if not _check_keys(
                artifact, {"version", "filename", "schema_id"},
                ARTIFACT_KEYS, artifact_where, errors
            ):
                continue

            version = artifact.get("version")
            filename = artifact.get("filename")
            schema_id = artifact.get("schema_id")
            status = artifact.get("status")

            parsed = _parse_version(version)
            if parsed is None:
                errors.append(f"{artifact_where}.version is not valid numeric SemVer")
                continue
            parsed_versions.append(parsed)

            if version in seen_versions:
                errors.append(f"duplicate version {version} in family {family}")
            seen_versions.add(version)

            if not isinstance(filename, str) or not filename:
                errors.append(f"{artifact_where}.filename must be a non-empty string")
                continue
            if filename in registered_filenames:
                errors.append(f"duplicate registered filename: {filename}")
            registered_filenames.add(filename)

            filename_match = FILENAME_RE.fullmatch(filename)
            if not filename_match:
                errors.append(f"{artifact_where}.filename does not match the BMCP schema filename pattern")
            elif (
                filename_match.group("family") != family.removeprefix("bmcp.")
                or filename_match.group("version") != version
            ):
                errors.append(f"{artifact_where}.filename family/version does not match its registration")

            if not isinstance(schema_id, str) or not schema_id.strip():
                errors.append(f"{artifact_where}.schema_id must be a non-empty string")

            if status not in allowed_statuses:
                errors.append(
                    f"{artifact_where}.status is missing or not in allowed_artifact_statuses"
                )
            elif status == "DECIDED":
                decided_count += 1
                decision_reference = artifact.get("decision_reference")
                if (
                    not isinstance(decision_reference, str)
                    or not DECISION_REFERENCE_RE.fullmatch(decision_reference)
                ):
                    errors.append(
                        f"{artifact_where}: DECIDED artifact has missing or invalid decision_reference"
                    )
                elif decision_reference not in decision_registry:
                    errors.append(
                        f"{artifact_where}: decision_reference is not registered: {decision_reference}"
                    )
                else:
                    scope = decision_registry[decision_reference].get("applicable_scope", "")
                    logical_id = _artifact_key(family, version)
                    if logical_id not in scope:
                        errors.append(
                            f"{artifact_where}: decision_reference scope does not cover {logical_id}"
                        )

                if not _validate_signers(
                    artifact.get("signers"),
                    required_signatories,
                    artifact_where,
                    errors,
                    root,
                    warnings,
                ):
                    pass
            else:
                if "decision_reference" in artifact and artifact["decision_reference"] is not None:
                    ref = artifact["decision_reference"]
                    if not isinstance(ref, str) or not DECISION_REFERENCE_RE.fullmatch(ref):
                        errors.append(f"{artifact_where}.decision_reference has invalid format")
                if "signers" in artifact:
                    _validate_signers(
                        artifact["signers"], required_signatories,
                        artifact_where, errors, root, warnings
                    )

            logical_id = _artifact_key(family, version)
            if logical_id in registered:
                errors.append(f"duplicate artifact identity: {logical_id}")
            registered[logical_id] = {
                "family": family,
                "version": version,
                "parsed_version": parsed,
                "filename": filename,
                "schema_id": schema_id,
                "status": status,
                "record": artifact,
            }

        if parsed_versions:
            if parsed_versions != sorted(parsed_versions):
                errors.append(f"family {family} versions are not in numeric ascending order")
            if ordering and ordering.get("require_contiguous_patch_series") is True:
                for previous, current in zip(parsed_versions, parsed_versions[1:]):
                    if not _next_contiguous_version(previous, current):
                        errors.append(
                            f"family {family} has a version gap between "
                            f"{'.'.join(map(str, previous))} and {'.'.join(map(str, current))}"
                        )

    # This checker intentionally does not open or inspect protocol-index.md.
    # The index is maintained by the #2062/#1999 workstream; absence of that
    # file must have no effect on this policy-plus-schemas audit.
    if not schemas_dir.is_dir():
        errors.append(f"schemas directory does not exist: {schemas_dir}")
        disk_files: list[Path] = []
    else:
        disk_files = sorted(schemas_dir.glob("*.schema.json"))

    disk_by_name = {path.name: path for path in disk_files}
    for filename in sorted(registered_filenames):
        if filename not in disk_by_name:
            errors.append(f"registered artifact is missing from schemas/: {filename}")

    for disk_path in disk_files:
        if disk_path.name not in registered_filenames:
            errors.append(f"unknown on-disk schema artifact: {disk_path.name}")

    for logical_id, artifact in registered.items():
        filename = artifact["filename"]
        disk_path = disk_by_name.get(filename)
        if disk_path is None:
            continue
        try:
            raw_bytes = disk_path.read_bytes()
        except OSError as exc:
            errors.append(f"cannot read schema artifact {filename}: {exc}")
            continue
        try:
            schema = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"schema artifact {filename} is not valid UTF-8 JSON: {exc}")
            continue
        if not isinstance(schema, dict):
            errors.append(f"schema artifact {filename} must contain a JSON object")
            continue
        if schema.get("$id") != artifact["schema_id"]:
            errors.append(f"schema_id mismatch for {filename}: policy and on-disk $id differ")

    canonical = policy.get("canonical_declaration")
    canonical_id = "<none>"
    if not _is_object(canonical):
        errors.append("canonical_declaration must be an object")
    elif _check_keys(canonical, CANONICAL_KEYS, CANONICAL_KEYS, "canonical_declaration", errors):
        canonical_id = canonical.get("artifact", "<none>")
        canonical_ref = canonical.get("decision_reference")
        if withdrawn:
            if canonical.get("status") != "WITHDRAWN":
                errors.append(
                    "canonical_declaration.status must be WITHDRAWN when "
                    "decision_state is WITHDRAWN"
                )
            if not isinstance(canonical_id, str) or canonical_id not in registered:
                errors.append("canonical_declaration.artifact is not registered in families")
            elif registered[canonical_id]["status"] != "WITHDRAWN":
                errors.append("canonical_declaration.artifact status is not WITHDRAWN")
            if withdrawal is not None:
                if canonical_id != withdrawal.get("artifact"):
                    errors.append(
                        "canonical_declaration.artifact differs from "
                        "withdrawal_record.artifact"
                    )
                if canonical_ref != withdrawal.get("prior_decision_reference"):
                    errors.append(
                        "canonical_declaration.decision_reference differs from "
                        "withdrawal_record.prior_decision_reference"
                    )
            if canonical.get("signers") != []:
                errors.append(
                    "canonical_declaration.signers must be empty for a withdrawn decision"
                )
        else:
            if canonical.get("status") != "DECIDED":
                errors.append("canonical_declaration.status must be DECIDED")
            if not isinstance(canonical_id, str) or canonical_id not in registered:
                errors.append("canonical_declaration.artifact is not registered in families")
            else:
                canonical_artifact = registered[canonical_id]
                if canonical_artifact["status"] != "DECIDED":
                    errors.append("canonical_declaration.artifact status is not DECIDED")

            if (
                not isinstance(canonical_ref, str)
                or not DECISION_REFERENCE_RE.fullmatch(canonical_ref)
                or canonical_ref not in decision_registry
            ):
                errors.append("canonical_declaration has missing, invalid, or unregistered decision_reference")
            elif canonical_id in registered:
                scope = decision_registry[canonical_ref].get("applicable_scope", "")
                if canonical_id not in scope:
                    errors.append("canonical_declaration decision_reference scope does not cover its artifact")

        if not _valid_date(canonical.get("signed_on")):
            errors.append("canonical_declaration.signed_on must be a valid YYYY-MM-DD date")
        _validate_evidence_refs(
            canonical.get("evidence_refs"),
            "canonical_declaration.evidence_refs",
            errors,
        )

        if withdrawn:
            if canonical_id in registered:
                artifact_record = registered[canonical_id]["record"]
                if artifact_record.get("decision_reference") != canonical_ref:
                    errors.append(
                        "canonical_declaration decision_reference differs from "
                        "artifact registration"
                    )
                if artifact_record.get("signers"):
                    errors.append("withdrawn artifact still carries signers")
        else:
            _validate_signers(
                canonical.get("signers"),
                required_signatories,
                "canonical_declaration",
                errors,
                root,
                warnings,
            )

            if canonical_id in registered:
                artifact_record = registered[canonical_id]["record"]
                if artifact_record.get("decision_reference") != canonical_ref:
                    errors.append("canonical_declaration decision_reference differs from artifact registration")
                if artifact_record.get("signers") != canonical.get("signers"):
                    errors.append("canonical_declaration signers differ from artifact registration")

    supersession_records = policy.get("supersession_records")
    if not isinstance(supersession_records, list):
        errors.append("supersession_records must be an array")
        supersession_records = []

    superseded_ids: set[str] = set()
    record_ids: set[str] = set()
    protected_families = policy.get("equivalence_required_families")
    if not isinstance(protected_families, list) or any(
        not isinstance(item, str) for item in protected_families
    ):
        errors.append("equivalence_required_families must be a string array")
        protected_families = []

    for index, record in enumerate(supersession_records):
        where = f"supersession_records[{index}]"
        if not _check_keys(
            record,
            {
                "record_id", "artifact", "successor", "signed_on",
                "evidence_refs", "content_summary", "superseded_sha256",
                "successor_sha256", "record_signature", "signers",
            },
            SUPERSESSION_KEYS,
            where,
            errors,
        ):
            continue

        record_id = record.get("record_id")
        if not isinstance(record_id, str) or not record_id.strip():
            errors.append(f"{where}.record_id must be a non-empty string")
        elif record_id in record_ids:
            errors.append(f"duplicate supersession record_id: {record_id}")
        else:
            record_ids.add(record_id)

        old_id = record.get("artifact")
        new_id = record.get("successor")
        if not isinstance(old_id, str) or old_id not in registered:
            errors.append(f"{where}.artifact references an unregistered artifact")
            old_artifact = None
        else:
            old_artifact = registered[old_id]
        if not isinstance(new_id, str) or new_id not in registered:
            errors.append(f"{where}.successor references an unregistered artifact")
            new_artifact = None
        else:
            new_artifact = registered[new_id]

        if old_id == new_id:
            errors.append(f"{where} is a self-referential supersession")
        if old_artifact and new_artifact:
            if old_artifact["family"] != new_artifact["family"]:
                errors.append(f"{where} supersession artifacts belong to different families")
            if new_artifact["parsed_version"] <= old_artifact["parsed_version"]:
                errors.append(f"{where} successor version is not numerically newer")
            if old_id in superseded_ids:
                errors.append(f"artifact has more than one supersession record: {old_id}")
            superseded_ids.add(old_id)

        if not _valid_date(record.get("signed_on")):
            errors.append(f"{where}.signed_on must be a valid YYYY-MM-DD date")
        _validate_evidence_refs(record.get("evidence_refs"), f"{where}.evidence_refs", errors)

        if not isinstance(record.get("content_summary"), str) or not record["content_summary"].strip():
            errors.append(f"{where}.content_summary must be a non-empty string")
        if not isinstance(record.get("record_signature"), str) or not record["record_signature"].strip():
            errors.append(f"{where}.record_signature is missing")

        for digest_field, artifact_entry in (
            ("superseded_sha256", old_artifact),
            ("successor_sha256", new_artifact),
        ):
            digest = record.get(digest_field)
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                errors.append(f"{where}.{digest_field} must be a lowercase SHA-256 digest")
                continue
            if artifact_entry:
                disk_path = disk_by_name.get(artifact_entry["filename"])
                if disk_path is not None and disk_path.is_file():
                    try:
                        actual = hashlib.sha256(disk_path.read_bytes()).hexdigest()
                        if actual != digest:
                            errors.append(f"{where}.{digest_field} does not match on-disk artifact")
                    except OSError as exc:
                        errors.append(f"{where} cannot hash {disk_path.name}: {exc}")

        _validate_signers(
            record.get("signers"), required_signatories, where,
            errors, root, warnings
        )

        if old_artifact and old_artifact["family"] in protected_families:
            _validate_evidence_refs(
                record.get("equivalence_evidence_refs"),
                f"{where}.equivalence_evidence_refs",
                errors,
            )
        elif "equivalence_evidence_refs" in record:
            _validate_evidence_refs(
                record.get("equivalence_evidence_refs"),
                f"{where}.equivalence_evidence_refs",
                errors,
            )

    for logical_id, artifact in registered.items():
        if artifact["status"] == "SUPERSEDED" and logical_id not in superseded_ids:
            errors.append(f"{logical_id} is marked SUPERSEDED without a valid supersession record")
        if logical_id in superseded_ids and artifact["status"] not in {"SUPERSEDED", "DECIDED"}:
            errors.append(
                f"{logical_id} has a supersession record but status is neither SUPERSEDED nor DECIDED"
            )

    phase_scope = policy.get("phase_scope")
    phase_2_candidates: list[Any] = []
    if _check_keys(phase_scope, PHASE_SCOPE_KEYS, PHASE_SCOPE_KEYS, "phase_scope", errors):
        phase_1 = phase_scope.get("phase_1")
        if _check_keys(phase_1, PHASE_1_KEYS, PHASE_1_KEYS, "phase_scope.phase_1", errors):
            baseline = phase_1.get("baseline_artifact")
            phase_ref = phase_1.get("decision_reference")
            if baseline != canonical_id:
                errors.append("phase_scope.phase_1.baseline_artifact differs from canonical_declaration.artifact")
            if phase_ref != (
                canonical.get("decision_reference") if isinstance(canonical, dict) else None
            ):
                errors.append("phase_scope.phase_1.decision_reference differs from canonical_declaration")
            if withdrawn:
                if phase_1.get("exclusive_decided_baseline") is not False:
                    errors.append(
                        "phase_scope.phase_1.exclusive_decided_baseline must be false "
                        "when decision_state is WITHDRAWN"
                    )
                if withdrawal is not None and baseline != withdrawal.get("artifact"):
                    errors.append(
                        "phase_scope.phase_1.baseline_artifact differs from "
                        "withdrawal_record.artifact"
                    )
            elif phase_1.get("exclusive_decided_baseline") is not True:
                errors.append("phase_scope.phase_1.exclusive_decided_baseline must be true")
            if baseline not in registered:
                errors.append("phase_scope.phase_1.baseline_artifact is not registered")

        phase_2_candidates = phase_scope.get("phase_2_candidates")
        if not isinstance(phase_2_candidates, list):
            errors.append("phase_scope.phase_2_candidates must be an array")
            phase_2_candidates = []
        for index, candidate in enumerate(phase_2_candidates):
            where = f"phase_scope.phase_2_candidates[{index}]"
            if not _check_keys(
                candidate, PHASE_2_CANDIDATE_KEYS, PHASE_2_CANDIDATE_KEYS,
                where, errors
            ):
                continue
            if candidate.get("status") != "CANDIDATE":
                errors.append(f"{where}.status must be CANDIDATE")
            if candidate.get("phase") != "Phase-2":
                errors.append(f"{where}.phase must be Phase-2")
            if candidate.get("phase_1_blocking") is not False:
                errors.append(f"{where}.phase_1_blocking must be false")
            if candidate.get("registered_schema_artifact") is not False:
                errors.append(f"{where}.registered_schema_artifact must be false for an unregistered feature candidate")
            if candidate.get("decision_reference") is not None:
                errors.append(f"{where}.decision_reference must be null for a Phase-2 candidate")
            version_line = candidate.get("version_line")
            if not isinstance(version_line, str) or _parse_version(version_line) is None:
                errors.append(f"{where}.version_line must be a numeric SemVer version")
            if not isinstance(candidate.get("feature_scope"), str) or not candidate["feature_scope"].strip():
                errors.append(f"{where}.feature_scope must be a non-empty string")

            feature_id = candidate.get("artifact")
            if isinstance(feature_id, str) and feature_id in registered:
                if registered[feature_id]["status"] == "DECIDED":
                    errors.append(f"{where} lists a DECIDED artifact as a Phase-2 candidate")
            elif isinstance(version_line, str):
                for logical_id, artifact in registered.items():
                    if artifact["version"] == version_line and artifact["status"] == "DECIDED":
                        errors.append(f"{where} overlaps DECIDED artifact {logical_id}")

    if withdrawn:
        if decided_count != 0:
            errors.append("WITHDRAWN decision_state requires decided_count == 0")
    elif (
        isinstance(phase_scope, dict)
        and isinstance(phase_scope.get("phase_1"), dict)
        and phase_scope["phase_1"].get("exclusive_decided_baseline") is True
    ):
        if decided_count != 1:
            errors.append(
                "exclusive Phase-1 baseline requires exactly one DECIDED artifact"
            )
        if canonical_id in registered and registered[canonical_id]["status"] != "DECIDED":
            errors.append("canonical declaration does not identify a DECIDED artifact")

    return {
        "errors": errors,
        "warnings": warnings,
        "families": len(family_names),
        "artifacts": len(registered),
        "decided": decided_count,
        "canonical": (
            "<none>"
            if withdrawn
            else (canonical_id if isinstance(canonical_id, str) else "<none>")
        ),
        "supersession_records": len(supersession_records),
        "phase_2_candidates": len(phase_2_candidates),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate BMCP version release policy against schemas/ artifacts."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="repository root (defaults to the parent of 08-bmcp-protocol)",
    )
    args = parser.parse_args(argv)

    result = audit_repository(args.root)
    print(f"families={result['families']}")
    print(f"artifacts={result['artifacts']}")
    print(f"decided={result['decided']}")
    print(f"canonical={result['canonical']}")
    print(f"supersession_records={result['supersession_records']}")
    print(f"phase_2_candidates={result['phase_2_candidates']}")

    if result["errors"]:
        for error in result["errors"]:
            print(f"ERROR: {error}")
        print("FAIL")
        return 1

    if result["warnings"]:
        for warning in result["warnings"]:
            print(f"WARN: {warning}")
        print("PASS_WITH_WARNINGS")
        return 0

    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
