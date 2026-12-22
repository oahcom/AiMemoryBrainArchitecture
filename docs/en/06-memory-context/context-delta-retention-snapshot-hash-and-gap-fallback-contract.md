---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md"
---

# Context Delta Retention, Snapshot Hash, and Gap Fallback Contract (CM18-05)

- Source: [`06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`](../../../06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md)
- Source revision: ef7dec5444fe742d25e0d62f05f9517a782738e5
## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3660` (`CM18-05`, `DF-03`, `MG-OPEN-04`, Owner G).
- **Stage 1 Scope**: Normative standalone contract for context delta retention windows, gap-triggered snapshot fallback, canonical snapshot hashing graduation (`aimba-ctx-snap-sha256-jcs-v1`), and durable applied-state audit ledgers.
- **Explicit Non-Overlap**: Delegates compaction and writer contention to `CM16-04 (#3493)`; delegates offline reconnect choreography to `CM17-06 (#3542)`; aligns JCS canonicalization with `PG6-03 (#3630)`.
- **Stage 2 Boundary**: After overlapping work is integrated, add only minimal backlinks from `06-memory-context/context-versioning.md`, `06-memory-context/README.md`, and `01-system-architecture/data-flows.md`; Stage 1 does not edit those files.
- **Architecture Redlines**: No `crates/**` changes and no new invariants beyond `I-01..I-24`.
- **Governing Invariants**: `I-07`, `I-08`, `I-09`, `I-10`, `I-17`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated retention counts, horizons, ratios, budgets, and golden-vector counts are tagged `[TO_VALIDATE]`.

## 2. ContextDeltaRetentionAndGapFallbackContractV1
1. **Retention & Catch-Up Bounds**:
   - `min_retained_delta_count: 64 [TO_VALIDATE]`, `max_retained_delta_count: 1024 [TO_VALIDATE]`.
   - `min_retention_horizon_seconds: 900 [TO_VALIDATE]`, `max_retention_horizon_seconds: 86400 [TO_VALIDATE]`.
   - `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]`, `max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]`.
   - **Phase 1 Normative Precedence (`#4109` C-05)**: Phase 1 normative effective fallback predicates, deterministic precedence, and the three-dimensional Delta retention window (`100 entries`, `24 hours`, `max(4 * full_snapshot_bytes, 16 MiB)`, earliest applicable limit wins; `ForgetFence` truncates immediately) are governed by `06-memory-context/context-versioning.md` §7 (§7.1: `C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`). `max_retained_delta_count: 1024 [TO_VALIDATE]`, `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]`, and `max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]` in this contract (and its §8 schema) serve solely as uncalibrated conservative upper bounds pending calibration and MUST NOT relax any effective predicate, fallback threshold, or retention cap (including the `100`-entry cap) in `06-memory-context/context-versioning.md` §7.
   - `max_fallback_retry_budget: 3 [TO_VALIDATE]`, `bookmark_emit_interval_seconds: 60 [TO_VALIDATE]`.
2. **Strict Contiguity & Fail-Closed Gap Handling**:
   - `strict_contiguous_version_check: true`; `silent_applied_advance_on_gap: false` (FORBIDDEN).
   - A non-contiguous version MUST fail with `ERR_CTX_VER_GAP_DETECTED`; a requested range already compacted outside retention MUST fail with `ERR_CTX_VER_GAP_COMPACTED`. Neither condition may advance `Applied`.
   - Catch-up MUST switch to a full snapshot whenever any governing Phase 1 fallback predicate in `06-memory-context/context-versioning.md` §7 (`C_fence`, `C_integrity`, `C_schema`, `C_span > 50`, `C_bytes >= 0.70`, or `C_replay > 50ms`)—or the uncalibrated upper bounds `max_delta_chain_len_for_catchup` / `max_cumulative_delta_to_snapshot_bytes_ratio`—is triggered. The retry count MUST NOT exceed `max_fallback_retry_budget`; exhaustion fails with `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED`.
   - A fallback snapshot MUST be re-projected against the authoritative current `active_forget_fence_epoch`. `forget_fence_epoch` is a typed, scope-bound cursor tuple (`fence_scope_key`, `generation`, `target_set_digest`), not a global counter. A scope/target-set mismatch or a lower generation within the identical scope MUST be rejected with `ERR_CTX_VER_FENCE_STALE`; cached pre-fence snapshots MUST NOT be reused. Generation comparison is valid only within the same `fence_scope_key` and target-set digest.
   - `Applied` MUST remain unchanged until the selected delta chain or fallback snapshot has passed hash/fence checks and its audit-ledger record has been durably fsynced.

