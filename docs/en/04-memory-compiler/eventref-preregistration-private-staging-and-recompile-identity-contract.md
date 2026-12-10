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
- Source revision: eaad85e03130ad05938cb7014fb3c25572127427

# EventRef Pre-Registration Ledger, Single-Use Fencing Token & Private Staging Isolation Contract (CM15-05)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3421` (`CM15-05`) sealing three high-risk race and isolation gaps in `04-memory-compiler/compiler-state-and-producer-admission.md`: pre-`MemoryRef` `EventRef` pre-registration against Forget escapes, two-tier recompile identity + single-use `VisibilityFenceToken`, and physically isolated encrypted private staging. Zero overlap with `CM14` (`#3391`) and `#3376`.
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner D` (Governance, Forget Fence & `VisibilityFenceToken`) and `Owner I` (Auth & Isolation, zero-reader staging & key lifecycle).
- **Invariants**: Enforces `I-13`, `I-16`, `I-20`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-state-and-producer-admission.md` are deferred until overlapping Open PRs merge.

## 2. `EventRefPreRegistrationLedger` (Two-Tier Identity & Pre-Compute Registration)
- **Two-Tier Identity Model (`I-16`)**:
  - `LogicalWorkItemId`: stable across retries and recompiles.
  - `AttemptChildId(parent_work_item_id, recompile_generation, attempt_seq)`: uniquely identifies each execution attempt or recompile generation.
- **Mandatory Pre-Compute Registration (`I-20`)**: Before starting Tier 0/Tier 1 compute, every compiler MUST register `{ attempt_child_id, parent_work_item_id, scope_id, source_event_refs[], state: PREREGISTERED }` and maintain secondary index `idx_by_event_ref`. Owner D Forget queries `idx_by_event_ref` to intercept all pre-`MemoryRef` in-flight attempts immediately.

## 3. `SingleUseFencingVisibilityTransition` (Atomic 5-Check CAS/ACID Promotion)
- Before promoting staged artifacts to visible storage, Owner D issues a short-lived signed `VisibilityFenceToken` (`TTL <= 5000 ms`) bound to `attempt_child_id`, `staged_payload_digest`, and monotonic `fence_seq`.
- Storage MUST execute ALL 5 checks and visibility transition inside a **single atomic CAS/ACID transaction**:
  1. `token_id` is absent from `consumed_fence_tokens` (single-use anti-replay);
  2. `now <= token.expires_at` (`TTL <= 5000 ms`);
  3. `fence_seq` is strictly greater than the logical item's currently committed sequence (anti-zombie write);
  4. `local_forget_watermark` does not match `scope_id` or any `source_event_refs[]`;
  5. Actual staged content digest equals `staged_payload_digest`.
  Any failure atomically rolls back and returns `FORGET_FENCE_BLOCKED` or `CANONICAL_VERSION_CONFLICT`.

## 4. `PrivateStagingIsolationContract` (Namespace, Ephemeral DEK & Ops Exclusion)
- **Physical Namespace Isolation (`I-13`)**: Staged artifacts reside exclusively under `private_staging/{scope_id}/{attempt_child_id}` (never sharing tables/prefixes with committed memories); all normal retrieval/context reader roles have **zero read privilege**.
- **Per-Attempt Ephemeral DEK (`I-20`)**: Each `AttemptChildId` encrypts staged payloads with a unique ephemeral AEAD DEK; upon Forget or attempt termination, immediate DEK zeroization performs instant crypto-shredding followed by async block reclamation.
- **Operational Byproduct Exclusion**: `private_staging/**` MUST be explicitly excluded from routine backups, PITR archives, and external CDC streams.

## 5. Falsifiable Verification Gates (`GATE-CM-STG-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-STG-01` | Two-tier identity & pre-registration | Declares `LogicalWorkItemId`, `AttemptChildId(parent_work_item_id, recompile_generation, attempt_seq)`, and `idx_by_event_ref`. |
| `GATE-CM-STG-02` | Pre-`MemoryRef` Forget interception (`I-20`) | Forget Fence queries `idx_by_event_ref` and blocks `100%` of in-flight pre-`MemoryRef` attempts. |
| `GATE-CM-STG-03` | Atomic 5-check `VisibilityFenceToken` (`I-16`) | Single-tx check of `consumed_fence_tokens`, `TTL <= 5000 ms`, monotonic `fence_seq`, `local_forget_watermark`, and `staged_payload_digest`. |
| `GATE-CM-STG-04` | Private staging & ephemeral DEK (`I-13`/`I-20`) | `private_staging/{scope_id}/{attempt_child_id}` enforces zero reader access and per-attempt ephemeral DEK crypto-shredding. |
| `GATE-CM-STG-05` | Backup/PITR/CDC exclusion | `private_staging/**` explicitly excluded from backups, PITR archives, and external CDC streams. |
| `GATE-CM-STG-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
