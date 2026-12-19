---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
---
# Relation Vocabulary Governance and Provenance DAG Contract (CM18-01)

- Source: [`02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md`](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- Source revision: b18c8451691032abc05dadd310ecdc4f2239dc04

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3655` (`CM18-01`, `INT-P1-06`, Owner B).
- **Stage 1 Scope**: Normative standalone contract governing relation vocabulary registration, canonical directed edge storage and inverse query derivation, and fail-closed provenance DAG acyclicity enforcement.
- **Explicit Non-Overlap**: Delegates `B-DEC-005` evidence independence, echo-chamber anti-amplification, and corroboration graph weighting to `CM17-02 (#3538)`.
- **Governing Invariants**: `I-04`, `I-05`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated numeric caps and time windows are tagged `[TO_VALIDATE]`.

## 2. RelationVocabularyRegistryContractV1
1. **Versioning & Predicate ID Grammar**:
   - Registry schema follows SemVer `2.0.0`.
   - `predicate_id` MUST match `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`.
   - `graph_layer` MUST be explicitly classified as `PROVENANCE_LINEAGE` or `DOMAIN_RELATION`.
2. **Lifecycle & Scope Isolation**:
   - State machine: `CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED`.
   - Writes using `RETIRED` or unregistered predicates MUST fail closed. `RETIRED` predicates MUST NOT be reactivated or rebound to a different identity tuple, while historical edges MUST remain resolvable through read-only compatibility via their immutable identity mapping.
   - `cross_scope_policy` defaults to `DENY_CROSS_SCOPE` (default deny; cross-tenant edges are unconditionally denied). Same-tenant cross-scope relations are permitted ONLY when a predicate opts into `EXPLICIT_SHARED_AUTH_ONLY` with an explicit sharing authorization grant (`explicit_sharing_grant_ref`) and verifiable dual-endpoint authorization proof; missing, expired, or unverifiable authorization fails closed.
   - Mutually exclusive domain predicates declare a shared `conflict_group_id`.
3. **Governance Caps**:
   - `min_deprecation_window_days`: `90 [TO_VALIDATE]` before `DEPRECATED -> RETIRED` transition.
   - `max_extension_predicates_per_namespace`: `128 [TO_VALIDATE]`.

4. **Canonical Identity Compatibility**:
   - The existing immutable identity tuple `(registry_id, namespace, relation_type, semver)` and the two-tier namespaces `aimba.core.rel/*` / `ext.<org>.<pack>/*` remain authoritative. `registry_version` versions the registry snapshot and MUST NOT replace the per-relation `semver`.
   - `predicate_id` MUST match the Issue grammar `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`. It is a stable lookup key bound one-to-one to the complete identity tuple in the pinned registry snapshot; it is not a replacement identity and MUST NOT be reconstructed through lossy namespace normalization. The extension alias-to-`ext.<org>.<pack>` binding MUST be explicit and immutable in that snapshot. Missing, ambiguous, or colliding bindings fail closed.
5. **Direction and Algebraic Semantics**:
   - `canonical_direction` MUST declare non-empty `source_types`, `target_types`, and `forward_label`; endpoint types are checked against both actual endpoints before write and before inverse projection.
   - `algebraic_properties` MUST declare `symmetric`, `irreflexive`, `transitive`, and `functional`. `PROVENANCE_LINEAGE` MUST set `symmetric=false` and `irreflexive=true`. `DOMAIN_RELATION` may contain cycles where its registered semantics permit them.
   - For `symmetric=true`, `source_types` and `target_types` MUST be equal sets. `functional=true` means at most one target per canonical source within the same Scope and overlapping valid-time interval; it does not imply inverse-functionality. `transitive=true` declares a logical query entailment and MUST NOT silently materialize transitive closure edges.
   - A `conflict_group_id` groups mutually exclusive predicates. Conflict detection MUST use the registered group plus canonical endpoint identity, scope, and overlapping valid-time interval; a conflicting write MUST produce an auditable conflict and MUST NOT silently overwrite another relation.

## 3. CanonicalDirectedEdgeAndInversePolicyV1
1. **Canonical Single-Edge Storage**:
   - Default storage mode is `CANONICAL_SINGLE_EDGE`; reverse lookups use `DERIVED_AT_QUERY_TIME` via reverse index projection.
   - Symmetric predicates MUST normalize orientation with `source_ref.node_id < target_ref.node_id`.
2. **Whitelisted Materialized Pairs**:
   - `PAIRED_MATERIALIZED_EDGE` is permitted ONLY for registry-whitelisted predicates and MUST carry a shared `atomic_tx_group_id` plus `forget_cascade_coupled: true` so erasure or tombstoning removes both directions atomically.
   - Unapproved inverse materialization MUST be rejected fail-closed.
3. **Fanout Bound**:
   - `max_derived_inverse_fanout`: `500 [TO_VALIDATE]` per query hop.
4. **Endpoint Authorization and Scope Proof**:
   - Before either forward or inverse traversal, the reader MUST be authorized for both endpoint references and the pinned registry entry. Authorization MUST precede result counts, fanout disclosure, and node/edge existence distinctions.
   - Every validation, write, or traversal operation MUST explicitly supply the target operation's `predicate_id` (never omitted) and unconditionally match it against `scope_isolation_proof.predicate_id`; `scope_isolation_proof` MUST bind that exact `predicate_id`, both endpoint tenant and scope references, and carry an `authorization_decision_ref` for the dual-endpoint authorization decision; per-predicate `cross_scope_policy` is evaluated strictly against that bound registry entry and MUST NOT be inherited across other predicates. Cross-tenant edges are unconditionally denied. Under default `DENY_CROSS_SCOPE`, cross-scope relation edges are denied; under `EXPLICIT_SHARED_AUTH_ONLY`, same-tenant cross-scope edges additionally require `cross_scope_authorized: true`, an `explicit_sharing_grant_ref`, and a trusted-boundary `explicit_sharing_grant_verification` record carrying explicit bindings to `grant_ref`, `predicate_id`, `source_tenant_ref`, `target_tenant_ref`, `source_scope_ref`, `target_scope_ref`, trusted allowlisted `issuer_ref`, caller-bound `principal_ref`, `permitted_operation`, validity window (`issued_at_epoch_ms <= now < expires_at_epoch_ms`), non-revocation (`revocation_checked: true`, `revoked: false`), decision freshness (`decision_freshness_verified: true`), and a verifiable cryptographic attestation (`attestation_mac`) over those bound fields so grants cannot be forged or replayed across predicates, endpoints, or principals. A caller-supplied string reference plus boolean alone MUST NEVER constitute self-authorizing proof. A caller's access to one endpoint MUST NOT imply access to the other; missing, expired, revoked, or unverifiable proof fails closed with `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`.
   - **Cryptographic Attestation Protocol (`cm18-grant-hmac-sha256-v1`) & Issuer-Key Lifecycle**: `attestation_mac` MUST be a 64-character lowercase hex `HMAC-SHA256` digest computed over UTF-8 canonical compact JSON (`separators=(",", ":")`, `sort_keys=True`, `ensure_ascii=True`) of all `explicit_sharing_grant_verification` fields excluding `attestation_mac` (`attestation_protocol_version`, `decision_freshness_verified`, `expires_at_epoch_ms`, `grant_ref`, `issued_at_epoch_ms`, `issuer_ref`, `key_id`, `max_revocation_staleness_ms`, `permitted_operation`, `predicate_id`, `principal_ref`, `revocation_checked`, `revocation_checked_at_epoch_ms`, `revoked`, `source_scope_ref`, `source_tenant_ref`, `target_scope_ref`, `target_tenant_ref`), verified using constant-time comparison (`hmac.compare_digest`). Each allowlisted `issuer_ref` binds strictly to its own authorized active `key_id -> key_material` set (no cross-issuer key confusion); production keys MUST be provisioned and rotated via KMS/secret-store (never hardcoded in production), and revoked or compromised `key_id`s MUST be rejected fail-closed immediately.
   - **Revocation Freshness & Post-Issuance Revocation Enforcement**: Signed issuance claims alone do not prove use-time validity. Every verification MUST enforce BOTH bounded revocation freshness (`issued_at_epoch_ms <= revocation_checked_at_epoch_ms <= now_epoch_ms` and `now_epoch_ms - revocation_checked_at_epoch_ms <= max_revocation_staleness_ms`, with `max_revocation_staleness_ms <= 60000`) AND live authoritative revocation introspection at use time (`grant_ref` MUST NOT be present in the authoritative revoked-grant set); any post-issuance revocation or stale revocation check fails closed with `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`.
   - The reverse view is a query projection of the same canonical edge, not a second predicate or independently mutable fact. Symmetric edges are stored once using the lexicographically smaller `node_id` as source; a self-edge is rejected when `irreflexive=true`.

## 4. ProvenanceDagAcyclicityAndCycleGuardV1
1. **Write-Time Acyclicity (`STRICT_FAIL_CLOSED`)**:
   - Every `PROVENANCE_LINEAGE` edge MUST satisfy `parent.causal_epoch < child.causal_epoch` and pass bounded ancestor reachability checks prior to commit.
   - `max_provenance_dag_depth`: `32 [TO_VALIDATE]`.
   - `max_write_check_visited_nodes`: `10000 [TO_VALIDATE]`.
2. **Read-Time & Cascade Bounds**:
   - `max_domain_traversal_depth`: `6 [TO_VALIDATE]`.
   - `max_forget_cascade_nodes`: `50000 [TO_VALIDATE]`.
3. **Corrupted Cycle Quarantine**:
   - If a cycle is ever observed in persisted provenance storage, traversal MUST execute `HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH` and emit a fail-closed quarantine error without silent truncation.
4. **Layer Isolation and Forget**:
   - `PROVENANCE_LINEAGE` is a directed acyclic graph; `DOMAIN_RELATION` cycles are not provenance cycles. A predicate or edge MUST belong to exactly one graph layer, and mixed-layer traversal is prohibited.
   - Forget dependency discovery MUST traverse the bounded `PROVENANCE_LINEAGE` closure only. It MUST NOT traverse `DOMAIN_RELATION` edges as causal lineage. Every traversal carries a `visited_set`; depth, visited-node, and cascade budgets are hard limits, and exhaustion fails closed rather than returning a silently truncated closure.
5. **Concurrent Write Linearization**:
   - Cycle validation and insertion MUST share one serialization boundary (e.g. serializable transaction or graph-partition CAS/epoch). The ancestor-reachability check MUST be evaluated against the same linearized graph state that the edge commit extends; concurrent individually-valid writes MUST NOT jointly create a cycle.
   - The target revision and required provenance edge set MUST commit atomically, or through a transactional outbox with an explicit non-published/incomplete state. A derived target MUST NOT be reported complete while lineage is missing.

## 5. Normative Error Codes
- `ERR_REL_PROV_UNREGISTERED_PREDICATE`: Predicate ID absent from registry or malformed.
- `ERR_REL_PROV_RETIRED_PREDICATE_WRITE`: Write attempted with a `RETIRED` predicate.
- `ERR_REL_PROV_DIRECTION_OR_TYPE_MISMATCH`: Endpoint node type or symmetric canonical order violated.
- `ERR_REL_PROV_UNAPPROVED_INVERSE_MATERIALIZATION`: Materialized inverse edge attempted outside whitelist.
- `ERR_REL_PROV_PAIRED_EDGE_TX_MISMATCH`: Paired materialized edges lack matching `atomic_tx_group_id` or `forget_cascade_coupled: true`.
- `ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED`: Write violates `parent.causal_epoch < child.causal_epoch` or introduces a cycle.
- `ERR_REL_PROV_DAG_DEPTH_OR_BUDGET_EXCEEDED`: Depth, visited-node, fanout, or forget-cascade budget exceeded.
- `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`: Edge crosses tenant or scope boundary (`DENY_CROSS_SCOPE`).
- `ERR_REL_PROV_CORRUPTED_CYCLE_QUARANTINED`: Persisted provenance cycle detected; subgraph quarantined.

## 6. Verification Gates
- `GATE-CM18-01-01`: Registry schema validates the exact `predicate_id` grammar, immutable identity binding, SemVer snapshot version, lifecycle enum, and `DENY_CROSS_SCOPE`; unregistered and `RETIRED` writes fail closed at the registry semantic boundary.
- `GATE-CM18-01-02`: Canonical single-edge orientation (`source_ref.node_id < target_ref.node_id`) and query-time inverse derivation tests.
- `GATE-CM18-01-03`: Only an explicitly approved predicate can use `PAIRED_MATERIALIZED_EDGE`; both writes and Forget deletion share `atomic_tx_group_id` and `forget_cascade_coupled=true`.
- `GATE-CM18-01-04`: Provenance write-time `STRICT_FAIL_CLOSED`, no-self/ancestor-cycle checks, `causal_epoch` monotonicity, graph-layer isolation, and concurrent-write linearization.
- `GATE-CM18-01-05`: Both-endpoint tenant/Scope authorization and depth/visited/fanout/Forget budgets fail closed; all uncalibrated numeric values retain `[TO_VALIDATE]`.
- `GATE-CM18-01-06`: A persisted provenance cycle halts traversal and quarantines the affected subgraph; no silent truncation or mixed-layer Forget traversal is allowed.

## 7. Machine-Readable Schema and Test Boundary
- Normative schema: embedded JSON Schema Draft 2020-12 in Section 7.1 below. It validates the registry entry shape, identity fields, layer/algebraic constraints, canonical-edge policy, paired-edge transaction envelope, provenance DAG policy, budget annotations, and error-code vocabulary.
- Schema conformance tests: `python3 -m unittest discover -s 08-bmcp-protocol/tests/conformance -p test_relation_vocabulary_contract.py -v`.
- JSON Schema does not prove registry-snapshot membership, cross-record identity uniqueness, authorization, transactional atomicity, concurrent reachability, or runtime quarantine. Those remain mandatory semantic/runtime enforcement obligations and MUST NOT be represented as already implemented by this schema-only Stage 1 artifact.
- All numeric limits and deprecation windows remain `[TO_VALIDATE]`; this contract introduces no new invariants beyond `I-01..I-24` and does not authorize implementation in `crates/**`.

### 7.1 Machine-Readable JSON Schema (Draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.aimemorybrainarchitecture.invalid/domain-model/relation-vocabulary-registry-v1",
  "title": "Relation Vocabulary Registry and Graph Policy Contract V1",
  "description": "Normative architecture schema for CM18-01. JSON Schema validates shape and local constraints; registry snapshot uniqueness, authorization, graph reachability, transactional atomicity and quarantine remain mandatory semantic enforcement responsibilities.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "registry_version",
    "lifecycle_policy",
    "governance_caps",
    "entries",
    "edge_policy",
    "provenance_policy",
    "error_codes"
  ],
  "properties": {
    "registry_version": {
      "$ref": "#/$defs/semver",
      "description": "Immutable registry snapshot version; distinct from each relation identity's semver."
    },
    "lifecycle_policy": {
      "$ref": "#/$defs/lifecyclePolicy"
    },
    "entries": {
      "type": "array",
      "minItems": 1,
      "items": {
        "$ref": "#/$defs/relationVocabularyEntry"
      }
    },
    "edge_policy": {
      "$ref": "#/$defs/edgePolicy"
    },
    "provenance_policy": {
      "$ref": "#/$defs/provenancePolicy"
    },
    "error_codes": {
      "type": "array",
      "minItems": 9,
      "maxItems": 9,
      "uniqueItems": true,
      "items": {
        "$ref": "#/$defs/errorCode"
      }
    },
    "governance_caps": {
      "$ref": "#/$defs/governanceCaps"
    }
  },
  "$defs": {
    "lifecyclePolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "allowed_transitions",
        "retired_write_allowed",
        "retired_historical_read_allowed",
        "retired_reactivation_or_rebind_allowed"
      ],
      "properties": {
        "allowed_transitions": {
          "const": [
            [
              "CANDIDATE",
              "ACTIVE"
            ],
            [
              "ACTIVE",
              "DEPRECATED"
            ],
            [
              "DEPRECATED",
              "RETIRED"
            ]
          ]
        },
        "retired_write_allowed": {
          "const": false
        },
        "retired_historical_read_allowed": {
          "const": true,
          "description": "Historical edges referencing RETIRED predicates MUST remain resolvable in read-only compatibility mode via their immutable identity mapping."
        },
        "retired_reactivation_or_rebind_allowed": {
          "const": false,
          "description": "RETIRED predicates MUST NOT be reactivated or rebound to a different canonical identity tuple."
        }
      }
    },
    "semver": {
      "type": "string",
      "pattern": "^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)(?:-(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(?:\\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*)?(?:\\+[0-9A-Za-z-]+(?:\\.[0-9A-Za-z-]+)*)?$"
    },
    "predicateId": {
      "type": "string",
      "pattern": "^(core|ext\\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$"
    },
    "relationVocabularyEntry": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "predicate_id",
        "registry_identity",
        "graph_layer",
        "lifecycle_state",
        "canonical_direction",
        "algebraic_properties",
        "cross_scope_policy",
        "allow_explicit_materialization"
      ],
      "properties": {
        "predicate_id": {
          "$ref": "#/$defs/predicateId",
          "description": "Stable lookup key. It MUST map one-to-one to registry_identity in this immutable snapshot; it does not replace or rewrite the canonical identity tuple."
        },
        "registry_identity": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "registry_id",
            "namespace",
            "relation_type",
            "semver"
          ],
          "properties": {
            "registry_id": {
              "type": "string",
              "minLength": 1
            },
            "namespace": {
              "type": "string",
              "pattern": "^(aimba\\.core\\.rel|ext\\.[a-z0-9_-]+\\.[a-z0-9_-]+)$"
            },
            "relation_type": {
              "type": "string",
              "pattern": "^[a-z][a-z0-9_-]{0,62}$"
            },
            "semver": {
              "$ref": "#/$defs/semver"
            }
          }
        },
        "graph_layer": {
          "enum": [
            "PROVENANCE_LINEAGE",
            "DOMAIN_RELATION"
          ]
        },
        "lifecycle_state": {
          "enum": [
            "CANDIDATE",
            "ACTIVE",
            "DEPRECATED",
            "RETIRED"
          ]
        },
        "canonical_direction": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "source_types",
            "target_types",
            "forward_label"
          ],
          "properties": {
            "source_types": {
              "type": "array",
              "minItems": 1,
              "uniqueItems": true,
              "items": {
                "type": "string",
                "minLength": 1
              }
            },
            "target_types": {
              "type": "array",
              "minItems": 1,
              "uniqueItems": true,
              "items": {
                "type": "string",
                "minLength": 1
              }
            },
            "forward_label": {
              "type": "string",
              "minLength": 1
            }
          }
        },
        "algebraic_properties": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "symmetric",
            "irreflexive",
            "transitive",
            "functional"
          ],
          "properties": {
            "symmetric": {
              "type": "boolean"
            },
            "irreflexive": {
              "type": "boolean"
            },
            "transitive": {
              "type": "boolean"
            },
            "functional": {
              "type": "boolean"
            }
          }
        },
        "cross_scope_policy": {
          "type": "string",
          "enum": [
            "DENY_CROSS_SCOPE",
            "EXPLICIT_SHARED_AUTH_ONLY"
          ],
          "default": "DENY_CROSS_SCOPE",
          "description": "Default-deny cross-scope policy. Cross-tenant edges are unconditionally denied; EXPLICIT_SHARED_AUTH_ONLY allows same-tenant cross-scope edges only with explicit sharing authorization and dual-endpoint proof."
        },
        "conflict_group_id": {
          "type": "string",
          "minLength": 1
        },
        "allow_explicit_materialization": {
          "type": "boolean",
          "default": false
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "graph_layer": {
                "const": "PROVENANCE_LINEAGE"
              }
            },
            "required": [
              "graph_layer"
            ]
          },
          "then": {
            "properties": {
              "algebraic_properties": {
                "properties": {
                  "symmetric": {
                    "const": false
                  },
                  "irreflexive": {
                    "const": true
                  }
                }
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "algebraic_properties": {
                "properties": {
                  "symmetric": {
                    "const": true
                  }
                }
              }
            },
            "required": [
              "algebraic_properties"
            ]
          },
          "then": {
            "properties": {
              "canonical_direction": {
                "properties": {
                  "source_types": {
                    "minItems": 1
                  },
                  "target_types": {
                    "minItems": 1
                  }
                }
              }
            }
          }
        }
      ]
    },
    "scopeIsolationProof": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "predicate_id",
        "source_tenant_ref",
        "target_tenant_ref",
        "source_scope_ref",
        "target_scope_ref",
        "authorization_decision_ref"
      ],
      "properties": {
        "predicate_id": {
          "$ref": "#/$defs/predicateId"
        },
        "source_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "source_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "authorization_decision_ref": {
          "type": "string",
          "minLength": 1
        },
        "cross_scope_authorized": {
          "type": "boolean",
          "default": false
        },
        "explicit_sharing_grant_ref": {
          "type": "string",
          "minLength": 1
        },
        "explicit_sharing_grant_verification": {
          "$ref": "#/$defs/explicitSharingGrantVerification"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "cross_scope_authorized": {
                "const": true
              }
            },
            "required": [
              "cross_scope_authorized"
            ]
          },
          "then": {
            "required": [
              "explicit_sharing_grant_ref",
              "explicit_sharing_grant_verification"
            ]
          }
        }
      ],
      "description": "Dual-endpoint scope isolation proof bound to the exact operation predicate_id. Validators MUST require the caller's actual operation predicate_id and unconditionally compare it against predicate_id. Caller-provided grant references and booleans are never self-authorizing without trusted-boundary explicit_sharing_grant_verification."
    },
    "pairedEdgeTxInvariant": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "atomic_tx_group_id",
        "forget_cascade_coupled"
      ],
      "properties": {
        "atomic_tx_group_id": {
          "type": "string",
          "minLength": 1
        },
        "forget_cascade_coupled": {
          "const": true
        }
      }
    },
    "edgePolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "default_storage_mode",
        "inverse_traversal_mode",
        "max_derived_inverse_fanout",
        "scope_isolation_proof",
        "materialized_predicates"
      ],
      "properties": {
        "inverse_traversal_mode": {
          "const": "DERIVED_AT_QUERY_TIME"
        },
        "max_derived_inverse_fanout": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "scope_isolation_proof": {
          "$ref": "#/$defs/scopeIsolationProof"
        },
        "default_storage_mode": {
          "const": "CANONICAL_SINGLE_EDGE"
        },
        "materialized_predicates": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": [
              "predicate_id",
              "storage_mode",
              "paired_edge_tx_invariant"
            ],
            "properties": {
              "predicate_id": {
                "$ref": "#/$defs/predicateId"
              },
              "storage_mode": {
                "const": "PAIRED_MATERIALIZED_EDGE"
              },
              "paired_edge_tx_invariant": {
                "$ref": "#/$defs/pairedEdgeTxInvariant"
              }
            }
          }
        }
      }
    },
    "provenancePolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "graph_layer_isolation",
        "write_time_cycle_check",
        "causal_epoch_order",
        "max_provenance_dag_depth",
        "max_write_check_visited_nodes",
        "max_domain_traversal_depth",
        "max_forget_cascade_nodes",
        "corrupted_cycle_quarantine_action"
      ],
      "properties": {
        "graph_layer_isolation": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "provenance_layer_acyclic",
            "domain_layer_cycles_allowed",
            "mixed_layer_traversal_prohibited_in_forget"
          ],
          "properties": {
            "provenance_layer_acyclic": {
              "const": true
            },
            "domain_layer_cycles_allowed": {
              "const": true
            },
            "mixed_layer_traversal_prohibited_in_forget": {
              "const": true
            }
          }
        },
        "write_time_cycle_check": {
          "const": "STRICT_FAIL_CLOSED"
        },
        "causal_epoch_order": {
          "const": "parent.causal_epoch < child.causal_epoch"
        },
        "max_provenance_dag_depth": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_write_check_visited_nodes": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_domain_traversal_depth": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_forget_cascade_nodes": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "corrupted_cycle_quarantine_action": {
          "const": "HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH"
        }
      }
    },
    "errorCode": {
      "enum": [
        "ERR_REL_PROV_UNREGISTERED_PREDICATE",
        "ERR_REL_PROV_RETIRED_PREDICATE_WRITE",
        "ERR_REL_PROV_DIRECTION_OR_TYPE_MISMATCH",
        "ERR_REL_PROV_UNAPPROVED_INVERSE_MATERIALIZATION",
        "ERR_REL_PROV_PAIRED_EDGE_TX_MISMATCH",
        "ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED",
        "ERR_REL_PROV_DAG_DEPTH_OR_BUDGET_EXCEEDED",
        "ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED",
        "ERR_REL_PROV_CORRUPTED_CYCLE_QUARANTINED"
      ]
    },
    "governanceCaps": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "min_deprecation_window_days",
        "max_extension_predicates_per_namespace"
      ],
      "properties": {
        "min_deprecation_window_days": {
          "type": "integer",
          "minimum": 0,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_extension_predicates_per_namespace": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        }
      }
    },
    "explicitSharingGrantVerification": {
      "type": "object",
      "additionalProperties": false,
      "description": "Trusted policy-engine verification record for same-tenant cross-scope sharing grants. Explicitly binds attestation_protocol_version (cm18-grant-hmac-sha256-v1), grant_ref, predicate_id, endpoint tenants/scopes, trusted issuer_ref and issuer-bound key_id, caller principal_ref, permitted_operation, validity window, bounded revocation freshness (revocation_checked_at_epoch_ms / max_revocation_staleness_ms <= 60000ms) plus live authoritative revocation introspection, decision freshness, and constant-time HMAC-SHA256 attestation_mac over UTF-8 compact sorted JSON.",
      "required": [
        "attestation_protocol_version",
        "grant_ref",
        "issuer_ref",
        "key_id",
        "principal_ref",
        "predicate_id",
        "source_tenant_ref",
        "target_tenant_ref",
        "source_scope_ref",
        "target_scope_ref",
        "permitted_operation",
        "issued_at_epoch_ms",
        "expires_at_epoch_ms",
        "revocation_checked_at_epoch_ms",
        "max_revocation_staleness_ms",
        "decision_freshness_verified",
        "revocation_checked",
        "revoked",
        "attestation_mac"
      ],
      "properties": {
        "attestation_protocol_version": {
          "const": "cm18-grant-hmac-sha256-v1"
        },
        "grant_ref": {
          "type": "string",
          "minLength": 1
        },
        "issuer_ref": {
          "type": "string",
          "minLength": 1
        },
        "key_id": {
          "type": "string",
          "pattern": "^[a-z0-9][a-z0-9._-]{2,63}$"
        },
        "principal_ref": {
          "type": "string",
          "minLength": 1
        },
        "predicate_id": {
          "$ref": "#/$defs/predicateId"
        },
        "source_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "source_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "permitted_operation": {
          "type": "string",
          "enum": [
            "READ",
            "WRITE",
            "TRAVERSE"
          ]
        },
        "issued_at_epoch_ms": {
          "type": "integer",
          "minimum": 0
        },
        "expires_at_epoch_ms": {
          "type": "integer",
          "minimum": 1
        },
        "revocation_checked_at_epoch_ms": {
          "type": "integer",
          "minimum": 0
        },
        "max_revocation_staleness_ms": {
          "type": "integer",
          "minimum": 0,
          "maximum": 60000
        },
        "decision_freshness_verified": {
          "const": true
        },
        "revocation_checked": {
          "const": true
        },
        "revoked": {
          "const": false
        },
        "attestation_mac": {
          "type": "string",
          "pattern": "^[0-9a-f]{64}$"
        }
      }
    }
  }
}
```
