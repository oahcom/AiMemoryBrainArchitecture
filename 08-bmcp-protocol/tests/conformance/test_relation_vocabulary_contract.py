"""CM18-01 schema-level conformance tests.

These tests validate the normative schema and its declared invariants. They do
not claim to exercise a production graph runtime; authorization, registry
snapshot membership, transactional atomicity and graph reachability remain
runtime semantic gates.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Callable
from pathlib import Path

from contextlib import contextmanager
import re
import unittest
from jsonschema import Draft202012Validator, ValidationError


@contextmanager
def _raises(exc_type, match=None):
    try:
        yield
    except exc_type as exc:
        if match is not None and re.search(match, str(exc)) is None:
            raise AssertionError(
                f"Expected exception message matching {match!r}, got {str(exc)!r}"
            ) from exc
    else:
        raise AssertionError(f"Expected {exc_type.__name__} to be raised")


class _PytestShim:
    raises = staticmethod(_raises)


pytest = _PytestShim()

ROOT = Path(__file__).resolve().parents[3]
CONTRACT_PATH = (
    ROOT
    / "02-domain-model"
    / "relation-vocabulary-governance-and-provenance-dag-contract.md"
)
_SCHEMA_MATCH = re.search(
    r"### 7\.1 Machine-Readable JSON Schema \(Draft 2020-12\).*?```json\n(.*?)\n```",
    CONTRACT_PATH.read_text(encoding="utf-8"),
    re.DOTALL,
)
if _SCHEMA_MATCH is None:
    raise RuntimeError("CM18-01 JSON Schema block missing from canonical contract")
SCHEMA = json.loads(_SCHEMA_MATCH.group(1))
VALIDATOR = Draft202012Validator(SCHEMA)

ERROR_CODES = {
    "ERR_REL_PROV_UNREGISTERED_PREDICATE",
    "ERR_REL_PROV_RETIRED_PREDICATE_WRITE",
    "ERR_REL_PROV_DIRECTION_OR_TYPE_MISMATCH",
    "ERR_REL_PROV_UNAPPROVED_INVERSE_MATERIALIZATION",
    "ERR_REL_PROV_PAIRED_EDGE_TX_MISMATCH",
    "ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED",
    "ERR_REL_PROV_DAG_DEPTH_OR_BUDGET_EXCEEDED",
    "ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED",
    "ERR_REL_PROV_CORRUPTED_CYCLE_QUARANTINED",
}


def valid_entry(
    *,
    predicate_id: str = "core:part_of",
    graph_layer: str = "DOMAIN_RELATION",
    lifecycle_state: str = "ACTIVE",
) -> dict:
    return {
        "predicate_id": predicate_id,
        "registry_identity": {
            "registry_id": "aimba-domain-core",
            "namespace": "aimba.core.rel",
            "relation_type": "part_of",
            "semver": "1.0.0",
        },
        "graph_layer": graph_layer,
        "lifecycle_state": lifecycle_state,
        "canonical_direction": {
            "source_types": ["Entity"],
            "target_types": ["Entity"],
            "forward_label": "part_of",
        },
        "algebraic_properties": {
            "symmetric": False,
            "irreflexive": True,
            "transitive": False,
            "functional": False,
        },
        "cross_scope_policy": "DENY_CROSS_SCOPE",
        "conflict_group_id": "entity-containment",
        "allow_explicit_materialization": False,
    }


def valid_contract() -> dict:
    return {
        "registry_version": "2.0.0",
        "lifecycle_policy": {
            "allowed_transitions": [
                ["CANDIDATE", "ACTIVE"],
                ["ACTIVE", "DEPRECATED"],
                ["DEPRECATED", "RETIRED"],
            ],
            "retired_write_allowed": False,
            "retired_historical_read_allowed": True,
            "retired_reactivation_or_rebind_allowed": False,
        },
        "governance_caps": {
            "min_deprecation_window_days": 90,
            "max_extension_predicates_per_namespace": 128,
        },
        "entries": [valid_entry()],
        "edge_policy": {
            "default_storage_mode": "CANONICAL_SINGLE_EDGE",
            "materialized_predicates": [],
            "inverse_traversal_mode": "DERIVED_AT_QUERY_TIME",
            "max_derived_inverse_fanout": 500,
            "scope_isolation_proof": {
                "predicate_id": "core:part_of",
                "source_tenant_ref": "tenant-a",
                "target_tenant_ref": "tenant-a",
                "source_scope_ref": "scope-a",
                "target_scope_ref": "scope-a",
                "authorization_decision_ref": "authz-decision-001",
            },
        },
        "provenance_policy": {
            "graph_layer_isolation": {
                "provenance_layer_acyclic": True,
                "domain_layer_cycles_allowed": True,
                "mixed_layer_traversal_prohibited_in_forget": True,
            },
            "write_time_cycle_check": "STRICT_FAIL_CLOSED",
            "causal_epoch_order": "parent.causal_epoch < child.causal_epoch",
            "max_provenance_dag_depth": 32,
            "max_write_check_visited_nodes": 10000,
            "max_domain_traversal_depth": 6,
            "max_forget_cascade_nodes": 50000,
            "corrupted_cycle_quarantine_action": (
                "HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH"
            ),
        },
        "error_codes": sorted(ERROR_CODES),
    }


def registry_bindings_are_unique(entries: list[dict]) -> bool:
    predicate_ids = [entry["predicate_id"] for entry in entries]
    identities = [
        (
            entry["registry_identity"]["registry_id"],
            entry["registry_identity"]["namespace"],
            entry["registry_identity"]["relation_type"],
            entry["registry_identity"]["semver"],
        )
        for entry in entries
    ]
    return len(predicate_ids) == len(set(predicate_ids)) and len(identities) == len(
        set(identities)
    )


def materialization_is_registry_approved(contract: dict) -> bool:
    policy = contract["edge_policy"]
    for materialization in policy["materialized_predicates"]:
        matches = [
            entry
            for entry in contract["entries"]
            if entry["predicate_id"] == materialization["predicate_id"]
        ]
        if len(matches) != 1 or matches[0]["allow_explicit_materialization"] is not True:
            return False
    return bool(policy["materialized_predicates"])


def write_is_admitted(entries: list[dict], predicate_id: str) -> bool:
    matches = [entry for entry in entries if entry["predicate_id"] == predicate_id]
    return len(matches) == 1 and matches[0]["lifecycle_state"] in {
        "ACTIVE",
        "DEPRECATED",
    }


def symmetric_types_match(entry: dict) -> bool:
    direction = entry["canonical_direction"]
    return not entry["algebraic_properties"]["symmetric"] or set(
        direction["source_types"]
    ) == set(direction["target_types"])


ATTESTATION_PROTOCOL_VERSION = "cm18-grant-hmac-sha256-v1"
MAX_REVOCATION_STALENESS_CAP_MS = 60_000
_TEST_POLICY_VERIFIER_KEY = b"aimba-stage1-contract-test-policy-verifier-key-v1"
_TEST_SECONDARY_ISSUER_KEY = b"aimba-stage1-contract-test-secondary-issuer-key-v1"
TRUSTED_ISSUER_KEYS: dict[str, dict[str, bytes]] = {
    "policy-engine:aimba-authz-v1": {
        "authz-k1": _TEST_POLICY_VERIFIER_KEY,
        "authz-k0-revoked": b"aimba-stage1-contract-test-revoked-key-v0",
    },
    "policy-engine:aimba-authz-secondary-v1": {
        "secondary-k1": _TEST_SECONDARY_ISSUER_KEY,
    },
}
TRUSTED_POLICY_ISSUERS = frozenset(TRUSTED_ISSUER_KEYS.keys())
DEFAULT_REVOKED_KEY_IDS = frozenset({"authz-k0-revoked"})


def compute_grant_attestation_mac(
    record: dict, *, signing_key: bytes = _TEST_POLICY_VERIFIER_KEY
) -> str:
    payload = {k: v for k, v in record.items() if k != "attestation_mac"}
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hmac.new(signing_key, canonical, hashlib.sha256).hexdigest()


def valid_grant_verification(
    *,
    grant_ref: str = "share-grant-001",
    issuer_ref: str = "policy-engine:aimba-authz-v1",
    key_id: str = "authz-k1",
    principal_ref: str = "principal:agent-reader-01",
    predicate_id: str = "core:part_of",
    source_tenant_ref: str = "tenant-a",
    target_tenant_ref: str = "tenant-a",
    source_scope_ref: str = "scope-a",
    target_scope_ref: str = "scope-b",
    permitted_operation: str = "READ",
    issued_at_epoch_ms: int | None = None,
    expires_at_epoch_ms: int | None = None,
    revocation_checked_at_epoch_ms: int | None = None,
    max_revocation_staleness_ms: int = 30_000,
    signing_key: bytes | None = None,
) -> dict:
    now_ms = int(time.time() * 1000)
    eff_issued = (now_ms - 60_000) if issued_at_epoch_ms is None else issued_at_epoch_ms
    eff_expires = (now_ms + 3_600_000) if expires_at_epoch_ms is None else expires_at_epoch_ms
    eff_rev_checked = (
        max(now_ms, eff_issued)
        if revocation_checked_at_epoch_ms is None
        else revocation_checked_at_epoch_ms
    )
    resolved_key = (
        signing_key
        if signing_key is not None
        else TRUSTED_ISSUER_KEYS.get(issuer_ref, {}).get(key_id, _TEST_POLICY_VERIFIER_KEY)
    )
    record = {
        "attestation_protocol_version": ATTESTATION_PROTOCOL_VERSION,
        "grant_ref": grant_ref,
        "issuer_ref": issuer_ref,
        "key_id": key_id,
        "principal_ref": principal_ref,
        "predicate_id": predicate_id,
        "source_tenant_ref": source_tenant_ref,
        "target_tenant_ref": target_tenant_ref,
        "source_scope_ref": source_scope_ref,
        "target_scope_ref": target_scope_ref,
        "permitted_operation": permitted_operation,
        "issued_at_epoch_ms": eff_issued,
        "expires_at_epoch_ms": eff_expires,
        "revocation_checked_at_epoch_ms": eff_rev_checked,
        "max_revocation_staleness_ms": max_revocation_staleness_ms,
        "decision_freshness_verified": True,
        "revocation_checked": True,
        "revoked": False,
    }
    record["attestation_mac"] = compute_grant_attestation_mac(record, signing_key=resolved_key)
    return record


def make_live_revocation_lookup(
    revoked_grant_refs: frozenset[str] = frozenset(), *, snapshot_age_ms: int = 0
) -> Callable[[str, int], tuple[bool, int]]:
    """Build an authoritative live revocation lookup returning (is_revoked, checked_at_epoch_ms)."""
    return lambda grant_ref, now_ms: (grant_ref in revoked_grant_refs, now_ms - snapshot_age_ms)


def validate_relation_vocabulary_contract(
    contract: dict,
    predicate_id: str,
    *,
    operation: str = "READ",
    caller_principal_ref: str = "principal:agent-reader-01",
    trusted_issuers: frozenset[str] = TRUSTED_POLICY_ISSUERS,
    issuer_keys: dict[str, dict[str, bytes]] = TRUSTED_ISSUER_KEYS,
    revoked_key_ids: frozenset[str] = DEFAULT_REVOKED_KEY_IDS,
    live_revocation_lookup: Callable[[str, int], tuple[bool, int]] | None = None,
    now_epoch_ms: int | None = None,
) -> None:
    """Authoritative contract validation entry point combining JSON Schema and semantic invariants."""
    VALIDATOR.validate(contract)
    if not isinstance(predicate_id, str) or not predicate_id.strip():
        raise ValueError("operation predicate_id is required and cannot be omitted")
    if operation not in {"READ", "WRITE", "TRAVERSE"}:
        raise ValueError(f"unsupported operation: {operation}")
    if not registry_bindings_are_unique(contract["entries"]):
        raise ValueError("duplicate predicate_id or registry_identity binding")
    for entry in contract["entries"]:
        if not symmetric_types_match(entry):
            raise ValueError(
                f"symmetric predicate {entry['predicate_id']} requires equal source_types and target_types sets"
            )
    if contract["edge_policy"]["materialized_predicates"] and not materialization_is_registry_approved(contract):
        raise ValueError("materialized predicate is not registry-approved")
    proof = contract["edge_policy"]["scope_isolation_proof"]
    bound_predicate_id = proof["predicate_id"]
    if predicate_id != bound_predicate_id:
        raise ValueError("scope_isolation_proof predicate_id mismatch")
    matches = [
        entry
        for entry in contract["entries"]
        if entry["predicate_id"] == bound_predicate_id
    ]
    if len(matches) != 1:
        raise ValueError(
            f"scope_isolation_proof references unregistered or ambiguous predicate_id: {bound_predicate_id}"
        )
    bound_entry = matches[0]
    if bound_entry["lifecycle_state"] == "RETIRED" and operation == "WRITE":
        raise ValueError(f"writes using RETIRED predicate {bound_predicate_id} are denied")
    if proof["source_tenant_ref"] != proof["target_tenant_ref"]:
        raise ValueError("cross-tenant relation edges are unconditionally denied")
    if proof["source_scope_ref"] != proof["target_scope_ref"]:
        if bound_entry["cross_scope_policy"] != "EXPLICIT_SHARED_AUTH_ONLY":
            raise ValueError(
                f"cross-scope relation denied for {bound_predicate_id} under DENY_CROSS_SCOPE"
            )
        verification = proof.get("explicit_sharing_grant_verification")
        if (
            not proof.get("cross_scope_authorized")
            or not proof.get("explicit_sharing_grant_ref")
            or not isinstance(verification, dict)
        ):
            raise ValueError("cross-scope relation requires verified explicit sharing authorization proof")
        effective_now_ms = int(time.time() * 1000) if now_epoch_ms is None else now_epoch_ms
        if not isinstance(effective_now_ms, int) or isinstance(effective_now_ms, bool) or effective_now_ms <= 0:
            raise ValueError("now_epoch_ms must be a positive integer epoch timestamp")
        if verification["issued_at_epoch_ms"] >= verification["expires_at_epoch_ms"]:
            raise ValueError("explicit sharing grant validity window is inverted")
        if verification["issued_at_epoch_ms"] > effective_now_ms:
            raise ValueError("explicit sharing grant is not yet valid")
        if effective_now_ms >= verification["expires_at_epoch_ms"]:
            raise ValueError("explicit sharing grant is expired")
        if verification["permitted_operation"] != operation:
            raise ValueError("explicit sharing grant operation mismatch")
        if verification["attestation_protocol_version"] != ATTESTATION_PROTOCOL_VERSION:
            raise ValueError("explicit sharing grant attestation_protocol_version unsupported")
        rev_checked_at = verification["revocation_checked_at_epoch_ms"]
        max_staleness = verification["max_revocation_staleness_ms"]
        if max_staleness < 0 or max_staleness > MAX_REVOCATION_STALENESS_CAP_MS:
            raise ValueError("explicit sharing grant max_revocation_staleness_ms exceeds cap")
        if rev_checked_at < verification["issued_at_epoch_ms"]:
            raise ValueError("explicit sharing grant revocation check precedes issuance")
        if rev_checked_at > effective_now_ms:
            raise ValueError("explicit sharing grant revocation_checked_at_epoch_ms is in the future")
        if effective_now_ms - rev_checked_at > max_staleness:
            raise ValueError("explicit sharing grant revocation check is stale")
        issuer_ref = verification["issuer_ref"]
        key_id = verification["key_id"]
        if issuer_ref not in trusted_issuers or issuer_ref not in issuer_keys:
            raise ValueError("explicit sharing grant issuer is not trusted")
        if key_id in revoked_key_ids:
            raise ValueError("explicit sharing grant key_id is revoked")
        bound_key = issuer_keys[issuer_ref].get(key_id)
        if bound_key is None:
            raise ValueError("explicit sharing grant key_id is not bound to issuer")
        if verification["principal_ref"] != caller_principal_ref:
            raise ValueError("explicit sharing grant principal mismatch")
        if verification["grant_ref"] != proof["explicit_sharing_grant_ref"]:
            raise ValueError("explicit sharing grant_ref mismatch")
        if verification["predicate_id"] != bound_predicate_id:
            raise ValueError("explicit sharing grant predicate_id mismatch")
        for endpoint_key in (
            "source_tenant_ref",
            "target_tenant_ref",
            "source_scope_ref",
            "target_scope_ref",
        ):
            if verification[endpoint_key] != proof[endpoint_key]:
                raise ValueError(f"explicit sharing grant {endpoint_key} mismatch")
        expected_mac = compute_grant_attestation_mac(verification, signing_key=bound_key)
        if not hmac.compare_digest(verification["attestation_mac"], expected_mac):
            raise ValueError("explicit sharing grant attestation_mac verification failed")
        if live_revocation_lookup is None or not callable(live_revocation_lookup):
            raise ValueError("live authoritative revocation lookup is required and cannot be omitted")
        try:
            live_result = live_revocation_lookup(verification["grant_ref"], effective_now_ms)
        except Exception as exc:
            raise ValueError(f"live revocation lookup unavailable: {exc}") from exc
        if not isinstance(live_result, tuple) or len(live_result) != 2:
            raise ValueError("live revocation lookup returned unverifiable result")
        is_revoked, live_checked_at_ms = live_result
        if not isinstance(is_revoked, bool) or not isinstance(live_checked_at_ms, int) or isinstance(live_checked_at_ms, bool) or live_checked_at_ms <= 0:
            raise ValueError("live revocation lookup returned unverifiable result")
        if live_checked_at_ms > effective_now_ms:
            raise ValueError("live revocation snapshot timestamp is in the future")
        if effective_now_ms - live_checked_at_ms > max_staleness:
            raise ValueError("live revocation snapshot is stale")
        if live_checked_at_ms < verification["issued_at_epoch_ms"]:
            raise ValueError("live revocation snapshot precedes grant issuance")
        if is_revoked:
            raise ValueError("explicit sharing grant was revoked after issuance")


def test_gate_cm18_01_01_schema_and_registry_vocabulary() -> None:
    Draft202012Validator.check_schema(SCHEMA)
    contract = valid_contract()
    VALIDATOR.validate(contract)
    assert contract["lifecycle_policy"]["retired_write_allowed"] is False
    bad_lifecycle = valid_contract()
    bad_lifecycle["lifecycle_policy"]["allowed_transitions"].append(
        ["RETIRED", "ACTIVE"]
    )
    with pytest.raises(ValidationError):
        VALIDATOR.validate(bad_lifecycle)

    # P1-03: RETIRED predicates allow historical read-only resolution, reject writes, and forbid reactivation/rebind.
    assert contract["lifecycle_policy"]["retired_historical_read_allowed"] is True
    assert contract["lifecycle_policy"]["retired_reactivation_or_rebind_allowed"] is False
    bad_retired_read = valid_contract()
    bad_retired_read["lifecycle_policy"]["retired_historical_read_allowed"] = False
    with pytest.raises(ValidationError):
        VALIDATOR.validate(bad_retired_read)
    bad_retired_reactivate = valid_contract()
    bad_retired_reactivate["lifecycle_policy"]["retired_reactivation_or_rebind_allowed"] = True
    with pytest.raises(ValidationError):
        VALIDATOR.validate(bad_retired_reactivate)
    retired_contract = valid_contract()
    retired_contract["entries"] = [valid_entry(lifecycle_state="RETIRED")]
    validate_relation_vocabulary_contract(retired_contract, predicate_id="core:part_of", operation="READ")
    with pytest.raises(ValueError, match="RETIRED"):
        validate_relation_vocabulary_contract(retired_contract, predicate_id="core:part_of", operation="WRITE")

    entry = contract["entries"][0]
    assert entry["predicate_id"] == "core:part_of"
    assert entry["registry_identity"]["namespace"] == "aimba.core.rel"
    assert entry["registry_identity"]["relation_type"] == "part_of"
    assert entry["registry_identity"]["semver"] == "1.0.0"
    assert write_is_admitted(contract["entries"], "core:part_of")
    assert not write_is_admitted(contract["entries"], "core:missing")
    retired = valid_entry(lifecycle_state="RETIRED")
    assert not write_is_admitted([retired], "core:part_of")

    extension = valid_entry(
        predicate_id="ext.acme_pack:owns",
        lifecycle_state="CANDIDATE",
    )
    extension["registry_identity"].update(
        namespace="ext.acme.pack",
        relation_type="owns",
    )
    contract["entries"].append(extension)
    VALIDATOR.validate(contract)
    assert registry_bindings_are_unique(contract["entries"])
    duplicate_identity = valid_entry(predicate_id="core:another_alias")
    contract["entries"].append(duplicate_identity)
    assert not registry_bindings_are_unique(contract["entries"])

    for invalid_id in (
        "CORE:part_of",
        "core:Part_of",
        "core:p",
        "ext.Acme:owns",
        "unknown:part_of",
        "core:part-of",
    ):
        bad = valid_contract()
        bad["entries"][0]["predicate_id"] = invalid_id
        with pytest.raises(ValidationError):
            VALIDATOR.validate(bad)

    for invalid_semver in ("2.0", "01.2.3", "2.0.0-01", "1.2.3-alpha.01"):
        bad_semver = valid_contract()
        bad_semver["registry_version"] = invalid_semver
        with pytest.raises(ValidationError):
            VALIDATOR.validate(bad_semver)

    for ok_semver in ("2.0.0-alpha.1", "2.0.0-0", "2.0.0-rc.1+build.001"):
        good_semver = valid_contract()
        good_semver["registry_version"] = ok_semver
        validate_relation_vocabulary_contract(good_semver, predicate_id="core:part_of")


def test_gate_cm18_01_02_canonical_single_edge_and_inverse_query() -> None:
    contract = valid_contract()
    policy = contract["edge_policy"]
    assert policy["default_storage_mode"] == "CANONICAL_SINGLE_EDGE"
    assert policy["inverse_traversal_mode"] == "DERIVED_AT_QUERY_TIME"
    assert policy["materialized_predicates"] == []

    symmetric = valid_entry(predicate_id="core:related_to")
    symmetric["algebraic_properties"]["symmetric"] = True
    symmetric["canonical_direction"]["target_types"] = ["Account"]
    contract["entries"] = [symmetric]
    contract["edge_policy"]["scope_isolation_proof"]["predicate_id"] = "core:related_to"
    with pytest.raises(ValueError, match="symmetric predicate"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:related_to")
    symmetric["canonical_direction"]["target_types"] = ["Entity"]
    validate_relation_vocabulary_contract(contract, predicate_id="core:related_to")

    # The canonical orientation is an ordered pair, not two stored rows.
    source_id, target_id = sorted(("node-z", "node-a"))
    assert (source_id, target_id) == ("node-a", "node-z")
    assert source_id != target_id


def test_gate_cm18_01_03_materialized_inverse_requires_atomic_pair() -> None:
    contract = valid_contract()
    policy = contract["edge_policy"]
    policy["materialized_predicates"] = [
        {
            "predicate_id": "core:part_of",
            "storage_mode": "PAIRED_MATERIALIZED_EDGE",
        }
    ]
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)

    policy["materialized_predicates"][0]["paired_edge_tx_invariant"] = {
        "atomic_tx_group_id": "tx-group-001",
        "forget_cascade_coupled": True,
    }
    VALIDATOR.validate(contract)
    assert not materialization_is_registry_approved(contract)
    contract["entries"][0]["allow_explicit_materialization"] = True
    assert materialization_is_registry_approved(contract)

    policy["materialized_predicates"][0]["paired_edge_tx_invariant"][
        "forget_cascade_coupled"
    ] = False
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)

    policy["materialized_predicates"][0]["paired_edge_tx_invariant"][
        "forget_cascade_coupled"
    ] = True
    policy["materialized_predicates"][0]["paired_edge_tx_invariant"].pop(
        "atomic_tx_group_id"
    )
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)


def test_gate_cm18_01_04_provenance_is_acyclic_and_layer_isolated() -> None:
    contract = valid_contract()
    policy = contract["provenance_policy"]
    assert policy["write_time_cycle_check"] == "STRICT_FAIL_CLOSED"
    assert policy["causal_epoch_order"] == (
        "parent.causal_epoch < child.causal_epoch"
    )
    assert policy["graph_layer_isolation"] == {
        "provenance_layer_acyclic": True,
        "domain_layer_cycles_allowed": True,
        "mixed_layer_traversal_prohibited_in_forget": True,
    }

    provenance_entry = valid_entry(
        predicate_id="core:derived_from",
        graph_layer="PROVENANCE_LINEAGE",
    )
    provenance_entry["algebraic_properties"].update(
        symmetric=False,
        irreflexive=True,
    )
    contract["entries"] = [provenance_entry]
    VALIDATOR.validate(contract)

    provenance_entry["algebraic_properties"]["symmetric"] = True
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)

    provenance_entry["algebraic_properties"]["symmetric"] = False
    provenance_entry["algebraic_properties"]["irreflexive"] = False
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)


def test_gate_cm18_01_05_scope_proof_and_all_budgets_are_bounded() -> None:
    contract = valid_contract()
    proof = contract["edge_policy"]["scope_isolation_proof"]
    assert proof["source_tenant_ref"] == proof["target_tenant_ref"]
    assert proof["source_scope_ref"] == proof["target_scope_ref"]

    def scope_proof_passes(value: dict) -> bool:
        return (
            value["source_tenant_ref"] == value["target_tenant_ref"]
            and value["source_scope_ref"] == value["target_scope_ref"]
        )

    assert scope_proof_passes(proof)

    validate_relation_vocabulary_contract(contract, predicate_id="core:part_of")

    # P1-01: Omitting or passing empty/None operation predicate_id fails closed.
    with pytest.raises(TypeError):
        validate_relation_vocabulary_contract(contract)  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="operation predicate_id is required"):
        validate_relation_vocabulary_contract(contract, predicate_id="")

    # Cross-tenant edges are unconditionally denied.
    cross_tenant = valid_contract()
    cross_tenant["edge_policy"]["scope_isolation_proof"]["target_tenant_ref"] = "tenant-b"
    with pytest.raises(ValueError, match="cross-tenant"):
        validate_relation_vocabulary_contract(cross_tenant, predicate_id="core:part_of")

    # Default DENY_CROSS_SCOPE rejects cross-scope edges even within the same tenant.
    cross_scope_default = valid_contract()
    cross_scope_default["edge_policy"]["scope_isolation_proof"]["target_scope_ref"] = "scope-b"
    with pytest.raises(ValueError, match="DENY_CROSS_SCOPE"):
        validate_relation_vocabulary_contract(cross_scope_default, predicate_id="core:part_of")

    # EXPLICIT_SHARED_AUTH_ONLY fails closed when explicit sharing authorization or verification record is missing.
    cross_scope_missing_grant = valid_contract()
    cross_scope_missing_grant["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    cross_scope_missing_grant["edge_policy"]["scope_isolation_proof"]["target_scope_ref"] = "scope-b"
    cross_scope_missing_grant["edge_policy"]["scope_isolation_proof"]["cross_scope_authorized"] = True
    with pytest.raises(ValidationError):
        validate_relation_vocabulary_contract(cross_scope_missing_grant, predicate_id="core:part_of")

    cross_scope_missing_verification = valid_contract()
    cross_scope_missing_verification["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    cross_scope_missing_verification["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-001",
        }
    )
    with pytest.raises(ValidationError):
        validate_relation_vocabulary_contract(cross_scope_missing_verification, predicate_id="core:part_of")

    # EXPLICIT_SHARED_AUTH_ONLY succeeds when same-tenant and verified explicit sharing grant + dual-endpoint proof are present.
    cross_scope_ok = valid_contract()
    cross_scope_ok["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    cross_scope_ok["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-001",
            "explicit_sharing_grant_verification": valid_grant_verification(),
        }
    )
    validate_relation_vocabulary_contract(
        cross_scope_ok, predicate_id="core:part_of", operation="READ", live_revocation_lookup=make_live_revocation_lookup()
    )

    # P1-02: Expired (including stale post-2023 grants under default wall clock), revoked, or operation-mismatched grants fail closed.
    expired_grant = valid_contract()
    expired_grant["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    expired_grant["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-exp-2025",
            "explicit_sharing_grant_verification": valid_grant_verification(
                grant_ref="share-grant-exp-2025",
                issued_at_epoch_ms=1_749_990_000_000,
                expires_at_epoch_ms=1_750_000_000_000,
            ),
        }
    )
    with pytest.raises(ValueError, match="expired"):
        validate_relation_vocabulary_contract(expired_grant, predicate_id="core:part_of", operation="READ")

    revoked_grant = valid_contract()
    revoked_grant["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    revoked_ver = valid_grant_verification()
    revoked_ver["revoked"] = True
    revoked_grant["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-rev",
            "explicit_sharing_grant_verification": revoked_ver,
        }
    )
    with pytest.raises(ValidationError):
        validate_relation_vocabulary_contract(revoked_grant, predicate_id="core:part_of", operation="READ")

    with pytest.raises(ValueError, match="operation mismatch"):
        validate_relation_vocabulary_contract(cross_scope_ok, predicate_id="core:part_of", operation="WRITE")

    # Mixed-policy registry: DENY_CROSS_SCOPE predicate MUST NOT inherit EXPLICIT_SHARED_AUTH_ONLY or reuse another predicate's proof.
    mixed = valid_contract()
    shareable = valid_entry(predicate_id="core:shareable")
    shareable["registry_identity"]["relation_type"] = "shareable"
    shareable["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    private_only = valid_entry(predicate_id="core:private_only")
    private_only["registry_identity"]["relation_type"] = "private_only"
    private_only["cross_scope_policy"] = "DENY_CROSS_SCOPE"
    mixed["entries"] = [shareable, private_only]
    # P2-01: Future-issued (not-yet-valid) grant fails closed.
    future_ms = int(time.time() * 1000) + 600_000
    not_yet_valid = valid_contract()
    not_yet_valid["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    not_yet_valid["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-future",
            "explicit_sharing_grant_verification": valid_grant_verification(
                grant_ref="share-grant-future",
                issued_at_epoch_ms=future_ms,
                expires_at_epoch_ms=future_ms + 3_600_000,
            ),
        }
    )
    with pytest.raises(ValueError, match="not yet valid"):
        validate_relation_vocabulary_contract(not_yet_valid, predicate_id="core:part_of", operation="READ")

    # P1 adversarial tests: untrusted issuer, mismatched principal, forged/tampered attestation_mac fail closed.
    forged_issuer = valid_contract()
    forged_issuer["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    forged_issuer["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-evil-iss",
            "explicit_sharing_grant_verification": valid_grant_verification(
                grant_ref="share-grant-evil-iss",
                issuer_ref="attacker:self-issued",
            ),
        }
    )
    with pytest.raises(ValueError, match="issuer is not trusted"):
        validate_relation_vocabulary_contract(forged_issuer, predicate_id="core:part_of", operation="READ")

    with pytest.raises(ValueError, match="principal mismatch"):
        validate_relation_vocabulary_contract(
            cross_scope_ok,
            predicate_id="core:part_of",
            operation="READ",
            caller_principal_ref="principal:other-caller",
        )

    tampered_mac = valid_contract()
    tampered_mac["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    bad_ver = valid_grant_verification(grant_ref="share-grant-tamper")
    bad_ver["attestation_mac"] = "0" * 64
    tampered_mac["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-tamper",
            "explicit_sharing_grant_verification": bad_ver,
        }
    )
    with pytest.raises(ValueError, match="attestation_mac"):
        validate_relation_vocabulary_contract(tampered_mac, predicate_id="core:part_of", operation="READ")

    mixed["edge_policy"]["scope_isolation_proof"].update(
        {
            "predicate_id": "core:private_only",
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-002",
            "explicit_sharing_grant_verification": valid_grant_verification(
                grant_ref="share-grant-002",
                predicate_id="core:private_only",
            ),
        }
    )
    with pytest.raises(ValueError, match="DENY_CROSS_SCOPE"):
        validate_relation_vocabulary_contract(mixed, predicate_id="core:private_only")

    mixed["edge_policy"]["scope_isolation_proof"].update(
        {
            "predicate_id": "core:shareable",
            "explicit_sharing_grant_ref": "share-grant-003",
            "explicit_sharing_grant_verification": valid_grant_verification(
                grant_ref="share-grant-003",
                predicate_id="core:shareable",
            ),
        }
    )
    # P1-01 regression: operation on core:private_only cannot substitute proof bound to core:shareable.
    with pytest.raises(ValueError, match="predicate_id mismatch"):
        validate_relation_vocabulary_contract(mixed, predicate_id="core:private_only")
    validate_relation_vocabulary_contract(mixed, predicate_id="core:shareable", live_revocation_lookup=make_live_revocation_lookup())

    # P1 replay regression: grant issued for core:shareable -> scope-b CANNOT be replayed for core:shareable_b or scope-c.
    shareable_b = valid_entry(predicate_id="core:shareable_b")
    shareable_b["registry_identity"]["relation_type"] = "shareable_b"
    shareable_b["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    mixed["entries"].append(shareable_b)
    mixed["edge_policy"]["scope_isolation_proof"]["predicate_id"] = "core:shareable_b"
    with pytest.raises(ValueError, match="grant predicate_id mismatch"):
        validate_relation_vocabulary_contract(mixed, predicate_id="core:shareable_b")

    mixed["edge_policy"]["scope_isolation_proof"]["predicate_id"] = "core:shareable"
    mixed["edge_policy"]["scope_isolation_proof"]["target_scope_ref"] = "scope-c"
    with pytest.raises(ValueError, match="target_scope_ref mismatch"):
        validate_relation_vocabulary_contract(mixed, predicate_id="core:shareable")

    # Unregistered predicate in scope_isolation_proof fails closed.
    unregistered_proof = valid_contract()
    unregistered_proof["edge_policy"]["scope_isolation_proof"]["predicate_id"] = "core:nonexistent"
    with pytest.raises(ValueError, match="unregistered or ambiguous"):
        validate_relation_vocabulary_contract(unregistered_proof, predicate_id="core:nonexistent")

    budgets = {
        "max_derived_inverse_fanout": contract["edge_policy"][
            "max_derived_inverse_fanout"
        ],
        **{
            key: value
            for key, value in contract["provenance_policy"].items()
            if key.startswith("max_")
        },
    }
    assert all(isinstance(value, int) and value > 0 for value in budgets.values())

    schema_defs = SCHEMA["$defs"]
    cross_scope_prop = schema_defs["relationVocabularyEntry"]["properties"]["cross_scope_policy"]
    assert cross_scope_prop["default"] == "DENY_CROSS_SCOPE"
    assert cross_scope_prop["enum"] == ["DENY_CROSS_SCOPE", "EXPLICIT_SHARED_AUTH_ONLY"]
    for name in (
        "min_deprecation_window_days",
        "max_extension_predicates_per_namespace",
    ):
        assert (
            schema_defs["governanceCaps"]["properties"][name][
                "x-calibration-status"
            ]
            == "TO_VALIDATE"
        )
    assert (
        schema_defs["edgePolicy"]["properties"]["max_derived_inverse_fanout"][
            "x-calibration-status"
        ]
        == "TO_VALIDATE"
    )
    for name in (
        "max_provenance_dag_depth",
        "max_write_check_visited_nodes",
        "max_domain_traversal_depth",
        "max_forget_cascade_nodes",
    ):
        assert (
            schema_defs["provenancePolicy"]["properties"][name][
                "x-calibration-status"
            ]
            == "TO_VALIDATE"
        )


def test_gate_cm18_01_06_corrupted_cycle_quarantine_and_error_taxonomy() -> None:
    contract = valid_contract()
    policy = contract["provenance_policy"]
    assert policy["corrupted_cycle_quarantine_action"] == (
        "HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH"
    )
    assert set(contract["error_codes"]) == ERROR_CODES

    policy["corrupted_cycle_quarantine_action"] = "TRUNCATE_AND_CONTINUE"
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)

    contract = valid_contract()
    contract["error_codes"].remove("ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED")
    with pytest.raises(ValidationError):
        VALIDATOR.validate(contract)


def test_gate_cm18_01_07_revocation_freshness_key_lifecycle_and_conformance_vector() -> None:
    now_ms = int(time.time() * 1000)

    def _shareable_contract(verification: dict) -> dict:
        c = valid_contract()
        c["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
        c["edge_policy"]["scope_isolation_proof"] = {
            "predicate_id": "core:part_of",
            "source_tenant_ref": "tenant-a",
            "target_tenant_ref": "tenant-a",
            "source_scope_ref": "scope-a",
            "target_scope_ref": "scope-b",
            "authorization_decision_ref": "authz-decision-rev-001",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": verification["grant_ref"],
            "explicit_sharing_grant_verification": verification,
        }
        return c

    # 1. Mandatory fail-closed live revocation introspection: omitted/unavailable/unverifiable/stale/future/revoked MUST fail.
    valid_rec = valid_grant_verification(
        issued_at_epoch_ms=now_ms - 10_000,
        expires_at_epoch_ms=now_ms + 300_000,
        revocation_checked_at_epoch_ms=now_ms - 1_000,
    )
    contract = _shareable_contract(valid_rec)
    with pytest.raises(ValueError, match="live authoritative revocation lookup is required"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms)
    with pytest.raises(ValueError, match="live revocation lookup unavailable"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=lambda _g, _t: (_ for _ in ()).throw(RuntimeError("store offline")))
    with pytest.raises(ValueError, match="unverifiable result"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=lambda _g, _t: None)  # type: ignore[arg-type,return-value]
    with pytest.raises(ValueError, match="precedes grant issuance"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=make_live_revocation_lookup(snapshot_age_ms=20_000))
    with pytest.raises(ValueError, match="live revocation snapshot is stale"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=make_live_revocation_lookup(snapshot_age_ms=45_000))
    with pytest.raises(ValueError, match="live revocation snapshot timestamp is in the future"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=make_live_revocation_lookup(snapshot_age_ms=-5_000))
    validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=make_live_revocation_lookup())
    with pytest.raises(ValueError, match="revoked after issuance"):
        validate_relation_vocabulary_contract(contract, predicate_id="core:part_of", now_epoch_ms=now_ms, live_revocation_lookup=make_live_revocation_lookup(frozenset({"share-grant-001"})))

    # 2. Stale revocation check exceeds max_revocation_staleness_ms -> fail closed.
    stale_rec = valid_grant_verification(
        issued_at_epoch_ms=now_ms - 120_000,
        expires_at_epoch_ms=now_ms + 300_000,
        revocation_checked_at_epoch_ms=now_ms - 45_000,
        max_revocation_staleness_ms=30_000,
    )
    with pytest.raises(ValueError, match="revocation check is stale"):
        validate_relation_vocabulary_contract(
            _shareable_contract(stale_rec), predicate_id="core:part_of", now_epoch_ms=now_ms
        )

    # 3. Future revocation_checked_at_epoch_ms -> fail closed.
    future_rev_rec = valid_grant_verification(
        issued_at_epoch_ms=now_ms - 10_000,
        expires_at_epoch_ms=now_ms + 300_000,
        revocation_checked_at_epoch_ms=now_ms + 5_000,
    )
    with pytest.raises(ValueError, match="in the future"):
        validate_relation_vocabulary_contract(
            _shareable_contract(future_rev_rec), predicate_id="core:part_of", now_epoch_ms=now_ms
        )

    # 4. Cross-issuer key confusion (secondary issuer key used with primary issuer_ref) -> fail closed.
    confused_rec = valid_grant_verification(
        issuer_ref="policy-engine:aimba-authz-v1",
        key_id="secondary-k1",
        signing_key=_TEST_SECONDARY_ISSUER_KEY,
        issued_at_epoch_ms=now_ms - 10_000,
        expires_at_epoch_ms=now_ms + 300_000,
        revocation_checked_at_epoch_ms=now_ms,
    )
    with pytest.raises(ValueError, match="key_id is not bound to issuer"):
        validate_relation_vocabulary_contract(
            _shareable_contract(confused_rec), predicate_id="core:part_of", now_epoch_ms=now_ms
        )

    # 5. Revoked key_id -> fail closed.
    revoked_key_rec = valid_grant_verification(
        issuer_ref="policy-engine:aimba-authz-v1",
        key_id="authz-k0-revoked",
        issued_at_epoch_ms=now_ms - 10_000,
        expires_at_epoch_ms=now_ms + 300_000,
        revocation_checked_at_epoch_ms=now_ms,
    )
    with pytest.raises(ValueError, match="key_id is revoked"):
        validate_relation_vocabulary_contract(
            _shareable_contract(revoked_key_rec), predicate_id="core:part_of", now_epoch_ms=now_ms
        )

    # 6. Deterministic cm18-grant-hmac-sha256-v1 conformance vector.
    vector_record = {
        "attestation_protocol_version": ATTESTATION_PROTOCOL_VERSION,
        "decision_freshness_verified": True,
        "expires_at_epoch_ms": 1_800_003_600_000,
        "grant_ref": "share-grant-vector-01",
        "issued_at_epoch_ms": 1_800_000_000_000,
        "issuer_ref": "policy-engine:aimba-authz-v1",
        "key_id": "authz-k1",
        "max_revocation_staleness_ms": 30_000,
        "permitted_operation": "READ",
        "predicate_id": "core:part_of",
        "principal_ref": "principal:agent-reader-01",
        "revocation_checked": True,
        "revocation_checked_at_epoch_ms": 1_800_000_050_000,
        "revoked": False,
        "source_scope_ref": "scope-a",
        "source_tenant_ref": "tenant-a",
        "target_scope_ref": "scope-b",
        "target_tenant_ref": "tenant-a",
    }
    expected_canonical = (
        '{"attestation_protocol_version":"cm18-grant-hmac-sha256-v1",'
        '"decision_freshness_verified":true,'
        '"expires_at_epoch_ms":1800003600000,'
        '"grant_ref":"share-grant-vector-01",'
        '"issued_at_epoch_ms":1800000000000,'
        '"issuer_ref":"policy-engine:aimba-authz-v1",'
        '"key_id":"authz-k1",'
        '"max_revocation_staleness_ms":30000,'
        '"permitted_operation":"READ",'
        '"predicate_id":"core:part_of",'
        '"principal_ref":"principal:agent-reader-01",'
        '"revocation_checked":true,'
        '"revocation_checked_at_epoch_ms":1800000050000,'
        '"revoked":false,'
        '"source_scope_ref":"scope-a",'
        '"source_tenant_ref":"tenant-a",'
        '"target_scope_ref":"scope-b",'
        '"target_tenant_ref":"tenant-a"}'
    ).encode("utf-8")
    expected_digest = hmac.new(_TEST_POLICY_VERIFIER_KEY, expected_canonical, hashlib.sha256).hexdigest()
    assert compute_grant_attestation_mac(vector_record) == expected_digest


class TestRelationVocabularyContract(unittest.TestCase):
    def test_gate_cm18_01_01_schema_and_registry_vocabulary(self) -> None:
        test_gate_cm18_01_01_schema_and_registry_vocabulary()

    def test_gate_cm18_01_02_canonical_single_edge_and_inverse_query(self) -> None:
        test_gate_cm18_01_02_canonical_single_edge_and_inverse_query()

    def test_gate_cm18_01_03_materialized_inverse_requires_atomic_pair(self) -> None:
        test_gate_cm18_01_03_materialized_inverse_requires_atomic_pair()

    def test_gate_cm18_01_04_provenance_is_acyclic_and_layer_isolated(self) -> None:
        test_gate_cm18_01_04_provenance_is_acyclic_and_layer_isolated()

    def test_gate_cm18_01_05_scope_proof_and_all_budgets_are_bounded(self) -> None:
        test_gate_cm18_01_05_scope_proof_and_all_budgets_are_bounded()

    def test_gate_cm18_01_06_corrupted_cycle_quarantine_and_error_taxonomy(self) -> None:
        test_gate_cm18_01_06_corrupted_cycle_quarantine_and_error_taxonomy()

    def test_gate_cm18_01_07_revocation_freshness_key_lifecycle_and_conformance_vector(self) -> None:
        test_gate_cm18_01_07_revocation_freshness_key_lifecycle_and_conformance_vector()

if __name__ == "__main__":
    unittest.main()