## 3. ContextSnapshotHashCanonicalizationGraduationV1
1. **Canonical Hash Algorithm (`aimba-ctx-snap-sha256-jcs-v1`)**:
   - `algorithm_id: "aimba-ctx-snap-sha256-jcs-v1"`; the algorithm identifier is part of the versioned contract envelope, not an implicit implementation default.
   - **SSOT-2 Layered Role Separation (`Issue #4243`)**: `aimba-ctx-snap-sha256-jcs-v1` is strictly scoped as the **Cross-Runtime Delta-Fallback & Forget-Fence Projection Digest (`CANDIDATE / NON-GRADUATED` until `GRAD-01..05` pass)** for CM18-05 delta fallback and `applied_snapshot_hash` ledger fence binding. It does NOT replace, supersede, or alias the frozen Phase 1 Local-First MVCC Snapshot Integrity Digest `ContextSnapshotCanonicalization-V1` (`06-memory-context/context-versioning.md` §14.7.1, 31-slot binary frame, 819-byte vector `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a`, where Forget-fence enforcement is carried via `ContextReadFence.forget_fence_cursor`). Cross-profile comparison or substitution MUST fail closed (`ERR_CTX_VER_CANONICAL_INVALID` / `UnknownProfile`), and implicit Unicode normalization (NFC/NFD/NFKC/NFKD) is prohibited on canonical digest inputs.
   - The hash input MUST be the UTF-8 bytes of RFC 8785 JCS serialization of an RFC 7493 I-JSON projection; the digest MUST be SHA-256. The projection schema is embedded in §8.
   - Exact inclusion set: `schema_version`, `tenant_scope_id`, `context_scope_id`, `context_version`, `forget_fence_epoch`, `compiled_segments`, `active_tombstone_refs`, `policy_binding_digest`. `forget_fence_epoch` is the scope-bound tuple (`fence_scope_key`, `generation`, `target_set_digest`); its generation is comparable only within an identical scope and target-set digest. Every included field is semantic and MUST affect the canonical bytes.
   - Exact exclusion set: `generated_at_utc`, `transport_trace_id`, `request_correlation_id`, `producer_node_id`, `transport_encoding_hint`, `local_cache_ttl_seconds`. Excluded fields MUST NOT affect the digest.
   - Reject `NaN`, `Inf`, `-0.0`, lone UTF-16 surrogates, and integers outside `±(2^53-1)` unless encoded as canonical decimal strings; invalid input fails with `ERR_CTX_VER_CANONICAL_INVALID` (no normalization or coercion). This is a recursive rule over the complete JSON value tree, including every nested object/array under `compiled_segments`; top-level JSON Schema validation alone is insufficient and MUST be preceded by recursive I-JSON validation.
2. **Graduation Criteria (`GRAD-01..05`)**:
   - `GRAD-01`: Projection schema and inclusion/exclusion sets are frozen and versioned.
   - `GRAD-02`: At least `24 [TO_VALIDATE]` positive and negative golden vectors are recorded with canonical bytes and expected SHA-256 digests.
   - `GRAD-03`: At least two independent runtime implementations produce byte-identical canonical output and identical digests for every golden vector.
   - `GRAD-04`: Within the identical `fence_scope_key` and `target_set_digest`, incrementing only `forget_fence_epoch.generation` by one MUST change the digest; changing only excluded fields MUST NOT change it. Cross-scope generation arithmetic/comparison is forbidden.
   - `GRAD-05`: Owner G plus independent sign-off from Owners B, D, H, and I is recorded against the frozen schema and vector-set digest. Until all five criteria pass, the algorithm remains non-graduated and MUST NOT be represented as cross-runtime normative conformance.

