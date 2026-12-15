---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "consistency-recovery normative contract: content-addressed-blob-gc-and-schema-migration-contract"
    canonical_scope_id: "consistency-recovery/content-addressed-blob-gc-and-schema-migration-contract"
    canonical_scope_keywords:
      - "consistency-recovery"
      - "content-addressed-blob-gc-and-schema-migration-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/content-addressed-blob-gc-and-schema-migration-contract.md"
---

# Content-Addressed Blob Atomic Write, Fence-Safe Two-Phase GC, and Versioned Schema Migration Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [10-storage-consistency/content-addressed-blob-gc-and-schema-migration-contract.md](../../../10-storage-consistency/content-addressed-blob-gc-and-schema-migration-contract.md)
- Source revision: dfd86ecc78f06a57dc6f59bc09cb9b6fecc3248b

## 1. Scope and Non-Overlap Authority

This normative contract resolves `Wave SR23-01` (`I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; closing `ADR-TEC-002` and `SC-5D-04`) by defining D5 content-addressed blob atomic writes and sharding, fence-safe two-phase blob GC, and versioned schema migration compatibility. Embedded journal durability and checkpointing is delegated to `SR18-04 (#3442)`, Phase-2 D1/D4 split `fencing_epoch` to `SR19-05 (#3459)`, and short-transaction intent/lease state machine to `SR20-05 (#3472)`. Planned Stage-2 anchors: `13-engineering-decisions/decision-register.md` and `10-storage-consistency/storage-physical-consistency-contract.md`.

## 2. `ContentAddressedBlobWriteAndShardContractV1` and `FenceSafeTwoPhaseBlobGcContractV1`

1. Blobs shard under `blobs/sha256/<digest[0:2]>/<digest[2:4]>/<digest>` (65,536 leaf directories) with same-mount `.staging/` and `.quarantine/`.
2. Six-step atomic write: exclusive temp-object creation (owner-only permissions) -> streaming SHA-256 -> durable flush of temp object -> atomic non-overwriting publish -> durable flush of parent shard directory -> read-only immutability.
3. Deduplication pre-check MUST verify active `ForgetFence` tombstones and block resurrection/reuse of forgotten objects (`I-20`).
4. Two-lane GC (`MARK -> QUARANTINE_AND_ANTI_RESURRECTION_REVERIFY -> SWEEP`): `normal_orphan_lane` (with grace period `[TO_VALIDATE]`) and `forget_fence_priority_lane` (bypassing normal grace, bound to `max_physical_reclaim_sla_seconds [TO_VALIDATE]`).
5. `authoritative_pin_root_set` MUST union `D1_COMMITTED_REFS | D4_COMMITTED_REFS | IN_FLIGHT_PRIVATE_STAGED | IN_FLIGHT_PENDING_D1 | IN_FLIGHT_PENDING_D4 | ACTIVE_SNAPSHOT_EXPORT_PINS`.

## 3. `VersionedSchemaMigrationCompatibilityContractV1` and Error Codes

1. Monotonic `uint32` version aligns the store's native schema-version header with `aimba_schema_migrations` (`migration_id`, `phase` in `{EXPAND, MIGRATE_DATA, CONTRACT}`, `checksum_sha256`, `min_compatible_app_version`).
2. Enforces `N`/`N-1` read/write compatibility, mandatory pre-migration atomic snapshot backup, and strict ban on direct raw-catalog mutation; Phase-2 distributed relational backends require non-blocking constraint validation, online concurrent index builds, `lock_timeout_ms [TO_VALIDATE]`, and dry-run checks.
3. Error codes: `ERR_BLOB_WRITE_*`, `ERR_BLOB_READ_DIGEST_MISMATCH`, `ERR_BLOB_GC_EPOCH_STALE`, `ERR_BLOB_GC_ROOT_SNAPSHOT_FAILED`, `ERR_BLOB_GC_RESURRECTION_ABORT`, `ERR_BLOB_GC_PIN_VIOLATION`, `ERR_BLOB_GC_FORGET_SLA_BREACH`, `ERR_SCHEMA_MIG_VERSION_MISMATCH`, `ERR_SCHEMA_MIG_CHECKSUM_DRIFT`, `ERR_SCHEMA_MIG_DOWNGRADE_LOCKED`, `ERR_SCHEMA_MIG_PARTIAL_STATE`, `ERR_SCHEMA_MIG_LOCK_TIMEOUT`, `ERR_SCHEMA_MIG_FORBIDDEN_DESTRUCTIVE_DDL`, `ERR_SCHEMA_MIG_BACKUP_FAILED`.

## 4. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR23-01-01` | Power-loss/crash injection around `rename` leaves zero half-written readable blobs and durable parent dir. |
| `GATE-SR23-01-02` | Concurrent `IN_FLIGHT_PENDING_D1/D4` writes and GC yield `0` premature deletions via `authoritative_pin_root_set`. |
| `GATE-SR23-01-03` | `forget_fence_priority_lane` SLA and anti-resurrection dedup test achieves `0` `I-20` leaks. |
| `GATE-SR23-01-04` | Bit-flip/digest mismatch on read returns `ERR_BLOB_READ_DIGEST_MISMATCH` without silent fallback. |
| `GATE-SR23-01-05` | Interrupted/drifted/downgraded schema migration fails closed with equivalent backup restoration. |
| `GATE-SR23-01-06` | `I-23`/`I-24` bilingual mirrors match 100% across sections, fields, and error codes. |
