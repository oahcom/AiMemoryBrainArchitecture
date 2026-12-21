---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-123/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Proposed normative architecture addendum for Issue #3376; non-SSOT until merged and Owner-approved; zero runtime/CI conformance claimed."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "D-E closed-world producer inventory seal, work admission linearization, lease/DLQ fence guard, transitive dependency closure, and typed D/I publication gate addendum"
    canonical_scope_id: "memory-brain/forget-fence-producer-admission-and-gate-contract-addendum"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
      - "closed-world-inventory"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/forget-fence-producer-admission-and-gate-contract-addendum.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/forget-fence-producer-admission-and-gate-contract-addendum.md"
---
# Forget Fence Producer Admission, Linearization & Publication Gate Addendum

- Status: **Under-Review / Non-Canonical Mirror** (Proposed normative target for Issue #3376; pending Owner approval; zero runtime/CI conformance claimed).
- Source: [Normative source specification](../../../03-memory-brain/forget-fence-producer-admission-and-gate-contract-addendum.md)
- Source revision: dd1fd9f0b31eaf2b110522ac8fc91d9199b45054
- Scope: Zero-collision addendum to [forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md); does not touch `#3050`-locked files, `INDEX.md`, or `crates/**`, and strictly preserves the 24 canonical invariants (`I-01..I-24`).

## 1. Authority Boundaries & RFC 2119 Conventions

Owner D owns canonical `ForgetFence`, `ProducerRegistry`, barrier ledger, dependency inventory, and publish-gate semantics; Owner E owns compiler work/attempt/lease/retry/DLQ execution; Owner I owns `PermissionEpoch`, authorization decisions, anti-rollback Witness, and global Forget completeness. No tenth Owner exists outside Owners A–I. Keywords `MUST`, `MUST NOT`, `SHALL`, `SHOULD`, and `MAY` follow RFC 2119. This specification MUST NOT be interpreted as claiming runtime implementation or executed tests.

## 2. Six Cross-Authority Contracts (FFG-AG-01)

| Contract | Required Typed Fields | Normative Closure & Fail-Closed Rules |
|---|---|---|
| `ClosedWorldProducerInventorySeal` | `seal_id`, `inventory_epoch (Owner I ProducerDomainInventoryEpoch)`, `owner_d_registry_version`, `owner_i_inventory_digest`, `owner_a_reconciliation_ref`, `registered_domains[]`, `unregistered_or_unknown_domain_count`, `registration_policy=ZERO_AUTO_REGISTRATION`, `staging_isolation=PRIVATE_NAMESPACE_ENFORCED` | D/I/A closed-world reconciliation MUST bind `inventory_epoch` strictly to Owner I `ProducerDomainInventoryEpoch` (global domain catalogue; never interchangeable with Owner D `ProducerRegistrationHighWater` / `WorkItemBarrier`) and enforce `unregistered_or_unknown_domain_count == 0`. Unknown, unregistered, or disabled classes MUST NOT auto-register or admit work. Uncommitted artifacts MUST remain in `PRIVATE_NAMESPACE_ENFORCED`. Any missing domain or stale epoch MUST fail closed as `BLOCKED_REGISTRY_INCOMPLETE`. |
| `AuthoritySerializationAnchor` | `anchor_id`, `authority_scope`, `target_lineage_digest`, `op_kind (REGISTER_PRODUCER_WORK \| INSTALL_FORGET_FENCE)`, `serialization_order_token`, `work_seq`, `fence_generation`, `captured_high_water (Owner D ProducerRegistrationHighWater)`, `outcome (WORK_PRECEDES_FENCE \| FENCE_PRECEDES_WORK)` | `RegisterProducerWork` and `InstallForgetFence` MUST serialize in one linearizable ordering domain; `captured_high_water` MUST bind strictly to Owner D `ProducerRegistrationHighWater` (per-ForgetOperation admitted work ledger; never interchangeable with Owner I `ProducerDomainInventoryEpoch`, `FenceGeneration`, or `PermissionEpoch`). Under `WORK_PRECEDES_FENCE`, `work_seq <= captured_high_water` and the work MUST enter the immutable barrier. Under `FENCE_PRECEDES_WORK`, ordinary work MUST return `REJECTED_FENCED` (`CLEANUP_ONLY` MAY run without ordinary publication). Unprovable order MUST return `IN_FLIGHT_UNKNOWN` with artifact held `PRIVATE_STAGED_ONLY`. |
| `IdempotentResolutionEnvelope` | `idempotency_key`, `canonical_request_digest`, `resolution_state (COMMITTED_RECEIPT \| IN_FLIGHT_UNKNOWN \| ABSENT \| IDEMPOTENCY_CONFLICT)`, `authoritative_receipt_ref`, `observed_snapshot_cursor` | Every retry and timeout recovery MUST return one of the four explicit states. Same key with same digest MUST return the original receipt; same key with different digest MUST return `IDEMPOTENCY_CONFLICT`. Authorities MUST NOT fold `IN_FLIGHT_UNKNOWN` or timeouts into `ABSENT`; callers receiving `IN_FLIGHT_UNKNOWN` MUST stay fail-closed and MUST NOT mint a new key. |
| `LeaseAndDlqFenceGuard` | `work_item_id`, `attempt_id`, `lease_id`, `lease_epoch`, `dlq_state (ACTIVE \| LEASE_EXPIRED \| DLQ_PARKED \| REPLAYING \| TERMINAL)`, `no_further_publication_proof_ref`, `barrier_membership (OPEN \| CLOSED)` | `LEASE_EXPIRED` and `DLQ_PARKED` MUST NOT close a Forget Barrier. `lease_epoch` MUST increase monotonically; stale attempts MUST be rejected at dependency, publish, and terminal boundaries. A work item MAY transition to `TERMINAL` and close barrier membership only with verified `NoFurtherPublicationProof` and full output reconciliation. |
| `DependencyRegistrationReceipt` | `dependency_registration_id`, `derived_artifact_ref`, `work_item_id`, `derivation_run_id`, `direct_parent_refs[]`, `transitive_lineage_digest`, `declared_edge_count`, `committed_edge_count`, `visibility_stage=PRIVATE_STAGED_ONLY` | Transitive closure registration MUST atomically enforce `declared_edge_count == committed_edge_count >= 1`. Until all direct and transitive edges commit durably, the artifact MUST remain `PRIVATE_STAGED_ONLY` and MUST NOT be exposed to any index, cache, or delivery consumer. |
| `PublicationReceipt` | `publication_operation_id`, `derived_artifact_ref`, `work_item_id`, `attempt_id`, `lease_epoch`, `dependency_receipt_ids[]`, `fence_evidence: TypedFenceEvidence`, `permission_evidence: TypedPermissionEvidence`, `visibility_commit_ref`, `disposition (PUBLISHED \| REJECTED_FENCED \| REJECTED_PERMISSION \| REJECTED_INCOMPLETE \| QUARANTINED)` | `TypedFenceEvidence` (Owner D: `forget_fence_cursor`, `fence_generation`, `ancestor_coverage_digest`) and `TypedPermissionEvidence` (Owner I: `permission_epoch`, `authz_decision_ref`, `principal_scope_binding`) MUST be distinct, non-interchangeable wrapper types. Implementations MUST NOT compare, cast, conflate, or substitute permission approval for fence currency. Visibility flip MUST linearize atomically with both checks. |

## 3. Deterministic Race & Fault Matrix: FG-R01..FG-R22 (FFG-AG-02)

| ID | Race / Fault Scenario (Main Spec §9 Coverage) | Binding Contract(s) | Deterministic Fail-Closed Expected Outcome |
|---|---|---|---|
| `FG-R01` | `RegisterProducerWork` races `InstallForgetFence` (§9 #1) | `AuthoritySerializationAnchor` | Linearized `WORK_PRECEDES_FENCE` MUST admit work into the open barrier (`work_seq <= captured_high_water`); linearized `FENCE_PRECEDES_WORK` MUST return `REJECTED_FENCED`; unprovable order MUST return `IN_FLIGHT_UNKNOWN` with `PRIVATE_STAGED_ONLY`. |
| `FG-R02` | Registration commits under fence race; ACK lost and retried (§9 #2) | `IdempotentResolutionEnvelope`, `AuthoritySerializationAnchor` | Retry with same key/digest MUST return `COMMITTED_RECEIPT` carrying the original committed sequence/disposition (never creating a new `work_item_id`); unresolved state MUST return `IN_FLIGHT_UNKNOWN`. |
| `FG-R03` | Dependency receipt durable; worker crashes before Publish (§9 #3) | `DependencyRegistrationReceipt`, `IdempotentResolutionEnvelope` | Artifact MUST stay `PRIVATE_STAGED_ONLY`; recovery MUST resolve original IDs and recheck current fence and permission. |
| `FG-R04` | Publish commits; ACK lost and caller retries (§9 #4) | `IdempotentResolutionEnvelope`, `PublicationReceipt` | Same `publication_operation_id`/digest MUST return original `COMMITTED_RECEIPT`; visibility MUST match committed receipt once. |
| `FG-R05` | Lease expires; old worker resumes vs new worker retry (§9 #5) | `LeaseAndDlqFenceGuard` | Barrier MUST remain `OPEN`; old `lease_epoch` MUST be rejected; new attempt MUST keep `work_item_id` and revalidate fence/permission. |
| `FG-R06` | Work parked in DLQ and later replayed (§9 #6) | `LeaseAndDlqFenceGuard`, `PublicationReceipt` | `DLQ_PARKED` MUST NOT close barrier; replay MUST preserve `work_item_id`/lineage, advance `attempt_id`, and re-run dual gate checks. |
| `FG-R07` | Index rebuild/backfill replays historical staged or published data (§9 #7) | `DependencyRegistrationReceipt`, `PublicationReceipt` | Rebuild MUST admit only committed `PUBLISHED` records after fresh `TypedFenceEvidence` and `TypedPermissionEvidence` validation; covered items MUST be suppressed. |
| `FG-R08` | Artifact staged/registered at fence `G`; fence advances to `G+1` before Publish (§9 #8) | `PublicationReceipt`, `AuthoritySerializationAnchor` | Final gate MUST observe `G+1` and return `REJECTED_FENCED` while keeping the artifact `PRIVATE_STAGED_ONLY`; staging-time `G` MUST NOT authorize visibility. |
| `FG-R09` | `PermissionEpoch P` observed at admission; Owner I revokes before Publish (§9 #9) | `PublicationReceipt` | Final gate MUST return `REJECTED_PERMISSION`; artifact MUST stay private; numeric comparison with `fence_generation` MUST NOT occur. |
| `FG-R10` | `ProducerClass` absent, disabled, or unknown attempts submit (§9 #10) | `ClosedWorldProducerInventorySeal` | Admission MUST reject/quarantine with `ZERO_AUTO_REGISTRATION`; incomplete inventory MUST block barrier closure (`BLOCKED_REGISTRY_INCOMPLETE`). |
| `FG-R11` | Partial dependency receipts (`committed_edge_count < declared_edge_count`) (§9 var 1) | `DependencyRegistrationReceipt`, `PublicationReceipt` | Publication MUST return `REJECTED_INCOMPLETE`; artifact MUST stay `PRIVATE_STAGED_ONLY`. |
| `FG-R12` | Same idempotency key reused with different canonical request digest (§9 var 2) | `IdempotentResolutionEnvelope` | Authority MUST return `IDEMPOTENCY_CONFLICT` and MUST NOT mutate prior receipt or visibility state. |
| `FG-R13` | `ForgetFence` lookup unavailable at admission or publish boundary (§9 var 3) | `AuthoritySerializationAnchor`, `PublicationReceipt` | Unavailable lookup MUST return `IN_FLIGHT_UNKNOWN` with artifact held `PRIVATE_STAGED_ONLY` (strictly distinct from definitive `REJECTED_FENCED`); artifact MUST NOT become visible. |
| `FG-R14` | `CompleteProducerWork` commits terminal state; ACK lost (§9 var 4) | `IdempotentResolutionEnvelope`, `LeaseAndDlqFenceGuard` | Retry MUST resolve `COMMITTED_RECEIPT` via same key/digest; conflicting terminal digest MUST fail closed without silent downgrade. |
| `FG-R15` | Late derivative discovered after prior barrier proof (§9 var 5) | `LeaseAndDlqFenceGuard`, `ClosedWorldProducerInventorySeal` | Artifact MUST be quarantined immediately; prior barrier proof MUST be invalidated and reopened for audited reconciliation. |
| `FG-R16` | Overlapping `ForgetFence` operations install concurrently on shared lineage (§9 var 6) | `AuthoritySerializationAnchor`, `PublicationReceipt` | Fences MUST serialize with strictly monotonic `fence_generation`; publish gate MUST satisfy every applicable covering fence. |
| `FG-R17` | Backup restore replays older snapshot containing stale work/artifacts (§9 var 7) | `ClosedWorldProducerInventorySeal`, `PublicationReceipt` | Restored state MUST start quarantined and MUST NOT serve until current fence, witness, and permission states are reapplied. |
| `FG-R18` | Publication visibility CAS conflicts with concurrent state change (§9 var 8) | `PublicationReceipt`, `IdempotentResolutionEnvelope` | Conflicting CAS MUST abort visibility flip, keep artifact private, and resolve state via `IdempotentResolutionEnvelope` without minting a new key. |
| `FG-R19` | Owner I permission lookup times out at final publication gate (§9 var 9) | `PublicationReceipt`, `IdempotentResolutionEnvelope` | Timeout MUST NOT fold into allow, `ABSENT`, or definitive `REJECTED_PERMISSION`; gate MUST return `IN_FLIGHT_UNKNOWN` with artifact held `PRIVATE_STAGED_ONLY`. |
| `FG-R20` | Offline producer rejoins after `InstallForgetFence` (D36 §9 row 11) | `ClosedWorldProducerInventorySeal`, `LeaseAndDlqFenceGuard` | Rejoining producer MUST resolve original `work_item_id` and current fence before source access; stale work MUST be rejected/quarantined and offline gaps MUST block closure. |
| `FG-R21` | Owner I inventory epoch changes during active Forget (D36 §9 row 12) | `ClosedWorldProducerInventorySeal` | Prior seal MUST become stale and reopen global reconciliation; completion MUST block until a replacement seal with `unregistered_or_unknown_domain_count == 0` commits. |
| `FG-R22` | Stale compiler task resumes after `CanonicalSuppressionComplete` (D36 §9 row 13) | `LeaseAndDlqFenceGuard`, `PublicationReceipt` | Current fence and monotonic `lease_epoch` MUST suppress publication; any late output MUST invalidate and reopen prior D proof. |

## 4. Acceptance Gates & Normative References

- **FFG-AG-01 / FFG-AG-02 / FFG-AG-03**: All six contracts SHALL maintain zero `OPEN` semantic gaps; all 22 vectors `FG-R01..FG-R22` SHALL yield a single deterministic fail-closed outcome per branch (strictly separating lookup timeout/unavailability `IN_FLIGHT_UNKNOWN` from definitive `REJECTED_FENCED` and `REJECTED_PERMISSION`); this PR SHALL touch zero `#3050`-locked files, zero `crates/**`, stay within the 24 canonical invariants (`I-01..I-24`), and maintain 1:1 EN/ZH parity.
- **External Benchmarks**: Herlihy & Wing (TOPLAS '90) Linearizability; Burrows (OSDI '06) Chubby; Gray & Cheriton Leases; Stripe Idempotent Requests; Confluent Kafka Transactions; Temporal Activity Failure Detection; Uber Reliable Reprocessing; ACM Queue / Calypso.
