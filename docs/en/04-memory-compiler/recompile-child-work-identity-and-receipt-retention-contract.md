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
    source: "04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md"
---
- Source: [`04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md`](../../../04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md)
- Source revision: 3560b7ef6cc07719c40858e1abd8a58a1e0e991c

# Recompile Child-Work Identity, Joint E/I Ingress Receipt Retention & Compiler-Outcome Disposition Contract (`CM16-03`)

- **Tracking Issue**: `#3492` (`CM16-03`, closes `OPEN-D-RECOMPILE-01`)
- **Stage 1 Zero-Collision Delivery (Proposed Draft Pending Owner D Reconciliation)**: Standalone `Draft` (`Non-Canonical`) memory-compiler contract proposing the resolution for `OPEN-D-RECOMPILE-01`, joint E/I ingress receipt retention, and compiler outcome disposition gaps in `04-memory-compiler/compiler-state-and-producer-admission.md` and `04-memory-compiler/compiler-overview.md`. Until Stage-2 canonical back-links and explicit `Owner D` ratification land, `04-memory-compiler/compiler-state-and-producer-admission.md` remains authoritative for `OPEN-D-RECOMPILE-01`.
- **Invariants**: `I-05`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner E`; Co-reviewers `Owner D`, `Owner I`.

## 1. `RecompileChildWorkIdentityContract` (`OPEN-D-RECOMPILE-01`)

- **Immutable Child Allocation (`#4244` Arbitration Aligned with `CM15-05` §2 & `SR20-01` §2)**: Recompilation of a `Terminal` parent MUST allocate a distinct, immutable child `ProducerWorkItemId` (`work_item_id != parent_work_item_id`); reopening or mutating a terminal parent is strictly prohibited (whereas non-terminal retries/DLQ replays reuse the active `ProducerWorkItemId` with a new `AttemptId`/`LeaseId` per `CM15-05` §2).
- **Required Fields**: `work_item_id`, `parent_work_item_id` (terminal parent in same `tenant_id`/`scope_id`), `root_event_ref` (exact match to parent, `I-05`), `derivation_run_id` (`UUIDv7`), `recompile_depth = parent.recompile_depth + 1` (`<= max_recompile_depth [TO_VALIDATE]`), `min_inherited_forget_fence_generation = max(parent.effective_forget_fence_generation, current_active_forget_fence(scope_id, root_event_ref))`, `recompile_reason_code` (closed 7-value enum: `SCHEMA_UPGRADE | MODEL_UPGRADE | POLICY_REVALUATION | REPAIR_PARTIAL | OPERATOR_REPLAY | PROVENANCE_BACKFILL | SAFETY_RECHECK`), `acl_ceiling_digest` (`child <= parent`, `I-13`), `compiler_config_digest`.
- **Dual Tombstone Barrier (`I-20`)**: Both admission AND the `Owner D` commit barrier MUST verify `ForgetFence`; any hit fails closed with `REJECTED (FORGET_FENCE_TOMBSTONED)` and zero `Owner D` writes.

## 2. `IngressReceiptRetentionAndErasureContract`

- **Zero-Plaintext `IngressIdempotencyReceipt`**: `tenant_scope_hash`, `idempotency_key_hash` (keyed HMAC under `Owner I` `K_receipt_tenant`), `request_digest_sha256`, `work_item_id`, `outcome_class`, `forget_fence_generation`, `created_at_utc`, `expires_at_utc`, `erasure_state` (`ACTIVE | TOMBSTONED_ERASED | CRYPTO_SHREDDED`). Plaintext or PII fields are strictly forbidden.
- **Bounded Retention Horizon & Stalled-Work Watchdog (`I-16`, `I-22`)**: Enforces `min_replay_window <= receipt_ttl <= max_compliance_retention` (initial candidates `24h / 7d / 30d [TO_VALIDATE]`) and a strict watchdog bound `max_in_flight_work_duration < max_compliance_retention` (initial candidate `<= 24h [TO_VALIDATE]`). `IN_FLIGHT` receipts MUST NOT expire before the bound `ProducerWorkItemId` reaches a terminal state; any work item remaining `IN_FLIGHT` when `max_in_flight_work_duration` elapses MUST be forcibly transitioned by the admission watchdog to terminal `REJECTED (IN_FLIGHT_TIMEOUT)` with a monotonic lease-fence bump (rejecting any late worker commit fail-closed), guaranteeing receipt expiration strictly within `max_compliance_retention` without risking duplicate execution.
- **Payload Mismatch & Erasure**: Replaying an active `idempotency_key_hash` with a differing `request_digest_sha256` MUST fail closed with `IDEMPOTENCY_KEY_PAYLOAD_MISMATCH`. `ForgetFence` transitions matching receipts to `TOMBSTONED_ERASED`; scope/tenant erasure destroys `K_receipt_tenant` (`CRYPTO_SHREDDED`).

## 3. `CompilerOutcomeDispositionMatrix`

- **Strict Non-Conflation**: None of the 6 compiler outcomes (`NO_CANDIDATE`, `PARTIAL`, `REVIEW_REQUIRED`, `DEFERRED`, `REJECTED`, `QUARANTINED`) may ever enter `Owner D`'s `MemoryLifecycleState`.
- **Side-Effect & Re-Admission Rules**: Only validated subsets of `PARTIAL` commit to `Owner D` via the `CM15-05` barrier; `NO_CANDIDATE`, `REVIEW_REQUIRED`, `DEFERRED`, `REJECTED`, and `QUARANTINED` emit zero `Owner D` writes. `REVIEW_REQUIRED` and `QUARANTINED` hold encrypted `Owner I` staging refs with bounded TTL (`[TO_VALIDATE]`) and immediate `ForgetFence` shredding. All re-admissions from a `Terminal` parent work item mint a distinct immutable child `ProducerWorkItemId` (whereas non-terminal retries and DLQ replays reuse the active `ProducerWorkItemId` with a rotated `AttemptId`/`LeaseId` per §1 and `CM15-05` §2), except `FORGET_FENCE_TOMBSTONED`, which is permanently non-re-admissible.

## 4. Falsifiable Conformance Gates (`GATE-CM16-03-01`..`06`)

1. **`GATE-CM16-03-01`**: Recompile on terminal `P_1` mints `P_2 != P_1`, keeps `P_1` byte-immutable, and preserves `root_event_ref` (`I-05`, `I-16`).
2. **`GATE-CM16-03-02`**: Recompile against a `ForgetFence`-covered `root_event_ref` (even with forged stale fence generation) fails closed with `REJECTED (FORGET_FENCE_TOMBSTONED)` and zero `Owner D` writes (`I-20`).
3. **`GATE-CM16-03-03`**: `IngressIdempotencyReceipt` schema linter rejects plaintext/PII fields and enforces `min_replay_window <= receipt_ttl <= max_compliance_retention` (`I-20`, `I-22`).
4. **`GATE-CM16-03-04`**: Replaying an active `idempotency_key_hash` with modified `request_digest_sha256` fails with `IDEMPOTENCY_KEY_PAYLOAD_MISMATCH`; `IN_FLIGHT` receipts are never swept mid-execution (`I-16`).
5. **`GATE-CM16-03-05`**: Persisting any of the 6 compiler outcomes into `Owner D` `MemoryLifecycleState` or re-admitting `FORGET_FENCE_TOMBSTONED` fails CI (`I-05`, `I-13`, `I-20`).
6. **`GATE-CM16-03-06`**: Root + `docs/en/` + `docs/zh-CN/` mirrors ship with 1:1 parity, matching enums, and matching gate IDs (`I-23`/`I-24`).
