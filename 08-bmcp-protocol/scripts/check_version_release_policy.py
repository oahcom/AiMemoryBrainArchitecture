from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_rules_module():
    rules_path = Path(__file__).resolve().with_name("version_release_policy_rules.py")
    spec = importlib.util.spec_from_file_location(
        "bmcp_version_release_policy_rules", rules_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load rules module from {rules_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_rules = _load_rules_module()

ARTIFACT_IDENTITY_KEYS = _rules.ARTIFACT_IDENTITY_KEYS
ARTIFACT_KEYS = _rules.ARTIFACT_KEYS
CANONICAL_CURRENT_ALLOWED_STATUSES = _rules.CANONICAL_CURRENT_ALLOWED_STATUSES
CANONICAL_CURRENT_KEYS = _rules.CANONICAL_CURRENT_KEYS
DECISION_REFERENCE_KEYS = _rules.DECISION_REFERENCE_KEYS
DECISION_REFERENCE_RE = _rules.DECISION_REFERENCE_RE
FAMILY_KEYS = _rules.FAMILY_KEYS
FILENAME_RE = _rules.FILENAME_RE
FROZEN_LIFECYCLE_STATES = _rules.FROZEN_LIFECYCLE_STATES
LIFECYCLE_STATES = _rules.LIFECYCLE_STATES
PHASE1_BASELINE_KEYS = _rules.PHASE1_BASELINE_KEYS
PHASE_1_KEYS = _rules.PHASE_1_KEYS
PHASE_2_CANDIDATE_KEYS = _rules.PHASE_2_CANDIDATE_KEYS
PHASE_SCOPE_KEYS = _rules.PHASE_SCOPE_KEYS
POLICY_RELATIVE_PATH = _rules.POLICY_RELATIVE_PATH
REQUIRED_ROLES = _rules.REQUIRED_ROLES
ROOT_KEYS = _rules.ROOT_KEYS
SCHEMAS_RELATIVE_PATH = _rules.SCHEMAS_RELATIVE_PATH
SHA256_RE = _rules.SHA256_RE
SIGNATURE_REQUIREMENT_KEYS = _rules.SIGNATURE_REQUIREMENT_KEYS
SUPERSESSION_KEYS = _rules.SUPERSESSION_KEYS
VERIFICATION_CONTRACT_KEYS = _rules.VERIFICATION_CONTRACT_KEYS
VERIFICATION_IMPLEMENTATION_STATUSES = _rules.VERIFICATION_IMPLEMENTATION_STATUSES
VERSION_ORDERING_KEYS = _rules.VERSION_ORDERING_KEYS
_artifact_key = _rules._artifact_key
_check_keys = _rules._check_keys
_is_object = _rules._is_object
_load_policy = _rules._load_policy
_next_contiguous_version = _rules._next_contiguous_version
_parse_version = _rules._parse_version
_validate_evidence_refs = _rules._validate_evidence_refs
_rules_validate_repository_ref = _rules._validate_repository_ref
_rules_validate_signers = _rules._validate_signers
_valid_date = _rules._valid_date
_valid_utc_timestamp = _rules._valid_utc_timestamp

STATUS_TO_LIFECYCLE_STATES = {
    "CANDIDATE": frozenset({"DRAFT", "CANDIDATE"}),
    "DECIDED": frozenset({"ACTIVE", "DEPRECATED"}),
    "SUPERSEDED": frozenset({"SUPERSEDED"}),
    "ARCHIVED": frozenset({"RETIRED"}),
}


def _head_file_text(root: Path, relative: str) -> str | None:
    """Content of a repository file at HEAD, or None when HEAD has no such blob."""
    try:
        result = subprocess.run(
            ["git", "show", f"HEAD:{relative}"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def _validate_repository_ref(
    root: Path,
    ref: Any,
    where: str,
    errors: list[str],
    warnings: list[str],
    *,
    require_fragment: bool,
    allow_external_unverified: bool = True,
) -> bool:
    return _rules_validate_repository_ref(
        root,
        ref,
        where,
        errors,
        warnings,
        require_fragment=require_fragment,
        head_file_reader=_head_file_text,
        allow_external_unverified=allow_external_unverified,
    )


def _validate_signers(
    signers: Any,
    required_signatories: list[str],
    where: str,
    errors: list[str],
    root: Path,
    warnings: list[str],
) -> bool:
    return _rules_validate_signers(
        signers,
        required_signatories,
        where,
        errors,
        root,
        warnings,
        head_file_reader=_head_file_text,
    )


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
            "phase1_baseline": "<none>",
            "phase1_baseline_status": "<invalid>",
            "canonical_current": "UNDECLARED",
            "supersession_records": 0,
            "phase_2_candidates": 0,
        }

    if not _check_keys(policy, ROOT_KEYS, ROOT_KEYS, "policy", errors):
        return {
            "errors": errors,
            "warnings": warnings,
            "families": 0,
            "artifacts": 0,
            "decided": 0,
            "phase1_baseline": "<none>",
            "phase1_baseline_status": "<invalid>",
            "canonical_current": "UNDECLARED",
            "supersession_records": 0,
            "phase_2_candidates": 0,
        }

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

    allowed_lifecycle_states = policy.get("allowed_lifecycle_states")
    if allowed_lifecycle_states != list(LIFECYCLE_STATES):
        errors.append(
            "allowed_lifecycle_states must exactly match "
            + ", ".join(LIFECYCLE_STATES)
        )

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
        crypto_ver = signature_requirements.get("cryptographic_verification")
        if crypto_ver not in VERIFICATION_IMPLEMENTATION_STATUSES:
            errors.append(
                "signature_requirements.cryptographic_verification must be one of: "
                + ", ".join(sorted(VERIFICATION_IMPLEMENTATION_STATUSES))
            )
        contract = signature_requirements.get("verification_contract")
        if _check_keys(contract, VERIFICATION_CONTRACT_KEYS, VERIFICATION_CONTRACT_KEYS,
                       "signature_requirements.verification_contract", errors):
            expected = {
                "trust_root": "CONFIGURED_ACTIVE_ANCHOR_REQUIRED",
                "identity_binding": "AUTHENTICATED_SIGNER_MUST_MATCH_REQUIRED_SIGNATORY",
                "key_versioning": "REGISTERED_ACTIVE_VERSION_OR_BOUNDED_OVERLAP",
                "algorithm_policy": "SUPPORTED_ALLOWLIST_NO_DOWNGRADE",
                "revocation": "CURRENT_AUTHORITATIVE_STATE_REQUIRED",
                "freshness": "BOUNDED_SIGNED_TIME_AND_EXPIRY_REQUIRED",
                "anti_replay": "UNIQUE_UNEXPIRED_NONCE_OR_REQUEST_ID_REQUIRED",
                "verification_service_unavailable": "DENY",
                "indeterminate_result": "DENY",
            }
            for key, value in expected.items():
                if contract.get(key) != value:
                    errors.append(f"signature_requirements.verification_contract.{key} must be {value}")
            runtime_impl = contract.get("runtime_implementation_status")
            if runtime_impl not in VERIFICATION_IMPLEMENTATION_STATUSES:
                errors.append(
                    "signature_requirements.verification_contract.runtime_implementation_status "
                    "must be one of: " + ", ".join(sorted(VERIFICATION_IMPLEMENTATION_STATUSES))
                )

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
        _validate_repository_ref(
            root,
            record.get("evidence_anchor"),
            f"{where}.evidence_anchor",
            errors,
            warnings,
            require_fragment=True,
        )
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
    registered_artifact_paths: set[str] = set()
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
            if not _check_keys(
                artifact,
                {"version", "filename", "artifact_path", "schema_id", "lifecycle_state", "sha256", "frozen_at_utc"},
                ARTIFACT_KEYS,
                artifact_where,
                errors,
            ):
                continue

            version = artifact.get("version")
            filename = artifact.get("filename")
            artifact_path = artifact.get("artifact_path")
            schema_id = artifact.get("schema_id")
            status = artifact.get("status")
            lifecycle_state = artifact.get("lifecycle_state")
            sha256_expected = artifact.get("sha256")
            frozen_at_utc = artifact.get("frozen_at_utc")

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

            expected_artifact_path = f"{SCHEMAS_RELATIVE_PATH.as_posix()}/{filename}"
            if (
                not isinstance(artifact_path, str)
                or not artifact_path.strip()
                or "\\" in artifact_path
                or Path(artifact_path).is_absolute()
                or ".." in Path(artifact_path).parts
            ):
                errors.append(
                    f"{artifact_where}.artifact_path must be a safe repository-relative path"
                )
            else:
                if artifact_path in registered_artifact_paths:
                    errors.append(f"duplicate registered artifact_path: {artifact_path}")
                registered_artifact_paths.add(artifact_path)
                if artifact_path != expected_artifact_path:
                    errors.append(
                        f"{artifact_where}.artifact_path must match {expected_artifact_path}: "
                        f"got {artifact_path!r}"
                    )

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

            if not isinstance(lifecycle_state, str) or lifecycle_state not in LIFECYCLE_STATES:
                errors.append(f"{artifact_where}.lifecycle_state is invalid: {lifecycle_state!r}")

            if not isinstance(sha256_expected, str) or not SHA256_RE.fullmatch(sha256_expected):
                errors.append(f"{artifact_where}.sha256 must be a 64-char lowercase hex digest")

            if lifecycle_state in FROZEN_LIFECYCLE_STATES or status == "DECIDED":
                if not _valid_utc_timestamp(frozen_at_utc):
                    errors.append(
                        f"{artifact_where}.frozen_at_utc must be a valid RFC3339 UTC timestamp for frozen artifact"
                    )
            elif frozen_at_utc is not None and not _valid_utc_timestamp(frozen_at_utc):
                errors.append(
                    f"{artifact_where}.frozen_at_utc must be null or a valid RFC3339 UTC timestamp"
                )

            if status not in allowed_statuses:
                errors.append(
                    f"{artifact_where}.status is missing or not in allowed_artifact_statuses"
                )
            else:
                expected_states = STATUS_TO_LIFECYCLE_STATES.get(status, frozenset())
                if lifecycle_state in LIFECYCLE_STATES and lifecycle_state not in expected_states:
                    errors.append(
                        f"{artifact_where}: lifecycle_state {lifecycle_state} is incompatible with status {status}"
                    )

            if status == "DECIDED":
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

                _validate_signers(
                    artifact.get("signers"),
                    required_signatories,
                    artifact_where,
                    errors,
                    root,
                    warnings,
                )
            elif status in allowed_statuses:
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
                "artifact_path": artifact_path,
                "schema_id": schema_id,
                "status": status,
                "lifecycle_state": lifecycle_state,
                "sha256": sha256_expected,
                "frozen_at_utc": frozen_at_utc,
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

        actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        expected_sha256 = artifact.get("sha256")
        if isinstance(expected_sha256, str) and SHA256_RE.fullmatch(expected_sha256):
            if actual_sha256 != expected_sha256:
                is_frozen = (
                    artifact.get("lifecycle_state") in FROZEN_LIFECYCLE_STATES
                    or artifact.get("status") == "DECIDED"
                    or artifact.get("frozen_at_utc") is not None
                )
                code = "FROZEN_ARTIFACT_SHA256_MISMATCH" if is_frozen else "ARTIFACT_SHA256_MISMATCH"
                errors.append(
                    f"{code}: {filename} expected {expected_sha256} got {actual_sha256}"
                )

        def _strict_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            obj: dict[str, Any] = {}
            for k, v in pairs:
                if k in obj:
                    raise ValueError(f"duplicate JSON key: {k!r}")
                obj[k] = v
            return obj

        def _reject_const(val: str) -> Any:
            raise ValueError(f"non-JSON numeric constant: {val}")

        try:
            schema = json.loads(
                raw_bytes.decode("utf-8"),
                object_pairs_hook=_strict_pairs,
                parse_constant=_reject_const,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"schema artifact {filename} is not valid strict UTF-8 JSON: {exc}")
            continue
        if not isinstance(schema, dict):
            errors.append(f"schema artifact {filename} must contain a JSON object")
            continue
        if schema.get("$id") != artifact["schema_id"]:
            errors.append(f"schema_id mismatch for {filename}: policy and on-disk $id differ")

    baseline = policy.get("phase1_baseline_declaration")
    baseline_id = "<none>"
    if not _is_object(baseline):
        errors.append("phase1_baseline_declaration must be an object")
    elif _check_keys(
        baseline, PHASE1_BASELINE_KEYS, PHASE1_BASELINE_KEYS,
        "phase1_baseline_declaration", errors
    ):
        baseline_id = baseline.get("artifact", "<none>")
        if baseline.get("status") != "DECIDED":
            errors.append("phase1_baseline_declaration.status must be DECIDED")
        if not isinstance(baseline_id, str) or baseline_id not in registered:
            errors.append("phase1_baseline_declaration.artifact is not registered in families")
        else:
            baseline_artifact = registered[baseline_id]
            if baseline_artifact["status"] != "DECIDED":
                errors.append("phase1_baseline_declaration.artifact status is not DECIDED")

        baseline_ref = baseline.get("decision_reference")
        if (
            not isinstance(baseline_ref, str)
            or not DECISION_REFERENCE_RE.fullmatch(baseline_ref)
            or baseline_ref not in decision_registry
        ):
            errors.append(
                "phase1_baseline_declaration has missing, invalid, or unregistered decision_reference"
            )
        elif baseline_id in registered:
            scope = decision_registry[baseline_ref].get("applicable_scope", "")
            if baseline_id not in scope:
                errors.append(
                    "phase1_baseline_declaration decision_reference scope does not cover its artifact"
                )

        if not _valid_date(baseline.get("signed_on")):
            errors.append("phase1_baseline_declaration.signed_on must be a valid YYYY-MM-DD date")
        _validate_evidence_refs(
            baseline.get("evidence_refs"),
            "phase1_baseline_declaration.evidence_refs",
            errors,
        )
        _validate_signers(
            baseline.get("signers"),
            required_signatories,
            "phase1_baseline_declaration",
            errors,
            root,
            warnings,
        )

        if baseline_id in registered:
            artifact_record = registered[baseline_id]["record"]
            if artifact_record.get("decision_reference") != baseline_ref:
                errors.append(
                    "phase1_baseline_declaration decision_reference differs from artifact registration"
                )
            if artifact_record.get("signers") != baseline.get("signers"):
                errors.append(
                    "phase1_baseline_declaration signers differ from artifact registration"
                )

    canonical_current = policy.get("canonical_current_declaration")
    canonical_current_status = "UNDECLARED"
    if not _is_object(canonical_current):
        errors.append("canonical_current_declaration must be an object")
        canonical_current_status = "<invalid>"
    elif _check_keys(
        canonical_current, CANONICAL_CURRENT_KEYS, CANONICAL_CURRENT_KEYS,
        "canonical_current_declaration", errors
    ):
        cc_status = canonical_current.get("status")
        cc_artifact = canonical_current.get("artifact")
        cc_ref = canonical_current.get("decision_reference")
        if cc_status not in CANONICAL_CURRENT_ALLOWED_STATUSES:
            errors.append(
                "canonical_current_declaration.status must be one of: "
                + ", ".join(sorted(CANONICAL_CURRENT_ALLOWED_STATUSES))
            )
            canonical_current_status = "<invalid>"
        elif cc_status == "UNDECLARED":
            canonical_current_status = "UNDECLARED"
            if cc_artifact is not None:
                errors.append(
                    "canonical_current_declaration.artifact must be null while status is UNDECLARED"
                )
            if cc_ref is not None:
                errors.append(
                    "canonical_current_declaration.decision_reference must be null while status is UNDECLARED"
                )
        else:
            canonical_current_status = cc_artifact if isinstance(cc_artifact, str) else "<invalid>"
            if not isinstance(cc_artifact, str) or cc_artifact not in registered:
                errors.append("canonical_current_declaration.artifact is not registered in families")
            elif registered[cc_artifact]["status"] != "DECIDED":
                errors.append("canonical_current_declaration.artifact status must be DECIDED")
            elif registered[cc_artifact].get("lifecycle_state") != "ACTIVE":
                errors.append("canonical_current_declaration.artifact lifecycle_state must be ACTIVE")
            if (
                not isinstance(cc_ref, str)
                or not DECISION_REFERENCE_RE.fullmatch(cc_ref)
                or cc_ref not in decision_registry
            ):
                errors.append(
                    "canonical_current_declaration has missing, invalid, or unregistered decision_reference"
                )
            elif isinstance(cc_artifact, str) and cc_artifact in registered:
                scope = decision_registry[cc_ref].get("applicable_scope", "")
                if cc_artifact not in scope:
                    errors.append(
                        "canonical_current_declaration decision_reference scope does not cover its artifact"
                    )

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
                "successor_sha256", "compatibility_diff_ref",
                "migration_guide_ref", "conformance_vector_ref",
                "record_signature", "signers",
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
            if old_artifact.get("status") != "SUPERSEDED" or old_artifact.get("lifecycle_state") != "SUPERSEDED":
                errors.append(f"{where}.artifact must have status SUPERSEDED and lifecycle_state SUPERSEDED")
            if new_artifact.get("lifecycle_state") != "ACTIVE":
                errors.append(f"{where}.successor must have lifecycle_state ACTIVE")
            if old_id in superseded_ids:
                errors.append(f"artifact has more than one supersession record: {old_id}")
            superseded_ids.add(old_id)

        if not _valid_date(record.get("signed_on")):
            errors.append(f"{where}.signed_on must be a valid YYYY-MM-DD date")
        _validate_evidence_refs(record.get("evidence_refs"), f"{where}.evidence_refs", errors)

        triple_refs: list[str] = []
        for triple_field in (
            "compatibility_diff_ref",
            "migration_guide_ref",
            "conformance_vector_ref",
        ):
            raw_ref = record.get(triple_field)
            _validate_repository_ref(
                root,
                raw_ref,
                f"{where}.{triple_field}",
                errors,
                warnings,
                require_fragment=False,
                allow_external_unverified=False,
            )
            if isinstance(raw_ref, str) and raw_ref.strip():
                base_path = raw_ref.strip().partition("#")[0]
                triple_refs.append(Path(base_path).as_posix())
        if len(triple_refs) == 3 and len(set(triple_refs)) < 3:
            errors.append(
                f"{where} triple-evidence refs (compatibility_diff_ref, "
                "migration_guide_ref, conformance_vector_ref) must reference "
                "distinct repository artifacts"
            )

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
        if logical_id in superseded_ids and (
            artifact["status"] != "SUPERSEDED" or artifact.get("lifecycle_state") != "SUPERSEDED"
        ):
            errors.append(
                f"{logical_id} has a supersession record but status/lifecycle_state is not SUPERSEDED"
            )

    phase_scope = policy.get("phase_scope")
    phase_2_candidates: list[Any] = []
    if _check_keys(phase_scope, PHASE_SCOPE_KEYS, PHASE_SCOPE_KEYS, "phase_scope", errors):
        phase_1 = phase_scope.get("phase_1")
        if _check_keys(phase_1, PHASE_1_KEYS, PHASE_1_KEYS, "phase_scope.phase_1", errors):
            phase1_artifact = phase_1.get("baseline_artifact")
            phase_ref = phase_1.get("decision_reference")
            if phase1_artifact != baseline_id:
                errors.append("phase_scope.phase_1.baseline_artifact differs from phase1_baseline_declaration.artifact")
            if phase_ref != (
                baseline.get("decision_reference") if isinstance(baseline, dict) else None
            ):
                errors.append("phase_scope.phase_1.decision_reference differs from phase1_baseline_declaration")
            if phase_1.get("exclusive_decided_baseline") is not True:
                errors.append("phase_scope.phase_1.exclusive_decided_baseline must be true")
            if phase1_artifact not in registered:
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

    if (
        isinstance(phase_scope, dict)
        and isinstance(phase_scope.get("phase_1"), dict)
        and phase_scope["phase_1"].get("exclusive_decided_baseline") is True
    ):
        if decided_count != 1:
            errors.append(
                "exclusive Phase-1 baseline requires exactly one DECIDED artifact"
            )
        if baseline_id in registered and registered[baseline_id]["status"] != "DECIDED":
            errors.append("phase1_baseline_declaration does not identify a DECIDED artifact")

    return {
        "errors": errors,
        "warnings": warnings,
        "families": len(family_names),
        "artifacts": len(registered),
        "decided": decided_count,
        "phase1_baseline": baseline_id if isinstance(baseline_id, str) else "<none>",
        "phase1_baseline_status": (
            "DECIDED"
            if isinstance(baseline, dict) and baseline.get("status") == "DECIDED"
            else "<invalid>"
        ),
        "canonical_current": canonical_current_status,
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
    print(f"phase1_baseline={result['phase1_baseline']}")
    print(f"phase1_baseline_status={result['phase1_baseline_status']}")
    print(f"canonical_current={result['canonical_current']}")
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