## 4. DurableAppliedAuditLedgerContractV1
1. **Authenticated Adapter ACK versus Ledger Durable Commit Receipt**:
   - The Authenticated Adapter ACK is an independently produced, authenticated, immutable Adapter attestation; the ledger MUST NOT synthesize, infer, or self-issue it. The Ledger Durable Commit Receipt is a separate ledger-generated receipt proving that the already-validated ACK evidence and corresponding record were appended and fsynced. These are different principals, evidence objects, and protocol stages.
   - Before any ledger append or `applied_version` advancement, the verifier MUST authenticate the Adapter principal/instance and validate the ACK's exact `delivery_id`, current `delivery_attempt_id`, `agent_context_session_id`, `inference_request_id`, exact target version, `final_request_boundary_id` and final-submission evidence, `apply_coverage=FULL`, current `permission_capability_epoch`, applicable scope-bound `forget_fence_cursor`, and `protected_zone_integrity_ref` (or equivalent final commit evidence). These requirements bind the evidence required by `context-versioning.md` §6 and §§13.4–13.5 and I-10/I-18.
   - ACK identity is immutable: same `adapter_ack_id` plus same `adapter_ack_digest` is idempotent and returns the prior durable outcome without a second application; the same ID with a different digest MUST fail closed with `ERR_CTX_VER_ADAPTER_ACK_CONFLICT`. A stale/unknown attempt, revoked or expired permission/capability epoch, stale/mismatched ForgetFence, wrong session/request/boundary/target, or incomplete coverage MUST fail closed before append and MUST NOT advance Applied.
2. **Fsync-Before-Ack Durability**:
   - Enforces `FSYNC_BEFORE_APPLIED_ACK`: append the complete ledger record, fsync the record and required directory/metadata boundary, and only then advance the durable Applied watermark and emit a Ledger Durable Commit Receipt. This receipt MUST NOT be represented as, or substituted for, the Authenticated Adapter ACK.
   - Any append, fsync, digest-chain, or recovery validation failure MUST fail closed with `ERR_CTX_VER_LEDGER_PERSIST_FAILED`; no Ledger Durable Commit Receipt and no Applied advancement are permitted; the previously received Adapter ACK remains evidence only and is not a ledger commit.
   - `min_audit_retention_days: 30 [TO_VALIDATE]`; records are append-only and sequence numbers are strictly increasing.
3. **Hash-Chained Ledger & Protocol Honesty**:
   - Every record MUST contain `ledger_seq`, `record_id`, `tenant_scope_id`, `context_scope_id`, `adapter_instance_id`, `delivery_id`, `delivery_attempt_id`, `agent_context_session_id`, `inference_request_id`, `final_request_boundary_id`, `adapter_ack_id`, `adapter_ack_digest`, `apply_coverage=FULL`, `permission_capability_epoch`, `forget_fence_cursor`, `protected_zone_integrity_ref`, `previous_applied_version`, `applied_version`, `apply_mode` (`DELTA_CHAIN | FULL_SNAPSHOT_FALLBACK | BOOKMARK_ADVANCE`), `applied_snapshot_hash`, the same typed scope-bound `forget_fence_epoch` tuple, `prev_record_digest`, and `record_digest`.
   - `record_digest` MUST cover the canonical record body including `prev_record_digest`; the first record uses the specified genesis predecessor. A broken link, duplicate sequence, or invalid digest MUST quarantine the ledger and prevent watermark advancement.
   - Recovery MAY truncate only an incomplete final append after validating every complete preceding record and its hash chain; it MUST NOT skip a corrupt complete record or infer an Applied watermark from memory.
   - Honors `I-10` and `I-18`: ledger attests protocol-level application only (never claims unverified downstream LLM prompt compliance).

