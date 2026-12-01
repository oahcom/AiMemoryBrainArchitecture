#!/usr/bin/env python3
"""Validate BMCP version registration, canonical approval and supersession.

The policy is JSON-compatible YAML. JSON is deliberately used as the
restricted YAML subset so parsing can be performed with the Python standard
library and duplicate keys can be rejected reliably.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

POLICY_NAME = "version-release-policy.yaml"
INDEX_NAME = "protocol-index.md"
SCHEMA_DIR = "schemas"

TOP_KEYS = {
    "policy_version",
    "policy_status",
    "format",
    "version_ordering",
    "artifact_identity",
    "default_artifact_status",
    "allowed_artifact_statuses",
    "required_signatories",
    "signature_requirements",
    "canonical_declaration",
    "supersession_records",
    "equivalence_required_families",
    "families",
}

ORDERING_KEYS = {
    "scheme",
    "comparison",
    "components",
    "allow_lexicographic_comparison",
    "require_ascending_registration",
    "require_contiguous_patch_series",
}

IDENTITY_KEYS = {
    "filename_pattern",
    "digest_algorithm",
    "digest_encoding",
    "digest_input",
    "schema_id_validation",
}

SIGNATURE_KEYS = {
    "require_distinct_signer_records",
    "require_signer_identity",
    "require_signing_date",
    "require_signature_evidence_reference",
    "require_decision_evidence_reference",
    "require_record_signature",
    "cryptographic_verification",
}

FAMILY_KEYS = {"family", "highest_observed", "artifacts"}
ARTIFACT_KEYS = {"version", "filename", "schema_id"}
SIGNER_KEYS = {"role", "identity", "signed_on", "signature_ref"}
CANONICAL_KEYS = {
    "record_id",
    "artifact",
    "scope",
    "scope_id",
    "signed_on",
    "evidence_refs",
    "content_sha256",
    "record_signature",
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
}

VERSION_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
FILENAME_RE = re.compile(
    r"^bmcp\.(?P<family>[a-z0-9-]+)-"
    r"(?P<version>0|[1-9][0-9]*\."
    r"(?:0|[1-9][0-9]*)\."
    r"(?:0|[1-9][0-9]*))"
    r"(?:-(?P<suffix>[a-z0-9-]+))?\.schema\.json$"
)
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INDEX_CANONICAL_RE = re.compile(
    r"\bcanonical current version:\s*(NOT DECLARED|[A-Za-z0-9._-]+)",
    re.IGNORECASE,
)
INDEX_LATEST_RE = re.compile(
    r"\*\*Latest observed artifact:\*\*\s*`([^`]+)`",
)


class PolicyError(ValueError):
    """Raised when policy input is invalid or unsupported."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PolicyError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_policy(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PolicyError(f"cannot read policy: {exc}") from exc

    try:
        value = json.loads(raw, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, PolicyError) as exc:
        raise PolicyError(f"cannot parse restricted YAML policy: {exc}") from exc

    if not isinstance(value, dict):
        raise PolicyError("policy root must be a mapping")
    return value


def _mapping(
    value: Any,
    name: str,
    required: set[str],
    optional: set[str] | None = None,
) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PolicyError(f"{name} must be a mapping")
    optional = optional or set()
    missing = required - set(value)
    unknown = set(value) - required - optional
    if missing:
        raise PolicyError(f"{name} missing required keys: {sorted(missing)}")
    if unknown:
        raise PolicyError(f"{name} has unknown keys: {sorted(unknown)}")
    return value


