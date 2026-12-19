---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3225"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror for #3225 (PR #3587); verified against root blob 184e2b1abe9e7ad85dc65013af8843f3ac60fa12."
    usage_status: Active
    modification_status: Modified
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md"
---
# Storage Schema Versioning and Fail-Closed Migration Contract
- Source: [Normative source specification](../../../10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md)
- Source revision: c4b13aeece463cf62b62a12686d06cc57558c5a5
- Chinese counterpart: [存储 Schema 显式版本演进与防自愈 Fail-Closed 迁移契约](../../zh-CN/10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md)
**Authority & Scope:** Pure-architecture normative specification under `10-storage-consistency/` for Issue #3225 (superseding closed #3133; atomic split 2/2 from PR #3244), anchored to `origin/release/2026-12-10`. Orthogonal to A1 (#3220) cryptographic signature boundaries: a Schema Manifest SHA-256 Fingerprint validates structural integrity only and MUST NOT substitute for cryptographic signatures. Concrete storage-engine implementations remain in external implementation repositories.
## 1. Canonical Schema Manifest, Fingerprint, and 9-Entrypoint Logical Topology
1. **Canonical JSON Schema Manifest & SHA-256 Fingerprint:** For every logical storage unit, the Schema Manifest enumerates all explicit structural objects (`entity`, `index`, `trigger`, `view`) excluding internal engine-managed metadata, normalizes unquoted ASCII whitespace runs in schema definitions to single spaces and trims outer whitespace (preserving quoted identifiers/literals), combines column/attribute metadata sorted by `(ordinal, name)`, serializes entries sorted lexicographically by `(object_type, name)` into RFC 8785 (JCS) key-sorted Canonical JSON, and computes its 64-char lowercase hex SHA-256 digest (`sha256_canonical_schema_manifest`). Canonical schema forms are pinned per target `schema_version`; structural fingerprints verify schema integrity only and MUST NOT replace A1 cryptographic signatures.
2. **Sole Ownership of `restore_anchor_binding`:** `restore_anchor_binding` belongs solely to the primary `MemoryStorage` logical unit (`primary-store`); it is NOT a tenth logical storage unit (staging copies exist transiently during restore verification only).
3. **9 Logical Entrypoints × Phase 1 Co-Located Layout (`target_version = 1`):** Anchored to `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` and V3 OD-01, Phase 1 co-locates logical entrypoints #1–#8 in `primary-store` (D1+D2+D4) and isolates #9 in `vector-shard` (D3):
| # | Logical Storage Entrypoint | Required Logical Entities | Phase 1 Logical Unit | Schema Manifest ID | Declared `schema_version` |
|---|---|---|---|---|---|
| 1 | `PrimaryMemoryStorage` | `memories`, `versions`, `version_content_trust`, `publication_preparations`, `idempotency`, `commit_log`, `canonical_forget_fences`, `canonical_authority_watermarks`, `canonical_commit_authority`, `authoritative_canonical_fences`, `fulltext_documents`, `memories_fulltext`, `fulltext_index_watermarks`, `fulltext_partition_authority`, `forget_cleanup_tasks`, `memory_transport_identities`, `memory_authorization_epochs`, `memory_authorization_grants`, `memory_forget_nonces`, `restore_anchor_binding` | `primary-store` (D1+D2+D4) | `manifest.primary.v1` | Shared `schema_version = 1` |
| 2 | `EventStore` | `accepted_events`, `event_payloads`, `compile_outbox` | `primary-store` (D4; Phase 2+ `event-store`) | `manifest.primary.v1` (or `manifest.event_store.v1`) | Shared `1` (detached `1`) |
| 3 | `AuthoritativeForgetFence` | `authoritative_forget_projections`, `authoritative_target_fences` | `primary-store` (D4; detached `authoritative-fence`) | `manifest.primary.v1` (or `manifest.authoritative_fence.v1`) | Shared `1` (detached `1`) |
| 4 | `AdmissionLedger` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` | `primary-store` (D4; detached `admission-ledger`) | `manifest.primary.v1` (or `manifest.admission_ledger.v1`) | Shared `1` (detached `1`) |
| 5 | `LegacyForgetFence` | `forget_fence`, `fence_meta` | `primary-store` (D4; detached `forget-fence`) | `manifest.primary.v1` (or `manifest.forget_fence.v1`) | Shared `1` (detached `1`) |
| 6 | `ConflictStore` | `conflict_sets`, `typed_supersedes` | `primary-store` (D1; detached `conflict-store`) | `manifest.primary.v1` (or `manifest.conflict_store.v1`) | Shared `1` (detached `1`) |
| 7 | `ContextVersionStore` | `context_versions`, `context_forget_fences` | `primary-store` (D1; detached `context-version-store`) | `manifest.primary.v1` (or `manifest.context_version_store.v1`) | Shared `1` (detached `1`) |
| 8 | `CasRecoveryCoordinator` | `cas_operation_ledger` | `primary-store` (Phase 1 MUST NOT split; shares unified single-UoW commit boundary) | `manifest.primary.v1` | Shared `schema_version = 1` |
| 9 | `VectorIndex` | `vector_documents`, `vector_watermarks` | Detached `vector-shard` (D3) | `manifest.vector_index.v1` | Independent `schema_version = 1` |
## 2. Deterministic Startup Gate, Gate-Before-DDL, and V0 Static Whitelist
**`RestoreFenced` Admission State:** `RestoreFenced` is the fail-closed admission state for a storage or migration scope whose schema, V0 whitelist, integrity, or recovery outcome is missing, invalid, or unverified. While active, the affected scope MUST NOT serve protected reads or writes, publish data, or activate a restore. It is an admission/fencing state, not a `schema_version` value or a migration-log phase. It MUST NOT be cleared by automatic schema repair; release requires a separately authorized recovery decision and successful verification of the applicable schema manifest and storage integrity. This contract does not transfer authority to clear the fence to the storage executor. `RestoreFenced` is also asserted whenever the offline anti-rollback / durability contract enters `QUARANTINE_FAIL_STOP`; clearing that terminal state under Owner D / Owner I authority-guided recovery is a prerequisite to lifting this admission fence.
**Mandatory Referential-Integrity Enforcement and Validation:** Every storage session (migration and runtime) MUST establish and verify strict referential-integrity enforcement immediately upon open, and session pools MUST enforce it on every newly created or reused session before any transaction or statement. Every schema migration step MUST execute a full referential-integrity check and require zero violations before committing that step, and MUST repeat the check during post-migration validation before `MigrationCommitted` or activation. Deferred constraint evaluation during entity rebuilds does not waive this requirement: referential-integrity validation MUST pass with zero violations prior to commit while enforcement remains active. Any violation or inability to establish enforcement MUST abort and roll back the migration fail-closed, retain `RestoreFenced` / unactivated state, and prohibit protected reads/writes or restore activation; automatic repair or fence release is prohibited.
1. **Startup Gate Priority (`target_version = 1`):**
   - **Priority 1 (Future Version Reject):** `schema_version > target_version` -> MUST immediately Fail-Closed and refuse open.
   - **Priority 2 (Fresh Empty Store Init):** `schema_version == 0` AND business entity count `== 0` -> pass empty-store gate first, execute bootstrap schema creation, then stamp `schema_version = 1`.
   - **Priority 3 (Controlled V0 Legacy Admission):** `schema_version == 0` AND business entity count `> 0` -> MUST NOT run blind idempotent schema auto-creation. Open proceeds to controlled V0->V1 migration ONLY IF the store's full Canonical Schema Manifest SHA-256 matches an exact registered entry in the static V0 whitelist; any partial migration residue, unknown entity/column/index, or corruption MUST Fail-Closed.
2. **Gate-Before-DDL Across All 9 Entrypoints:** All 9 logical entrypoints MUST pass `schema_version` + Canonical Manifest SHA-256 verification BEFORE executing any schema mutation (`CREATE`/`DROP`/`ALTER`). Open-time auto-DDL bypasses on any entrypoint (including fence stores) are explicitly prohibited.
3. **Anti-Self-Healing Fail-Closed Rule:** For an initialized store (`schema_version == target_version`), any missing required entity, Canonical Manifest SHA-256 mismatch, or structural corruption MUST immediately Fail-Closed; silent self-healing entity recreation is MUST NOT.
4. **V0 Static Whitelist Governance & 7-Entry Matrix:** The sole repository JSON target path is frozen as `10-storage-consistency/v0-v1-schema-fingerprint-whitelist.json` (materialization as a standalone `.json` asset is gated on explicit repository-hygiene allowlist admission in a separate governance PR; runtime dynamic bypass, environment overrides, or manual injection are MUST NOT). Whitelist entries are deterministically derived from baseline V0 schema definitions and immutable once registered:
| # | `source_store_id` | `schema_version` | Logical Source Entrypoint | Exact Entity Set | Fingerprint Field |
|---|---|---|---|---|---|
| 1 | `legacy.event_store.v0` | `0` | `EventStore` | `accepted_events`, `event_payloads`, `compile_outbox` (3) | `sha256_canonical_schema_manifest` |
| 2 | `legacy.admission_ledger.v0` | `0` | `AdmissionLedger` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` (8) | `sha256_canonical_schema_manifest` |
| 3 | `legacy.authoritative_forget_fence.v0` | `0` | `AuthoritativeForgetFence` | `authoritative_forget_projections`, `authoritative_target_fences` (2) | `sha256_canonical_schema_manifest` |
| 4 | `legacy.forget_fence.v0` | `0` | `LegacyForgetFence` | `forget_fence`, `fence_meta` (2) | `sha256_canonical_schema_manifest` |
| 5 | `legacy.conflict_store.v0` | `0` | `ConflictStore` | `conflict_sets`, `typed_supersedes` (2) | `sha256_canonical_schema_manifest` |
| 6 | `legacy.context_version_store.v0` | `0` | `ContextVersionStore` | `context_versions`, `context_forget_fences` (2) | `sha256_canonical_schema_manifest` |
| 7 | `legacy.primary_colocated.v0` | `0` | Co-located legacy `primary-store` | Primary + co-located legacy entities | `sha256_canonical_schema_manifest` |
5. **Non-Interchangeability & Two-Stage Verification:** `legacy.primary_colocated.v0` and the 6 single-source IDs (`#1`–`#6`) MUST NOT substitute for one another. Before reading or migrating any legacy detached store, each source store MUST pass individual V0 whitelist verification + full structural integrity verification (any mismatch -> immediate Fail-Closed, remain `RestoreFenced`). After all 19 entities are consolidated, target `primary-store` MUST pass composite `manifest.primary.v1` verification before `MigrationCommitted`.
## 3. Cross-Store Migration Log, Quiesced Snapshot Consistency, and 6-Category 19-Entity Consolidation
1. **Quiesced Snapshot Consistency (No Raw Journal Sidecar Copy):** Pre-migration snapshots MUST be created either under exclusive write quiescence with full durability-journal flush and zero residual un-checkpointed frames, or via an engine-native consistent online backup protocol into a self-contained single snapshot. Bare copying of unquiesced write-log sidecars is MUST NOT. SHA-256 digests are computed only on quiesced/consistent self-contained snapshots; rollback MUST re-verify full structural integrity and SHA-256.
2. **Atomic Coordination Log (`migration-state` record):** Persisted via the Cross-Platform Durable Atomic Publication Barrier (write staging record & flush to non-volatile media -> atomic visibility swap -> parent namespace/directory flush; fail-closed if durability cannot be guaranteed), tracking `MigrationPrepared -> MigrationSnapshotsVerified -> MigrationCommitted / MigrationRolledBack` with per-store snapshot location, snapshot SHA-256, target `schema_version`, and commit status. On restart with an unterminated migration-state record, recovery MUST inspect every store's `schema_version` and SHA-256; any half-crash before `MigrationCommitted` MUST atomically roll back from verified snapshots to `MigrationRolledBack` and MUST NOT silently overwrite committed stores or ignore mismatches.
3. **Same-Physical-Store Skip Guard:** Before cross-store copy, compare canonical storage identity of each source store against `primary-store`; identical physical stores skip copy and execute in-place `V0 -> V1` gate/upgrade only.
4. **Lock & Referential Topological Order (`D4 -> D1 -> D2 -> D3 -> D5`) and 19-Entity Mapping:** Migrate `D4` before `D1`, respecting referential order (`accepted_events` before `event_payloads` and `compile_outbox`), preserving all primary keys, foreign keys, `UNIQUE` constraints, and monotonic sequence high-water marks:
| Category | Domain | Entities (19 Total) | Key Constraints & Special Invariants |
|---|---|---|---|
| `EventStore` | `D4` | `accepted_events`, `event_payloads`, `compile_outbox` (3) | Monotonic `event_row`/`outbox_row` sequence high-water preserved; `UNIQUE(producer_actor_ref, idempotency_key)`; FK `event_row -> accepted_events(event_row) ON DELETE RESTRICT`. |
| `AdmissionLedger` | `D4` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` (8) | `admission_meta` `CHECK(singleton=1)`; monotonic `producer_work`/`dependency_edges` sequence high-water preserved; exact `UNIQUE` & signature columns preserved. |
| `AuthoritativeForgetFence` | `D4` | `authoritative_forget_projections`, `authoritative_target_fences` (2) | PK `namespace_key` and `(target_kind, target_id)`; preserve monotonic `d_fence_generation`, `d_commit_cursor`, `i_permission_epoch`. |
| `LegacyForgetFence` | `D4` | `forget_fence`, `fence_meta` (2) | `UNIQUE(fence_seq)`, `CHECK(singleton=1)`. Local `fence_seq`/`next_seq` MUST NOT be promoted or masqueraded as D-issued `d_fence_generation`. |
| `ConflictStore` | `D1` | `conflict_sets`, `typed_supersedes` (2) | PK `conflict_set_id`, `supersedes_id`; `UNIQUE(predecessor_id, successor_id)`. |
| `ContextVersionStore` | `D1` | `context_versions`, `context_forget_fences` (2) | `UNIQUE(context_id, sequence)`; PK `(ref_kind, ref_id)`. |
5. **Idempotency, Conflict Fail-Closed, and Pre/Post Digest Proof:** Any conflicting PK/UNIQUE payload, broken FK, generation/watermark/sequence regression, contradictory Fence row, or missing attribute MUST abort migration and hold `RestoreFenced`. Before `MigrationCommitted`, all 19 entities MUST pass 100% pre/post row-count equality, PK-sorted canonical row SHA-256 equality, and monotonic sequence high-water equality.
## 4. Machine-Checkable Negative Migration Verification Matrix
| Vector ID | Input Precondition & Violation | Expected Fail-Closed Outcome & State | Status |
|---|---|---|---|
| `MIG-NEG-01` | `schema_version == 0` non-empty store with unregistered schema / partial residue | Reject open (`SchemaVersionMismatch` / `WhitelistMiss`); zero schema mutations executed; remain `RestoreFenced`. | `NOT RUN` |
| `MIG-NEG-02` | `schema_version > 1` (future schema version) | Priority-1 immediate Fail-Closed; zero schema mutations or downgrade. | `NOT RUN` |
| `MIG-NEG-03` | `schema_version == 1` initialized store with a dropped required entity or index drift | Anti-self-healing Fail-Closed (`SchemaIntegrityViolation`); zero silent auto-recreation recovery. | `NOT RUN` |
| `MIG-NEG-04` | Any of the 6 single-source V0 stores (`legacy.event_store.v0` .. `legacy.context_version_store.v0`) fails V0 SHA-256 whitelist | Reject source store before migration; remain `RestoreFenced`. | `NOT RUN` |
| `MIG-NEG-05` | Cross-store fingerprint spoofing (`legacy.primary_colocated.v0` used for a single source store, or vice versa) | Violates non-interchangeability; Fail-Closed; remain `RestoreFenced`. | `NOT RUN` |
| `MIG-NEG-06` | Crash after `MigrationSnapshotsVerified` before `MigrationCommitted` | Restart reads migration-state record, rolls back from verified self-contained snapshots to `MigrationRolledBack`, re-verifies SHA-256 + structural integrity. | `NOT RUN` |
| `MIG-NEG-07` | Consolidation missing rows, PK-sorted row digest mismatch, or `d_fence_generation`/sequence high-water regression | Abort before `MigrationCommitted`; hold `RestoreFenced`; forbid traffic activation. | `NOT RUN` |
| `MIG-NEG-08` | Attempt to promote legacy `LegacyForgetFence.fence_seq`/`next_seq` into `AuthoritativeForgetFence.d_fence_generation` | Fail-Closed authority violation; hold `RestoreFenced`; forbid activation. | `NOT RUN` |
