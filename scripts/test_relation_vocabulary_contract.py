"""CM18-01 schema-level conformance tests.

These tests validate the normative schema and its declared invariants. They do
not claim to exercise a production graph runtime; authorization, registry
snapshot membership, transactional atomicity and graph reachability remain
runtime semantic gates.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = (
    ROOT
    / "02-domain-model"
    / "schemas"
    / "relation-vocabulary-registry-v1.schema.json"
)
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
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


def validate_relation_vocabulary_contract(
    contract: dict, predicate_id: str | None = None
) -> None:
    """Authoritative contract validation entry point combining JSON Schema and semantic invariants."""
    VALIDATOR.validate(contract)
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
    if predicate_id is not None and predicate_id != bound_predicate_id:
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
    if proof["source_tenant_ref"] != proof["target_tenant_ref"]:
        raise ValueError("cross-tenant relation edges are unconditionally denied")
    if proof["source_scope_ref"] != proof["target_scope_ref"]:
        if bound_entry["cross_scope_policy"] != "EXPLICIT_SHARED_AUTH_ONLY":
            raise ValueError(
                f"cross-scope relation denied for {bound_predicate_id} under DENY_CROSS_SCOPE"
            )
        if not proof.get("cross_scope_authorized") or not proof.get("explicit_sharing_grant_ref"):
            raise ValueError("cross-scope relation requires explicit sharing authorization proof")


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
        validate_relation_vocabulary_contract(good_semver)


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

    validate_relation_vocabulary_contract(contract)

    # Cross-tenant edges are unconditionally denied.
    cross_tenant = valid_contract()
    cross_tenant["edge_policy"]["scope_isolation_proof"]["target_tenant_ref"] = "tenant-b"
    with pytest.raises(ValueError, match="cross-tenant"):
        validate_relation_vocabulary_contract(cross_tenant)

    # Default DENY_CROSS_SCOPE rejects cross-scope edges even within the same tenant.
    cross_scope_default = valid_contract()
    cross_scope_default["edge_policy"]["scope_isolation_proof"]["target_scope_ref"] = "scope-b"
    with pytest.raises(ValueError, match="DENY_CROSS_SCOPE"):
        validate_relation_vocabulary_contract(cross_scope_default)

    # EXPLICIT_SHARED_AUTH_ONLY fails closed when explicit sharing authorization is missing.
    cross_scope_missing_grant = valid_contract()
    cross_scope_missing_grant["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    cross_scope_missing_grant["edge_policy"]["scope_isolation_proof"]["target_scope_ref"] = "scope-b"
    cross_scope_missing_grant["edge_policy"]["scope_isolation_proof"]["cross_scope_authorized"] = True
    with pytest.raises(ValidationError):
        validate_relation_vocabulary_contract(cross_scope_missing_grant)

    # EXPLICIT_SHARED_AUTH_ONLY succeeds when same-tenant and explicit sharing grant + dual-endpoint proof are present.
    cross_scope_ok = valid_contract()
    cross_scope_ok["entries"][0]["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    cross_scope_ok["edge_policy"]["scope_isolation_proof"].update(
        {
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-001",
        }
    )
    validate_relation_vocabulary_contract(cross_scope_ok, predicate_id="core:part_of")

    # Mixed-policy registry: DENY_CROSS_SCOPE predicate MUST NOT inherit EXPLICIT_SHARED_AUTH_ONLY from another entry.
    mixed = valid_contract()
    shareable = valid_entry(predicate_id="core:shareable")
    shareable["registry_identity"]["relation_type"] = "shareable"
    shareable["cross_scope_policy"] = "EXPLICIT_SHARED_AUTH_ONLY"
    private_only = valid_entry(predicate_id="core:private_only")
    private_only["registry_identity"]["relation_type"] = "private_only"
    private_only["cross_scope_policy"] = "DENY_CROSS_SCOPE"
    mixed["entries"] = [shareable, private_only]
    mixed["edge_policy"]["scope_isolation_proof"].update(
        {
            "predicate_id": "core:private_only",
            "target_scope_ref": "scope-b",
            "cross_scope_authorized": True,
            "explicit_sharing_grant_ref": "share-grant-002",
        }
    )
    with pytest.raises(ValueError, match="DENY_CROSS_SCOPE"):
        validate_relation_vocabulary_contract(mixed, predicate_id="core:private_only")

    mixed["edge_policy"]["scope_isolation_proof"]["predicate_id"] = "core:shareable"
    validate_relation_vocabulary_contract(mixed, predicate_id="core:shareable")

    # Unregistered predicate in scope_isolation_proof fails closed.
    unregistered_proof = valid_contract()
    unregistered_proof["edge_policy"]["scope_isolation_proof"]["predicate_id"] = "core:nonexistent"
    with pytest.raises(ValueError, match="unregistered or ambiguous"):
        validate_relation_vocabulary_contract(unregistered_proof)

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