## 5. Normative Error Codes
- `ERR_CTX_VER_GAP_DETECTED`: Non-contiguous `context_version` detected during delta application.
- `ERR_CTX_VER_GAP_COMPACTED`: Requested delta range already compacted beyond retention window.
- `ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED`: Delta chain length or byte ratio exceeds fallback threshold.
- `ERR_CTX_VER_HASH_MISMATCH`: Recomputed `aimba-ctx-snap-sha256-jcs-v1` disagrees with declared `snapshot_hash`.
- `ERR_CTX_VER_CANONICAL_INVALID`: Snapshot violates RFC 7493 / RFC 8785 (`-0.0`, `NaN`, `Inf`, surrogate).
- `ERR_CTX_VER_FENCE_STALE`: Snapshot or delta carries a mismatched fence scope/target-set digest or a generation lower than the authoritative `active_forget_fence_epoch` within that identical scope.
- `ERR_CTX_VER_LEDGER_PERSIST_FAILED`: `FSYNC_BEFORE_APPLIED_ACK` ledger write failed.
- `ERR_CTX_VER_ADAPTER_ACK_INVALID`: Missing, unauthenticated, stale, incomplete, or authorization/fence-invalid Adapter ACK.
- `ERR_CTX_VER_ADAPTER_ACK_CONFLICT`: An existing `adapter_ack_id` is presented with a different immutable `adapter_ack_digest`.
- `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED`: Snapshot fallback retries exceeded `max_fallback_retry_budget`.

## 6. Verification Gates
- `GATE-CM18-05-01`: Version gaps and compacted history produce `ERR_CTX_VER_GAP_DETECTED` / `ERR_CTX_VER_GAP_COMPACTED`; `Applied` never advances silently (I-09/I-17), with retention bounds enforced.
- `GATE-CM18-05-02`: A cached snapshot with a mismatched fence scope/target-set digest or lower generation within the same scope produces `ERR_CTX_VER_FENCE_STALE` (I-20); no cross-scope numeric comparison is allowed.
- `GATE-CM18-05-03`: Exact inclusion/exclusion fields, I-JSON/JCS invalid-input rejection including `-0.0`, same-scope `forget_fence_epoch.generation + 1` hash sensitivity, and every `GRAD-01..05` cross-runtime golden-vector requirement pass.
- `GATE-CM18-05-04`: Durable Applied ledger validates the independent authenticated Adapter ACK and its complete I-10/I-18 application evidence before append, distinguishes it from the post-fsync Ledger Durable Commit Receipt, enforces immutable ACK idempotency/conflict, then enforces `FSYNC_BEFORE_APPLIED_ACK`, hash-chain tamper detection, and crash/tail recovery; validation failure blocks ledger append and watermark advancement (I-10/I-18).
- `GATE-CM18-05-05`: Explicit non-overlap with `CM16-04`/`CM17-06`/`PG6-03`, strictly `I-01..I-24`, and zero `crates/**` changes.
- `GATE-CM18-05-06`: EN/ZH mirrors are 100% aligned and Stage 2 minimal-backlink targets are identified; Stage 2 edits wait for the overlapping PRs to integrate (I-22/I-23/I-24).

## 7. Structured Schema and Conformance Tests
- The machine-readable field contract is the versioned JSON Schema embedded in §8. Every semantic integer has an explicit maximum of `9007199254740991` (`2^53-1`); the recursive I-JSON validator MUST inspect the entire JSON tree, including nested `compiled_segments`, before schema validation and canonicalization. Schema validation MUST reject missing/extra projection fields, invalid retention bounds, malformed digests, unsupported `apply_mode`, and incomplete graduation evidence.
- The reference-model test suite MUST cover contiguous and gapped versions, compacted history, fallback threshold and retry exhaustion, stale-fence rejection, inclusion/exclusion hash sensitivity, all canonical-input rejection classes, the two-runtime/24-vector graduation evidence shape, fsync-before-ACK ordering, hash-chain corruption, and incomplete-tail recovery.
- These are architecture-contract conformance artifacts, not a claim that production adapters or multiple runtimes have already passed the graduation gates.

## 8. Machine-Readable JSON Schema (Draft 2020-12)

