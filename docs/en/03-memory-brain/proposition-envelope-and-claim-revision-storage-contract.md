---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    source: "03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md"
---
- Source: [`03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md`](../../../03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md)
- Source revision: 12ef76ef8aa24b93709ef7bc463d3d2ba50c2f78

# Opaque Proposition Envelope Storage & `ClaimRevision` Linkage Contract (`SR22-01`)

- **Tracking Issue**: `#3524` (`SR22-01`)
- **Stage 1 Zero-Collision Delivery**: Standalone memory-brain contract resolving the `ADR-BLOCKED` (`B-ADR-FACT-CLAIM-001`) envelope isolation and `INT-P1-02` (`ClaimRevision`) gaps in `03-memory-brain/canonical-memory-store.md` and `03-memory-brain/memory-brain-overview.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants & ADR**: `I-04`, `I-05`, `I-14`, `I-16`, `I-20`, `I-23`, `I-24`; semantic model converged via landed `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` (`OPTION_A_RATIFIED` semantic model; physical DDL/wire encoding remains `OPEN` with zero premature DDL freeze).
- **Owners**: Primary `Owner D`; Co-signers `Owner A`, `Owner B`, `Owner E`, `Owner F`, `Owner G`, `Owner I`.

## 1. `OpaquePropositionEnvelopeStorageContract` (`INT-P0-01`)

- **10 Mandatory Fields (Zero Premature Fact/Claim DDL or Wire Freeze)**:
  1. `proposition_ref_id`
  2. `envelope_schema_tag`
  3. `adr_resolution_state` (`ADR_BLOCKED_OPAQUE | OPTION_A_RATIFIED | OPTION_B_RATIFIED`)
  4. `scope_id`
  5. `forget_fence_generation`
  6. `linked_memory_version_ids[]`
  7. `conflict_group_id`
  8. `opaque_payload_bytes`
  9. `payload_sha256`
  10. `idempotency_key`
- **Idempotency (`I-16`)**: Replaying the same `idempotency_key` with differing `payload_sha256` or key metadata MUST fail closed with `CONFLICT_IDEMPOTENCY_MISMATCH`.
- **Physical Erasure (`I-20`)**: When `ForgetFence` advances over a proposition envelope, storage MUST physically wipe `opaque_payload_bytes` and return `FORGOTTEN_TOMBSTONED` (logical-only flagging is forbidden).
- **No Premature Freeze**: Internal Fact/Claim columns, wire schemas, or DDL definitions remain strictly un-frozen while `adr_resolution_state == ADR_BLOCKED_OPAQUE`.

## 2. `ClaimRevisionLinkageCandidateContract` (`INT-P1-02`)

- **Immutable `N:M` Linkage**: Binds `ClaimRevisionRef <-> MemoryVersionRef` with append-only, acyclic `supersedes_revision_refs[]`.
- **Compaction Guard**: Compaction MUST NOT reclaim baseline `MemoryVersionRef` records referenced by any active `ClaimRevisionRef`.
- **Forget Cascade**: ForgetFence activation cascades affected revision links to `DEGRADED_OR_TOMBSTONED_BY_FORGET`.
- **Fail-Closed Orphan Links**: Reading a `ClaimRevisionRef` whose target `MemoryVersionRef` is missing MUST fail closed with `ERR_ORPHAN_REVISION_LINK`; silent degradation or null-padding is prohibited.

## 3. `PostADRZeroDowntimeMigrationReadinessSpec`

- **5-Phase Neutral Evolution State Machine**:
  1. `Expand` -> 2. `Dual-Write` -> 3. `Deterministic Backfill` -> 4. `Dual-Read Parity Verification` -> 5. `Contract`
- **ADR Neutrality**: Remains strictly neutral across `Option A` and `Option B` of `B-ADR-FACT-CLAIM-001`, requiring deterministic dual-read parity checks before entering `Contract`.

## 4. Falsifiable Acceptance Gates (`GATE-SR22-01-01`..`06`)

1. **`GATE-SR22-01-01`**: Contract contains zero premature DDL or wire-format freezes for undecided internal Fact/Claim fields.
2. **`GATE-SR22-01-02`**: Idempotency mismatch injection deterministically returns `CONFLICT_IDEMPOTENCY_MISMATCH` (`I-16`).
3. **`GATE-SR22-01-03`**: Advancing `ForgetFence` physically zeroes `opaque_payload_bytes` and returns `FORGOTTEN_TOMBSTONED` (`I-20`).
4. **`GATE-SR22-01-04`**: Cycle injection in `supersedes_revision_refs[]` or orphan target references fail closed with `ERR_ORPHAN_REVISION_LINK`.
5. **`GATE-SR22-01-05`**: The 5-phase zero-downtime state machine defines falsifiable Dual-Read Parity verification criteria for both Option A and Option B.
6. **`GATE-SR22-01-06`**: English/Chinese bilingual mirrors and Stage 1 zero-collision checks pass 100% (`I-23`/`I-24`).
