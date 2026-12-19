---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
    source: "04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md"
---

- Source: [04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md](../../../04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md)
- Source revision: 555e27918bf9e2fd94a3148f7bffab4d62158b43

# EventRef Pre-Registration Ledger, Single-Use Fencing Token & Private Staging Isolation Contract (CM15-05)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3421` (`CM15-05`) sealing three high-risk race and isolation gaps in `04-memory-compiler/compiler-state-and-producer-admission.md`: pre-`MemoryRef` `EventRef` pre-registration against Forget escapes, composite recompile/attempt identity + single-use `VisibilityFenceToken`, and physically isolated encrypted private staging. Zero overlap with `CM14` (`#3391`) and `#3376`.
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner D` (Governance, Forget Fence & `VisibilityFenceToken`) and `Owner I` (Auth & Isolation, zero-reader staging & key lifecycle).
- **Invariants**: Enforces `I-13`, `I-16`, `I-20`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-state-and-producer-admission.md` are deferred until overlapping Open PRs merge.

## 2. `EventRefPreRegistrationLedger` (Identity Mapping, Recompile Separation & Atomic Barrier Serialization)
- **Canonical Field Mapping & Recompile/Attempt Separation (`I-16`, Aligned with `compiler-state-and-producer-admission.md` Phase 3.6 §2–3)**:
  - **Non-Terminal Retries/DLQ Replays vs. Terminal Recompilation (`#4244` Arbitration Aligned with `CM16-03` §1 & `SR20-01` §2)**: For an active (non-terminal) logical work item, `LogicalWorkItemId` maps 1:1 to `ProducerWorkItemId`, preserving that barrier identity across retries and DLQ replays (each retry allocating a new `AttemptId`/`LeaseId`) without minting duplicate D-side registrations. Because `Terminal` `ProducerWork` states are strictly absorbing (`SR20-01` §2 & `forget-fence-operation-and-publication-gate.md` §4), recompiling a `Terminal` parent MUST NEVER reopen or reuse the parent `ProducerWorkItemId`; instead it MUST allocate a distinct, immutable child `ProducerWorkItemId` (`work_item_id != parent_work_item_id`) carrying `parent_work_item_id`, exact `root_event_ref`, and a fresh `DerivationRunId` (`04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md` `CM16-03` §1).
  - Each registration record MUST bind `{ producer_work_item_id, parent_work_item_id (nullable for root), root_event_ref, registration_id, canonical_request_digest, source_lineage, derivation_run_id, attempt_id, lease_id, scope_id, source_event_refs[], state }` where `canonical_request_digest` is `RFC8785-JCS+SHA256` over the compile intent and `source_lineage`.
  - Execution attempts are isolated via `AttemptChildId(producer_work_item_id, derivation_run_id, attempt_id)`: retries of a non-terminal item allocate a new `AttemptId` under the same `ProducerWorkItemId`, whereas recompiles of a `Terminal` parent mint a distinct child `ProducerWorkItemId` + new `DerivationRunId`.
- **Admission, Idempotency, Lost-ACK Recovery & `idx_by_event_ref` Ownership (`I-20`)**:
  - Before `LeaseId`/`AttemptId` allocation or Tier 0/Tier 1 compute, `RegisterProducerWork(producer_work_item_id, canonical_request_digest, source_lineage)` MUST obtain an `ACCEPTED` `RegistrationReceipt` (`registration_id`) and Owner D child/re-admission decision.
  - Duplicate `RegisterProducerWork` with identical `(producer_work_item_id, canonical_request_digest)` MUST return the existing `RegistrationReceipt`; differing `canonical_request_digest` MUST fail closed with `REGISTRATION_DIGEST_CONFLICT`.
  - On lost ACK or crash before receipt persistence, the compiler MUST enter `D_REGISTRATION_PENDING` / `UNKNOWN_RECONCILIATION` and query Owner D by `(producer_work_item_id, canonical_request_digest)` before any retry or cleanup.
  - Owner D MUST own the authoritative `idx_by_event_ref` barrier index, updated atomically within `RegisterProducerWork` at the same durable linearization point as `InstallForgetFence` (capturing `ProducerRegistryVersion` and `ProducerRegistrationHighWater`), so Owner D Forget queries `idx_by_event_ref` directly and intercepts 100% of pre-`MemoryRef` in-flight attempts with zero race window.