def _nonempty_string(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PolicyError(f"{name} must be a non-empty string")
    return value


def _version_tuple(value: Any, name: str = "version") -> tuple[int, int, int]:
    if not isinstance(value, str):
        raise PolicyError(f"{name} must be a string")
    match = VERSION_RE.fullmatch(value)
    if not match:
        raise PolicyError(f"invalid semantic version in {name}: {value}")
    return tuple(int(part) for part in match.groups())


def _valid_date(value: Any, name: str) -> bool:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _validate_digest(value: Any, name: str) -> bool:
    return isinstance(value, str) and bool(DIGEST_RE.fullmatch(value))


def _file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_signers(
    signers: Any,
    required_roles: set[str],
    label: str,
) -> list[dict[str, Any]]:
    if not isinstance(signers, list):
        raise PolicyError(f"{label}.signers must be a sequence")
    if len(signers) != len(required_roles):
        raise PolicyError(
            f"{label} must contain exactly {len(required_roles)} signer records"
        )

    seen_roles: set[str] = set()
    seen_identities: set[str] = set()
    validated: list[dict[str, Any]] = []

    for index, raw_signer in enumerate(signers):
        signer = _mapping(
            raw_signer,
            f"{label}.signers[{index}]",
            SIGNER_KEYS,
        )
        role = _nonempty_string(signer["role"], f"{label} signer role")
        identity = _nonempty_string(
            signer["identity"], f"{label} signer identity"
        )
        signature_ref = _nonempty_string(
            signer["signature_ref"], f"{label} signature_ref"
        )
        if role not in required_roles:
            raise PolicyError(f"{label} has unauthorized signer role: {role}")
        if role in seen_roles:
            raise PolicyError(f"{label} has duplicate signer role: {role}")
        if identity in seen_identities:
            raise PolicyError(f"{label} signer identities are not distinct")
        if not _valid_date(signer["signed_on"], f"{label} signer signed_on"):
            raise PolicyError(f"{label} has invalid signer date")
        seen_roles.add(role)
        seen_identities.add(identity)
        validated.append(signer)

    if seen_roles != required_roles:
        raise PolicyError(
            f"{label} signer roles incomplete: expected "
            f"{sorted(required_roles)}, got {sorted(seen_roles)}"
        )
    return validated


def _artifact_id(family: str, version: str) -> str:
    return f"{family}-{version}"


def _parse_index(index_path: Path) -> tuple[str, str]:
    try:
        text = index_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PolicyError(f"cannot read protocol index: {exc}") from exc

    canonical_matches = list(INDEX_CANONICAL_RE.finditer(text))
    if len(canonical_matches) != 1:
        raise PolicyError(
            "protocol index must contain exactly one canonical current version declaration"
        )

    canonical = canonical_matches[0].group(1).strip()
    if canonical.upper() == "NOT DECLARED":
        canonical = "NOT DECLARED"

    latest_matches = list(INDEX_LATEST_RE.finditer(text))
    if len(latest_matches) != 1:
        raise PolicyError(
            "protocol index must contain exactly one Latest observed artifact declaration"
        )

    return canonical, latest_matches[0].group(1)


def _validate_policy_shape(policy: dict[str, Any]) -> None:
    _mapping(policy, "policy", TOP_KEYS)

    if policy["policy_version"] != "1.0.0":
        raise PolicyError("unsupported policy_version")
    if policy["policy_status"] != "DRAFT":
        raise PolicyError("policy_status must be DRAFT for this policy baseline")
    if policy["format"] != "restricted-json-compatible-yaml":
        raise PolicyError("unsupported policy format")
    if policy["default_artifact_status"] != "CANDIDATE":
        raise PolicyError("default_artifact_status must be CANDIDATE")

    ordering = _mapping(
        policy["version_ordering"],
        "version_ordering",
        ORDERING_KEYS,
    )
    expected_ordering = {
        "scheme": "semver-major-minor-patch",
        "comparison": "numeric-tuple",
        "components": ["major", "minor", "patch"],
        "allow_lexicographic_comparison": False,
        "require_ascending_registration": True,
        "require_contiguous_patch_series": True,
    }
    if ordering != expected_ordering:
        raise PolicyError("version_ordering does not match required numeric semver rules")

    identity = _mapping(
        policy["artifact_identity"],
        "artifact_identity",
        IDENTITY_KEYS,
    )
    if identity["digest_algorithm"] != "sha256":
        raise PolicyError("artifact digest algorithm must be sha256")
    if identity["digest_encoding"] != "lowercase-hex":
        raise PolicyError("artifact digest encoding must be lowercase-hex")
    if identity["digest_input"] != "exact-artifact-file-bytes":
        raise PolicyError("artifact digest input must be exact file bytes")
    if identity["schema_id_validation"] != "exact-registered-value":
        raise PolicyError("schema_id_validation must be exact-registered-value")
    if not isinstance(identity["filename_pattern"], str):
        raise PolicyError("filename_pattern must be a string")
    try:
        re.compile(identity["filename_pattern"])
    except re.error as exc:
        raise PolicyError(f"invalid filename_pattern: {exc}") from exc

    statuses = policy["allowed_artifact_statuses"]
    if (
        not isinstance(statuses, list)
        or len(statuses) != len(set(statuses))
        or set(statuses) != {"CANDIDATE", "CANONICAL", "SUPERSEDED", "ARCHIVED"}
    ):
        raise PolicyError("allowed_artifact_statuses is invalid")

    signatories = policy["required_signatories"]
    if signatories != ["H_OWNER", "ARCHITECTURE_OWNER"]:
        raise PolicyError("required_signatories must contain both required owners")

    signature_requirements = _mapping(
        policy["signature_requirements"],
        "signature_requirements",
        SIGNATURE_KEYS,
    )
    for key in SIGNATURE_KEYS - {"cryptographic_verification"}:
        if signature_requirements[key] is not True:
            raise PolicyError(f"signature requirement must be true: {key}")
    if signature_requirements["cryptographic_verification"] != "NOT_IMPLEMENTED":
        raise PolicyError("unsupported cryptographic verification declaration")

    equivalence = policy["equivalence_required_families"]
    expected_equivalence = {
        "bmcp.recovery-cutoff",
        "bmcp.recovery-join",
        "bmcp.i-owner-snapshot-attestation",
    }
    if not isinstance(equivalence, list) or set(equivalence) != expected_equivalence:
        raise PolicyError("equivalence_required_families is invalid")

    if not isinstance(policy["supersession_records"], list):
        raise PolicyError("supersession_records must be a sequence")

    if not isinstance(policy["families"], list) or not policy["families"]:
        raise PolicyError("families must be a non-empty sequence")


def _validate_canonical(
    declaration: Any,
    artifact_by_id: dict[str, dict[str, Any]],
    required_roles: set[str],
    protocol_root: Path,
) -> str | None:
    if declaration is None:
        return None

    record = _mapping(
        declaration,
        "canonical_declaration",
        CANONICAL_KEYS,
    )
    record_id = _nonempty_string(record["record_id"], "canonical record_id")
    artifact_id = _nonempty_string(record["artifact"], "canonical artifact")
    _nonempty_string(record["scope"], "canonical scope")
    _nonempty_string(record["scope_id"], "canonical scope_id")
    _nonempty_string(record["record_signature"], "canonical record_signature")

    if not _valid_date(record["signed_on"], "canonical signed_on"):
        raise PolicyError("canonical declaration has invalid signing date")
    if not isinstance(record["evidence_refs"], list) or not record["evidence_refs"]:
        raise PolicyError("canonical declaration requires evidence_refs")
    for ref in record["evidence_refs"]:
        _nonempty_string(ref, "canonical evidence reference")

    _validate_signers(record["signers"], required_roles, "canonical declaration")

    artifact = artifact_by_id.get(artifact_id)
    if artifact is None:
        raise PolicyError(f"canonical artifact is not registered: {artifact_id}")

    if not _validate_digest(record["content_sha256"], "canonical content_sha256"):
        raise PolicyError("canonical content_sha256 must be lowercase SHA-256")
    actual = _file_digest(protocol_root / SCHEMA_DIR / artifact["filename"])
    if actual != record["content_sha256"]:
        raise PolicyError("canonical content digest mismatch")

    return artifact_id


def _validate_supersession(
    records: Any,
    artifact_by_id: dict[str, dict[str, Any]],
    required_roles: set[str],
    protocol_root: Path,
    equivalence_families: set[str],
) -> int:
    if not isinstance(records, list):
        raise PolicyError("supersession_records must be a sequence")

    record_ids: set[str] = set()
    superseded_ids: set[str] = set()
    edges: dict[str, str] = {}

    for index, raw_record in enumerate(records):
        label = f"supersession_records[{index}]"
        record = _mapping(raw_record, label, SUPERSESSION_KEYS)
        record_id = _nonempty_string(record["record_id"], f"{label}.record_id")
        if record_id in record_ids:
            raise PolicyError(f"duplicate supersession record_id: {record_id}")
        record_ids.add(record_id)

        old_id = _nonempty_string(record["artifact"], f"{label}.artifact")
        new_id = _nonempty_string(record["successor"], f"{label}.successor")
        if old_id == new_id:
            raise PolicyError(f"{label} cannot supersede itself")
        if old_id in superseded_ids:
            raise PolicyError(f"duplicate supersession for artifact: {old_id}")

        old = artifact_by_id.get(old_id)
        new = artifact_by_id.get(new_id)
        if old is None or new is None:
            raise PolicyError(f"{label} references an unregistered artifact")
        if old["family"] != new["family"]:
            raise PolicyError(f"{label} crosses version families")

        if _version_tuple(new["version"]) <= _version_tuple(old["version"]):
            raise PolicyError(f"{label} successor is not numerically newer")

        if not _valid_date(record["signed_on"], f"{label}.signed_on"):
            raise PolicyError(f"{label} has invalid signing date")
        if not isinstance(record["evidence_refs"], list) or not record["evidence_refs"]:
            raise PolicyError(f"{label} requires evidence_refs")
        for ref in record["evidence_refs"]:
            _nonempty_string(ref, f"{label} evidence reference")

        _nonempty_string(record["content_summary"], f"{label}.content_summary")
        _nonempty_string(record["record_signature"], f"{label}.record_signature")
        _validate_signers(record["signers"], required_roles, label)

        if not _validate_digest(
            record["superseded_sha256"], f"{label}.superseded_sha256"
        ):
            raise PolicyError(f"{label} has invalid superseded_sha256")
        if not _validate_digest(
            record["successor_sha256"], f"{label}.successor_sha256"
        ):
            raise PolicyError(f"{label} has invalid successor_sha256")

        old_digest = _file_digest(protocol_root / SCHEMA_DIR / old["filename"])
        new_digest = _file_digest(protocol_root / SCHEMA_DIR / new["filename"])
        if old_digest != record["superseded_sha256"]:
            raise PolicyError(f"{label} superseded artifact digest mismatch")
        if new_digest != record["successor_sha256"]:
            raise PolicyError(f"{label} successor artifact digest mismatch")

        if old["family"] in equivalence_families:
            summary = record["content_summary"].lower()
            if "equivalence" not in summary:
                raise PolicyError(
                    f"{label} requires explicit equivalence analysis in content_summary"
                )
            if not any(
                "equivalence" in str(ref).lower()
                for ref in record["evidence_refs"]
            ):
                raise PolicyError(
                    f"{label} requires an equivalence evidence reference"
                )

        superseded_ids.add(old_id)
        edges[old_id] = new_id

    for start in edges:
        visited: set[str] = set()
        current = start
        while current in edges:
            if current in visited:
                raise PolicyError("circular supersession relationship")
            visited.add(current)
            current = edges[current]

    return len(records)


def audit_repository(repository_root: Path) -> dict[str, Any]:
    protocol_root = repository_root / "08-bmcp-protocol"
    schema_dir = protocol_root / SCHEMA_DIR
    errors: list[str] = []
    policy: dict[str, Any] = {}

    try:
        policy = _load_policy(protocol_root / POLICY_NAME)
        _validate_policy_shape(policy)
    except (PolicyError, OSError) as exc:
        return {
            "families": 0,
            "artifacts": 0,
            "canonical": None,
            "supersession_records": 0,
            "errors": [str(exc)],
        }

    registered: dict[str, dict[str, Any]] = {}
    filename_to_id: dict[str, str] = {}
    family_names: set[str] = set()

    for family_entry in policy["families"]:
        try:
            family = _mapping(
                family_entry,
                "family entry",
                {"family", "artifacts"},
                {"highest_observed"},
            )
            family_name = _nonempty_string(family["family"], "family")
            if not family_name.startswith("bmcp."):
                raise PolicyError(f"invalid family name: {family_name}")
            if family_name in family_names:
                raise PolicyError(f"duplicate family registration: {family_name}")
            family_names.add(family_name)

            artifacts = family["artifacts"]
            if not isinstance(artifacts, list) or not artifacts:
                raise PolicyError(f"{family_name} artifacts must be a non-empty sequence")

            seen_versions: set[str] = set()
            tuples: list[tuple[int, int, int]] = []
            for artifact_entry in artifacts:
                artifact = _mapping(
                    artifact_entry,
                    f"{family_name} artifact",
                    ARTIFACT_KEYS,
                )
                version = _nonempty_string(artifact["version"], "artifact version")
                version_tuple = _version_tuple(version)
                filename = _nonempty_string(artifact["filename"], "artifact filename")
                schema_id = _nonempty_string(artifact["schema_id"], "artifact schema_id")

                if version in seen_versions:
                    raise PolicyError(f"duplicate registered version: {family_name} {version}")
                seen_versions.add(version)
                tuples.append(version_tuple)

                filename_match = FILENAME_RE.fullmatch(filename)
                if not filename_match:
                    raise PolicyError(f"invalid registered schema filename: {filename}")
                if filename_match.group("family") != family_name.removeprefix("bmcp."):
                    raise PolicyError(f"filename family mismatch: {filename}")
                if filename_match.group("version") != version:
                    raise PolicyError(f"filename version mismatch: {filename}")

                artifact_id = _artifact_id(family_name, version)
                if artifact_id in registered:
                    raise PolicyError(f"duplicate artifact identity: {artifact_id}")
                if filename in filename_to_id:
                    raise PolicyError(f"duplicate registered filename: {filename}")

                item = {
                    "id": artifact_id,
                    "family": family_name,
                    "version": version,
                    "filename": filename,
                    "schema_id": schema_id,
                }
                registered[artifact_id] = item
                filename_to_id[filename] = artifact_id

            if tuples != sorted(tuples):
                raise PolicyError(
                    f"{family_name} registered versions are not numerically ascending"
                )
            if len(tuples) != len(set(tuples)):
                raise PolicyError(f"{family_name} contains duplicate numeric versions")

            for previous, current in zip(tuples, tuples[1:]):
                if previous[:2] == current[:2] and current[2] != previous[2] + 1:
                    raise PolicyError(
                        f"{family_name} PATCH gap between "
                        f"{'.'.join(map(str, previous))} and "
                        f"{'.'.join(map(str, current))}"
                    )

            if "highest_observed" in family:
                highest = _nonempty_string(
                    family["highest_observed"],
                    f"{family_name}.highest_observed",
                )
                if highest != artifacts[-1]["version"]:
                    raise PolicyError(
                        f"{family_name} highest_observed does not match last registered version"
                    )
        except PolicyError as exc:
            errors.append(str(exc))

    if not family_names:
        errors.append("no valid version families registered")

    disk_files = sorted(schema_dir.glob("*.schema.json"))
    disk_names = {path.name for path in disk_files}
    registered_names = set(filename_to_id)

    for path in disk_files:
        if path.name not in registered_names:
            errors.append(f"unknown on-disk artifact: {path.name}")

    for filename in sorted(registered_names - disk_names):
        errors.append(f"registered artifact missing from disk: {filename}")

    for filename in sorted(disk_names & registered_names):
        item = registered[filename_to_id[filename]]
        path = schema_dir / filename
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"cannot parse schema {filename}: {exc}")
            continue
        if not isinstance(schema, dict):
            errors.append(f"schema root must be a mapping: {filename}")
            continue
        if schema.get("$id") != item["schema_id"]:
            errors.append(f"{filename}: $id does not match registered value")

    try:
        canonical_index, latest_filename = _parse_index(
            protocol_root / INDEX_NAME
        )
    except PolicyError as exc:
        canonical_index = ""
        latest_filename = ""
        errors.append(str(exc))

    canonical: str | None = None
    required_roles = {"H_OWNER", "ARCHITECTURE_OWNER"}

    try:
        canonical = _validate_canonical(
            policy["canonical_declaration"],
            registered,
            required_roles,
            protocol_root,
        )
    except PolicyError as exc:
        errors.append(str(exc))

    if canonical is None:
        if canonical_index != "NOT DECLARED":
            errors.append(
                "protocol index declares canonical current version without an approved policy declaration"
            )
    elif canonical_index != canonical:
        errors.append(
            "protocol index canonical current version does not match policy"
        )

    expected_latest = None
    for family in policy["families"]:
        if "highest_observed" in family:
            for artifact in family["artifacts"]:
                if artifact["version"] == family["highest_observed"]:
                    expected_latest = artifact["filename"]
                    break
    if expected_latest is not None and latest_filename != expected_latest:
        errors.append("protocol index Latest observed artifact does not match policy")

    try:
        supersession_count = _validate_supersession(
            policy["supersession_records"],
            registered,
            required_roles,
            protocol_root,
            set(policy["equivalence_required_families"]),
        )
    except PolicyError as exc:
        errors.append(str(exc))
        supersession_count = len(policy["supersession_records"])

    return {
        "families": len(family_names),
        "artifacts": len(registered),
        "canonical": canonical,
        "supersession_records": supersession_count,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="repository root (defaults to this script's repository)",
    )
    args = parser.parse_args()

    result = audit_repository(args.root.resolve())
    canonical = result["canonical"] or "<none>"
    print(f"families={result['families']}")
    print(f"artifacts={result['artifacts']}")
    print(f"canonical={canonical}")
    print(f"supersession_records={result['supersession_records']}")

    if result["errors"]:
        for error in result["errors"]:
            print(f"ERROR: {error}")
        print("FAIL")
        return 1

    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