The following schema is normative for the contract envelope, exact snapshot projection, retention bounds, graduation evidence, and durable Applied ledger record.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oahcom.github.io/AiMemoryBrainArchitecture/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract/schema-v1",
  "title": "Context Delta Retention, Snapshot Hash, and Gap Fallback Contract V1",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "contract_version",
    "algorithm_id",
    "algorithm_status",
    "canonicalization_profile",
    "hash_algorithm",
    "snapshot_included_fields",
    "snapshot_excluded_fields",
    "canonical_rejections",
    "retention_policy",
    "snapshot_projection_schema",
    "graduation_policy",
    "applied_ledger_record_schema"
  ],
  "properties": {
    "contract_version": {
      "const": "1.0.0"
    },
    "algorithm_id": {
      "const": "aimba-ctx-snap-sha256-jcs-v1"
    },
    "algorithm_status": {
      "enum": [
        "CANDIDATE_NON_GRADUATED",
        "GRADUATED_NORMATIVE"
      ]
    },
    "canonicalization_profile": {
      "const": "RFC7493-I-JSON+RFC8785-JCS"
    },
    "hash_algorithm": {
      "const": "SHA-256"
    },
    "snapshot_included_fields": {
      "const": [
        "schema_version",
        "tenant_scope_id",
        "context_scope_id",
        "context_version",
        "forget_fence_epoch",
        "compiled_segments",
        "active_tombstone_refs",
        "policy_binding_digest"
      ]
    },
    "snapshot_excluded_fields": {
      "const": [
        "generated_at_utc",
        "transport_trace_id",
        "request_correlation_id",
        "producer_node_id",
        "transport_encoding_hint",
        "local_cache_ttl_seconds"
      ]
    },
    "canonical_rejections": {
      "const": [
        "NaN",
        "Inf",
        "-0.0",
        "LONE_UTF16_SURROGATE",
        "UNSAFE_INTEGER_AS_NUMBER"
      ]
    },
    "retention_policy": {
      "$ref": "#/$defs/retentionPolicy"
    },
    "snapshot_projection_schema": {
      "$ref": "#/$defs/snapshotProjection"
    },
    "graduation_policy": {
      "$ref": "#/$defs/graduationPolicy"
    },
    "applied_ledger_record_schema": {
      "$ref": "#/$defs/appliedLedgerRecord"
    }
  },
  "allOf": [
    {
      "if": {
        "properties": {
          "algorithm_status": {
            "const": "GRADUATED_NORMATIVE"
          }
        },
        "required": [
          "algorithm_status"
        ]
      },
      "then": {
        "properties": {
          "graduation_policy": {
            "properties": {
              "graduated": {
                "const": true
              }
            },
            "required": [
              "graduated"
            ]
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "graduation_policy": {
            "properties": {
              "graduated": {
                "const": false
              }
            },
            "required": [
              "graduated"
            ]
          }
        },
        "required": [
          "graduation_policy"
        ]
      },
      "then": {
        "properties": {
          "algorithm_status": {
            "const": "CANDIDATE_NON_GRADUATED"
          }
        }
      }
    }
  ],
  "$defs": {
    "sha256": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "compiledSegment": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "segment_id",
        "ordinal"
      ],
      "properties": {
        "segment_id": {
          "type": "string",
          "minLength": 1
        },
        "ordinal": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "content_digest": {
          "$ref": "#/$defs/sha256"
        },
        "payload_bytes": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "source_refs": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "string",
            "minLength": 1
          }
        }
      }
    },
    "forgetFenceCursor": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "authority_domain",
        "fence_scope_key",
        "generation",
        "target_set_digest"
      ],
      "properties": {
        "authority_domain": {
          "const": "owner_d"
        },
        "fence_scope_key": {
          "type": "string",
          "minLength": 1
        },
        "generation": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "target_set_digest": {
          "$ref": "#/$defs/sha256"
        }
      }
    },
    "permissionCapabilityEpoch": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "authority_domain",
        "policy_domain",
        "epoch"
      ],
      "properties": {
        "authority_domain": {
          "const": "owner_i"
        },
        "policy_domain": {
          "type": "string",
          "minLength": 1
        },
        "epoch": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        }
      }
    },
    "forgetFenceEpoch": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "fence_scope_key",
        "generation",
        "target_set_digest"
      ],
      "properties": {
        "fence_scope_key": {
          "type": "string",
          "minLength": 1
        },
        "generation": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "target_set_digest": {
          "$ref": "#/$defs/sha256"
        }
      }
    },
    "retentionPolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "min_retained_delta_count",
        "max_retained_delta_count",
        "min_retention_horizon_seconds",
        "max_retention_horizon_seconds",
        "max_delta_chain_len_for_catchup",
        "max_cumulative_delta_to_snapshot_bytes_ratio",
        "max_fallback_retry_budget",
        "bookmark_emit_interval_seconds",
        "min_audit_retention_days",
        "strict_contiguous_version_check",
        "silent_applied_advance_on_gap",
        "calibration_status"
      ],
      "properties": {
        "min_retained_delta_count": {
          "const": 64,
          "maximum": 9007199254740991
        },
        "max_retained_delta_count": {
          "type": "integer",
          "minimum": 64,
          "maximum": 1024
        },
        "min_retention_horizon_seconds": {
          "const": 900,
          "maximum": 9007199254740991
        },
        "max_retention_horizon_seconds": {
          "const": 86400,
          "maximum": 9007199254740991
        },
        "max_delta_chain_len_for_catchup": {
          "type": "integer",
          "minimum": 1,
          "maximum": 128
        },
        "max_cumulative_delta_to_snapshot_bytes_ratio": {
          "type": "number",
          "exclusiveMinimum": 0,
          "maximum": 0.75
        },
        "max_fallback_retry_budget": {
          "const": 3,
          "maximum": 9007199254740991
        },
        "bookmark_emit_interval_seconds": {
          "const": 60,
          "maximum": 9007199254740991
        },
        "min_audit_retention_days": {
          "const": 30,
          "maximum": 9007199254740991
        },
        "strict_contiguous_version_check": {
          "const": true
        },
        "silent_applied_advance_on_gap": {
          "const": false
        },
        "calibration_status": {
          "const": "TO_VALIDATE"
        }
      }
    },
    "snapshotProjection": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_version",
        "tenant_scope_id",
        "context_scope_id",
        "context_version",
        "forget_fence_epoch",
        "compiled_segments",
        "active_tombstone_refs",
        "policy_binding_digest"
      ],
      "properties": {
        "schema_version": {
          "type": "integer",
          "minimum": 1,
          "maximum": 9007199254740991
        },
        "tenant_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "context_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "context_version": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "forget_fence_epoch": {
          "$ref": "#/$defs/forgetFenceEpoch"
        },
        "compiled_segments": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/compiledSegment"
          },
          "description": "Every nested JSON value is recursively subject to RFC 7493 I-JSON validation before schema validation or canonicalization; reject unsafe integers, negative zero, non-finite numbers, and lone surrogates at any depth."
        },
        "active_tombstone_refs": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "string",
            "minLength": 1
          }
        },
        "policy_binding_digest": {
          "$ref": "#/$defs/sha256"
        }
      }
    },
    "graduationPolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_frozen",
        "golden_vector_count",
        "independent_runtime_count",
        "cross_runtime_byte_identical",
        "fence_epoch_increment_changes_hash",
        "excluded_fields_do_not_change_hash",
        "owner_signoffs",
        "schema_digest",
        "vector_set_digest",
        "graduated"
      ],
      "properties": {
        "schema_frozen": {
          "type": "boolean"
        },
        "golden_vector_count": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "independent_runtime_count": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "cross_runtime_byte_identical": {
          "type": "boolean"
        },
        "fence_epoch_increment_changes_hash": {
          "type": "boolean"
        },
        "excluded_fields_do_not_change_hash": {
          "type": "boolean"
        },
        "owner_signoffs": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "enum": [
              "A",
              "B",
              "C",
              "D",
              "E",
              "F",
              "G",
              "H",
              "I"
            ]
          }
        },
        "schema_digest": {
          "$ref": "#/$defs/sha256"
        },
        "vector_set_digest": {
          "$ref": "#/$defs/sha256"
        },
        "graduated": {
          "type": "boolean"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "graduated": {
                "const": true
              }
            },
            "required": [
              "graduated"
            ]
          },
          "then": {
            "properties": {
              "schema_frozen": {
                "const": true
              },
              "golden_vector_count": {
                "minimum": 24
              },
              "independent_runtime_count": {
                "minimum": 2
              },
              "cross_runtime_byte_identical": {
                "const": true
              },
              "fence_epoch_increment_changes_hash": {
                "const": true
              },
              "excluded_fields_do_not_change_hash": {
                "const": true
              },
              "owner_signoffs": {
                "allOf": [
                  {
                    "contains": {
                      "const": "G"
                    }
                  },
                  {
                    "contains": {
                      "const": "B"
                    }
                  },
                  {
                    "contains": {
                      "const": "D"
                    }
                  },
                  {
                    "contains": {
                      "const": "H"
                    }
                  },
                  {
                    "contains": {
                      "const": "I"
                    }
                  }
                ]
              }
            }
          }
        }
      ]
    },
    "appliedLedgerRecord": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "ledger_seq",
        "record_id",
        "tenant_scope_id",
        "context_scope_id",
        "adapter_instance_id",
        "previous_applied_version",
        "applied_version",
        "apply_mode",
        "applied_snapshot_hash",
        "forget_fence_epoch",
        "prev_record_digest",
        "record_digest",
        "delivery_id",
        "delivery_attempt_id",
        "agent_context_session_id",
        "inference_request_id",
        "final_request_boundary_id",
        "adapter_ack_id",
        "adapter_ack_digest",
        "apply_coverage",
        "permission_capability_epoch",
        "forget_fence_cursor",
        "protected_zone_integrity_ref"
      ],
      "properties": {
        "ledger_seq": {
          "type": "integer",
          "minimum": 1,
          "maximum": 9007199254740991
        },
        "record_id": {
          "type": "string",
          "minLength": 1
        },
        "tenant_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "context_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "adapter_instance_id": {
          "type": "string",
          "minLength": 1
        },
        "previous_applied_version": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "applied_version": {
          "type": "integer",
          "minimum": 1,
          "maximum": 9007199254740991
        },
        "apply_mode": {
          "enum": [
            "DELTA_CHAIN",
            "FULL_SNAPSHOT_FALLBACK",
            "BOOKMARK_ADVANCE"
          ]
        },
        "applied_snapshot_hash": {
          "$ref": "#/$defs/sha256"
        },
        "forget_fence_epoch": {
          "$ref": "#/$defs/forgetFenceEpoch"
        },
        "prev_record_digest": {
          "oneOf": [
            {
              "$ref": "#/$defs/sha256"
            },
            {
              "type": "null"
            }
          ]
        },
        "record_digest": {
          "$ref": "#/$defs/sha256"
        },
        "delivery_id": {
          "type": "string",
          "minLength": 1
        },
        "delivery_attempt_id": {
          "type": "string",
          "minLength": 1
        },
        "agent_context_session_id": {
          "type": "string",
          "minLength": 1
        },
        "inference_request_id": {
          "type": "string",
          "minLength": 1
        },
        "final_request_boundary_id": {
          "type": "string",
          "minLength": 1
        },
        "adapter_ack_id": {
          "type": "string",
          "minLength": 1
        },
        "protected_zone_integrity_ref": {
          "type": "string",
          "minLength": 1
        },
        "adapter_ack_digest": {
          "$ref": "#/$defs/sha256"
        },
        "apply_coverage": {
          "const": "FULL"
        },
        "permission_capability_epoch": {
          "$ref": "#/$defs/permissionCapabilityEpoch"
        },
        "forget_fence_cursor": {
          "$ref": "#/$defs/forgetFenceCursor"
        }
      }
    }
  }
}
```