## 3. `SingleUseFencingVisibilityTransition` (Atomic 7-Check CAS/ACID Promotion via `PublishDerivedIfFenceCurrent`)
- Before promoting staged artifacts to visible storage, Owner D issues a short-lived signed `VisibilityFenceToken` (`TTL <= 5000 ms`) bound to `attempt_child_id`, `producer_work_item_id`, `permission_epoch`, `lease_id`, `staged_payload_digest`, and monotonic `fence_seq`.
- Aligned with `PublishDerivedIfFenceCurrent`, storage MUST execute ALL 7 checks, token consumption, and visibility transition inside a **single atomic CAS/ACID transaction**:
  1. Verify `token_id` is absent from `consumed_fence_tokens` AND atomically insert/consume `token_id` into `consumed_fence_tokens` within the same transaction (single-use anti-replay);
  2. `now <= token.expires_at` (`TTL <= 5000 ms`) AND `AttemptId`/`LeaseId` remains active, unfenced, and non-superseded;
  3. Owner I authorization decision permits target `scope_id` AND `token.permission_epoch` equals current `i_permission_epoch`;
  4. Complete `DependencyReceipt` is verified in Owner D's dependency ledger for all `source_event_refs[]` and derived dependencies;
  5. `fence_seq` is strictly greater than the logical item's currently committed sequence (anti-zombie write);
  6. `local_forget_watermark` and Owner D `ForgetFence` do not match any `source_ancestor`, `source_event_refs[]`, or target `scope_id`;
  7. Actual staged content digest equals `staged_payload_digest`.
- Any check failure MUST atomically roll back (leaving `token_id` unpromoted) and return `FORGET_FENCE_BLOCKED`, `PERMISSION_EPOCH_STALE`, or `CANONICAL_VERSION_CONFLICT`. Any `UNKNOWN` or `UNAVAILABLE` authority/commit-ACK state MUST NOT promote, MUST remain in `UNKNOWN_RECONCILIATION` / `D_REGISTRATION_PENDING`, and MUST reconcile via idempotent query by `(producer_work_item_id, canonical_request_digest)` before retry or cleanup.

## 4. `PrivateStagingIsolationContract` (Namespace, Ephemeral DEK & Ops Exclusion)
- **Physical Namespace Isolation (`I-13`)**: Staged artifacts reside exclusively under `private_staging/{scope_id}/{attempt_child_id}` (never sharing tables/prefixes with committed memories); all normal retrieval/context reader roles have **zero read privilege**.
- **Per-Attempt Ephemeral DEK (`I-20`)**: Each `AttemptChildId` encrypts staged payloads with a unique ephemeral AEAD DEK; upon Forget or attempt termination, immediate DEK zeroization performs instant crypto-shredding followed by async block reclamation.
- **Operational Byproduct Exclusion**: `private_staging/**` MUST be explicitly excluded from routine backups, PITR archives, and external CDC streams.

## 5. Falsifiable Verification Gates (`GATE-CM-STG-01`..`06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-STG-01` | Identity mapping, `RegisterProducerWork` & `idx_by_event_ref` | Reuses `ProducerWorkItemId` on non-terminal retries/DLQ replays while minting a distinct child `ProducerWorkItemId` (`work_item_id != parent_work_item_id`, aligned with `CM16-03` §1) on `Terminal` recompiles; enforces `RegistrationId` + `canonical_request_digest` idempotency/`REGISTRATION_DIGEST_CONFLICT`, `UNKNOWN_RECONCILIATION` lost-ACK query, and Owner D `idx_by_event_ref` ownership. |
| `GATE-CM-STG-02` | Atomic pre-`MemoryRef` Forget serialization (`I-20`) | Owner D child/re-admission decision and shared atomic linearization between `RegisterProducerWork` (`idx_by_event_ref`) and `InstallForgetFence` block `100%` of in-flight pre-`MemoryRef` attempts. |
| `GATE-CM-STG-03` | Atomic 7-check `VisibilityFenceToken` (`I-16`) | Single-tx `PublishDerivedIfFenceCurrent` checks: single-use `consumed_fence_tokens`, `TTL <= 5000 ms` + active `AttemptId`/`LeaseId`, Owner I auth + `PermissionEpoch`, complete `DependencyReceipt`, monotonic `fence_seq`, ancestor/scope `ForgetFence`, `staged_payload_digest`, and `UNKNOWN` fail-closed recovery. |
| `GATE-CM-STG-04` | Private staging & ephemeral DEK (`I-13`/`I-20`) | `private_staging/{scope_id}/{attempt_child_id}` enforces zero reader access and per-attempt ephemeral DEK crypto-shredding. |
| `GATE-CM-STG-05` | Backup/PITR/CDC exclusion | `private_staging/**` explicitly excluded from backups, PITR archives, and external CDC streams. |
| `GATE-CM-STG-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
