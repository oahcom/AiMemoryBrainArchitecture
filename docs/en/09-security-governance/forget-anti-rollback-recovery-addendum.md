---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (informative companion; Owner D retains logical Fence authority; Owner I governs anti-rollback Witness and restore anti-rollback adjudication; no tenth Owner exists outside Owners A–I)"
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
        - "Refs #3329, #3380 (SEC12-01 + SEC13-01); informative companion only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-Arch contract proposal converged for SEC12-01 + SEC13-01; independent witness deployment and restore-test execution remain unverified."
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
    canonical_scope: "Informative companion for D Fence anti-rollback witness and restore verification"
    canonical_scope_id: "security-governance/forget-anti-rollback-recovery-addendum"
    canonical_scope_keywords:
      - forget
      - fence
      - anti-rollback
      - backup
      - restore
      - storage
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/forget-anti-rollback-recovery-addendum.md"
---

# Forget Anti-Rollback Recovery Addendum

- Source: [09-security-governance/forget-anti-rollback-recovery-addendum.md](../../../09-security-governance/forget-anti-rollback-recovery-addendum.md)
- Source revision: 6afa587d77d44072bd86c1ffca3af42c27a9c268

This document is an informative companion to the canonical Forget, Retention, Backup and Physical Erasure Policy. It records the anti-rollback witness, three-tier assurance alignment (`AR-T1` / `AR-T2` / `AR-T3`), `RESTORE_FENCED` / Audit-Before-Unseal Break-Glass governance, and restore-verification requirements proposed for `#1125` / `#1872` / `#3329` / `#3380` Pure-Arch convergence. It does not replace the canonical policy, add any new architecture invariant beyond the 24 canonical invariants (`I-01`–`I-24`), or establish Owner approval, implementation, or runtime conformance.

## Phase 3.6 — D Fence authority, target granularity and Storage projection

D is the sole logical authority for Forget Fence state, generation and cursor/snapshot semantics. Storage-local rows, indexes, tombstones, watermarks or suppression markers are only rebuildable derived projections of D's authoritative state. They MUST NOT become an independent authority, permit reads when D cannot be consulted, or override a newer D decision.

The target model distinguishes namespace, canonical Memory, canonical MemoryVersion and the transitive derivation lineage. A target identifier MUST be typed and scoped; a broader target covers its governed descendants, while a narrower target MUST NOT be silently widened.

| Target or condition | Required interpretation / protocol | Normative result |
|---|---|---|
| Namespace target | Identify the exact namespace and its governed Memory objects, versions and derived descendants | Fence applies to every governed object in that namespace; no namespace-local Storage marker is authoritative |
| Memory target | Identify one canonical Memory within its owning namespace, including all canonical versions and governed derivatives | All versions and transitive derivatives of that Memory are covered |
| MemoryVersion target | Identify one canonical MemoryVersion under its canonical Memory identity | The selected version and all derivatives sourced from it are covered; sibling versions are not implicitly selected |
| Transitive lineage target | Follow every governed derivation edge from the selected namespace, Memory or Version to dependent artifacts, references, indexes, caches and materialized copies | Incomplete, cyclic, ambiguous or unavailable lineage makes completion/read eligibility FAIL-CLOSED |
| D Fence state, generation or cursor/snapshot | Read the current authoritative D state and bind the decision/cursor to its namespace, target, generation and snapshot position | D alone decides logical suppression and cursor eligibility; Storage projections are rebuildable and disposable |
| D snapshot unavailable, stale, corrupt, incomplete or inconsistent with the requested target | Do not infer current state from local Storage rows, cache, replica or prior snapshot | DENY protected read and cursor advancement; refresh/reconcile from D before resuming |
| Restore or replay encounters previously Forgotten content | Quarantine restored data; load the current independent D Forget ledger and current authorization/revocation state; reapply suppression and reconcile all derived targets before serving, indexing, delivery or inference | Restore MUST NOT resurrect or disclose Forgotten content; uncertainty keeps the data quarantined |

A Storage projection is rebuildable only from D's authoritative, current and verifiable state. Rebuild MUST preserve the D target identity, generation, namespace and lineage coverage. Loss or corruption of a projection may reduce availability but MUST NOT weaken suppression; rebuilding from an older snapshot is prohibited unless D proves that snapshot is current.

### Independent anti-rollback witness and restore verification

D remains the sole logical authority for ForgetOperation identity, ForgetFence state, generation, cursor/snapshot semantics and canonical suppression. The independent anti-rollback witness defined here is a freshness and rollback-detection mechanism only. It MUST NOT issue, interpret, advance, replace or override any D ForgetOperation or ForgetFence, and MUST NOT become a second logical Fence authority.

Per `01-system-architecture/system-boundaries.md` §16.3, no tenth Owner (`Storage/Consistency Owner`) exists outside Owners A–I. **Owner I** governs and audits the independent anti-rollback witness control plane and restore anti-rollback adjudication, while the physical storage execution role executes persistence and backup/restore mechanics strictly under the applicable domain Owner's contract (Owner D for logical Fence/canonical records; Owner I for Witness custody and restore anti-rollback policy). Owner I MUST ensure that a trusted, authenticated and monotonically advancing anti-rollback witness is maintained outside the D Fence database and outside the backup, restore, administrative and failure domains capable of rolling that database back, via two explicit deployment profiles aligned to three anti-rollback assurance tiers (`AR-T1` / `AR-T2` / `AR-T3`):

- **`AR-T1` (Non-compliant development sandbox only):** Explicitly tagged `NON_COMPLIANT_FOR_HIGH_ASSURANCE_FORGET`. MUST NOT be used for production deployments, multi-device sync, or compliance-scoped Forget claims.
- **`AR-T2` — `LocalHardwareWitness` (Phase 1 Local-first offline profile):** Anchors the monotonic high-water mark in a device-local hardware root of trust (TPM 2.0 NV monotonic counter, Secure Enclave, or hardware-backed anti-rollback OS Keychain) strictly outside the primary store and its backup/snapshot/restore domain. Allows offline local Forget progression and local-only restore verification without cloud deadlock. Hardware NV monotonic counters MUST increment **only** on `InstallForgetFence` generation transitions and bounded offline lease checkpoints (never on ordinary memory writes, preventing TPM NV wear and `TPM_RC_NV_RATE` exhaustion). Positive hardware counter jumps attributable to disorderly power loss (`MAX_ORDERLY_COUNT`) MAY be tolerated only when logged as `ORDERLY_GAP_AUDIT` and reconciled against surviving D checkpoints; any counter reset/zeroing (e.g., `TPM2_Clear()`) MUST immediately lock the store into `RESTORE_FENCED`. When cloud sync is enabled, Owner I MUST bind an explicit finite `max_offline_witness_sync_lease_ms` validated against the `#3970` / `#3582` (`I-22`) four-tier ceilings (`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]`, `TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]` [strictly shorter than Tier 1 once calibrated and ratified by Owner I under `#3582`], `TIER_3_OS_KEYCHAIN_ONLY = 0` ms, `TIER_4_UNTRUSTED_SOFTWARE = 0` ms; no uncalibrated Tier 1–2 numeric ceiling is normative prior to Owner I ratification under `#3582`; once calibrated, Tiers 1–2 require `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(tier)` and Tiers 3–4 require `== 0`, failing closed on missing/uncalibrated `[TO_VALIDATE]`/out-of-range/unbounded values), timed from the last verified `CloudExternalWitness` sync checkpoint using a non-rollbackable monotonic clock/hardware tick counter bound to the hardware root of trust (`monotonic_tick_origin_id`; wall-clock/NTP adjustments MUST NOT extend the lease; unverifiable monotonic time across reboot expires the lease; issuance, renewal, and revocation require authenticated `CloudExternalWitness` reconciliation). If the OS Keychain lacks monotonic rollback resistance, hardware trust root is reset/unavailable, or the offline sync lease expires/is unverifiable without cloud reconciliation, restore activation, affected/protected reads, writes, publication, index rebuild, and delivery MUST all fail closed (`RESTORE_FENCED` / `QUARANTINED`).
- **`AR-T3` — `CloudExternalWitness` (Online / multi-device profile; Quorum/Rekor deepening reserved as `PHASE2_EXTENSION_SLOT`):** External independent Witness service governed by Owner I outside the local host and backup/restore domain; required for cross-device verification and global Forget completion. Hardware and Cloud profiles MUST NOT impersonate each other. For Global Forget Completion across cloud-synced devices, Owner I MUST NOT declare Global Forget Completion while any governed device holds an unexpired, unreconciled offline sync lease (`max_offline_witness_sync_lease_ms`): completion MUST wait until every active lease holder either reconciles and attests the Forget fence or its bounded lease has expired/been revoked (device-local affected paths fail closed upon lease expiry). As a **`PHASE2_EXTENSION_SLOT`** (non-blocking for Phase 1 local-first delivery), high-assurance multi-tenant `AR-T3` deployments extend this profile with multi-witness Quorum (`quorum_policy`: $n \ge 3f+1, k \ge 2f+1$ or cross-AZ CFT + external transparency log), `anti_collusion_isolation` across at least two independent fault dimensions (`ORG_OPERATOR_SPLIT` / `CLOUD_OR_REGION_SPLIT` / `HARDWARE_ROOT_SPLIT`), and C2SP/Rekor Merkle consistency proofs where any air-gapped snapshot predating an endorsed ForgetFence MUST be rejected as `SNAPSHOT_EPOCH_REGRESSION`.

#### `WitnessCheckpointEnvelope` and Trust-Domain Isolation Contract

In both `LocalHardwareWitness` (`AR-T2`) and `CloudExternalWitness` (`AR-T3`) profiles, every witness checkpoint MUST be wrapped in the repository-wide runtime signing envelope (`AIMBA-TRUST-CHAIN`: RFC 8785 JCS + `Ed25519 | EcdsaP256Fixed`) and MUST bind the following immutable fields:

| Field | Required Semantics | Fail-Closed Rule |
|---|---|---|
| `witness_profile` | `LOCAL_HARDWARE_V1 \| CLOUD_EXTERNAL_V1` | Cross-profile impersonation or unknown profile MUST reject |
| `witness_trust_domain_id` | Independent trust domain isolated from primary storage, backup, and ops control plane, backed by an independent KMS root | Shared rollback/control domain is NOT an independent witness |
| `d_authority_id` & `tenant_shard_partition` | Canonical Owner D ledger identity and target partition/namespace scope | Mismatch with restore candidate MUST reject |
| `fence_generation_committed` (`u64`) | Monotonically non-decreasing committed ForgetFence generation | Regression below witness high-water mark MUST reject (`SNAPSHOT_EPOCH_REGRESSION`) |
| `fence_generation_pending` (`Option<u64>`) | Pre-commit slot recorded prior to witness advance to close Store-then-Increment (Ariadne) crash-replay windows | Non-null pending slot on recovery MUST hold `RESTORE_FENCED` until surviving D proof resolves `N` vs `N+1` |
| `checkpoint_id` & `checkpoint_digest_sha256` | Unique checkpoint identity and digest of D-authoritative checkpoint | Same generation with diverging digest MUST emit `EQUIVOCATION_EVIDENCE` and lock `RESTORE_FENCED` (`atomic_advance_invariant`) |
| `freshness_anchor_mode` | `MONOTONIC_EPOCH_PLUS_CHALLENGE_NONCE \| SIGNED_TLOG_CHECKPOINT` (de-clocked) | Wall-clock or NTP timestamps MUST NOT substitute for freshness proof |
| `monotonic_tick_origin_id` & `max_offline_witness_sync_lease_ms` (`u64`) | Hardware tick origin identity and strictly positive finite offline lease bound | Unverifiable tick origin across reboot or non-positive/missing lease MUST expire immediately into `RESTORE_FENCED` |

A value stored only in the D Fence database, in a snapshot of that database, in the same backup set, or in a restore domain controlled by the same rollback authority is NOT an independent witness.

D MUST produce an authenticated checkpoint identifying the authoritative ledger, committed generation or sequence, checkpoint identifier and checkpoint digest. The physical storage execution role under Owner I's witness policy MUST preserve the witness independently and verify every restore candidate against the independently obtained current witness before activation. Separately, the proposed D/I joint anti-resurrection retention invariant `tombstone_retention_ttl > max_backup_retention_ttl` (**Pending Joint D/I Ratification** per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 — not an approved normative contract requirement until both Owners D and I explicitly ratify it) is proposed to be enforced before activation only upon explicit joint ratification by Owners D and I. To close offline lease-window resurrection gaps upon ratification, the proposed **`AntiResurrectionRetentionAttestation`** refines this unratified candidate to `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`, tagged with `erasure_assurance_tier: LOGICAL_SUPPRESSION | APP_CLEAR | CRYPTO_PURGE` (**still Pending Joint D/I Ratification**). Here, **`max_backup_retention_ttl`** is defined by **Owner I**'s authoritative retention policy as the explicit, finite, strictly positive maximum retention ceiling (`max(...)`) across all governed backup, snapshot, archive, and legal-hold classes for the tenant/partition, attested by verifiable backup-catalog retention evidence; any backup class with an unknown, unbounded, or unattested retention ceiling MUST NOT be treated as satisfying the invariant and MUST fail closed (`RESTORE_FENCED` / `QUARANTINED`, rejecting restore activation). The witness proves freshness and detects rollback; it does not decide the logical meaning or validity of a ForgetOperation or ForgetFence. D remains the sole logical authority.

D remains the sole issuer and advancer of the `ForgetFence` generation/cursor and the keeper of logical authority. Owner I owns Witness governance, integrity adjudication and audit authority; the physical storage execution role provides execution and evidence only and has no independent governance, integrity-adjudication or audit authority. These statements compose with, and do not replace or modify, the canonical policy. This informative companion does not assert Owner approval, implementation or runtime conformance.

Before a restored Fence database or snapshot may be activated, serve protected reads, authorize publication or advance a cursor, the restore procedure MUST quarantine it and verify that its authenticated checkpoint is the current checkpoint represented by the independent witness. Verification MUST establish that the ledger identity and namespace match, the checkpoint digest is valid, `fence_generation_pending` is reconciled, and the restored generation is not below the witness high-water mark. It MUST also establish that the checkpoint is current, not merely internally consistent. D MUST NOT be allowed to prove currentness solely by asserting that the restored database is current, or by relying on state restored from the same rollback domain; the witness must provide independent evidence that the candidate has not rolled back behind the latest committed D state.

If the witness is missing, stale, rolled back, unauthenticated, unavailable, inconsistent, equivocating, or cannot be bound to the restored ledger and checkpoint, restore activation and all affected protected operations MUST FAIL-CLOSED. The restored database MUST remain in `RESTORE_FENCED` / `QUARANTINED`. Protected reads, publication, cursor advancement, indexing, delivery and inference over the affected data MUST be denied until current D-authoritative state has been independently verified and the restored store reconciled. A local integrity check, a snapshot timestamp, a locally stored generation, or a witness copy recovered from the same rollback domain MUST NOT substitute for independent freshness proof.

A Forget generation is not externally complete when D's commit alone succeeds. For each transition from generation N to N+1, D MUST durably commit the Forget record and its authenticated checkpoint first (recording `fence_generation_pending = Some(N+1)` in the witness transition slot); the independent witness MUST then durably advance `fence_generation_committed` to N+1, clear `fence_generation_pending`, and return a persistence acknowledgement bound to that D ledger identity and checkpoint. Until that acknowledgement is received, the Forget operation MUST remain pending and MUST NOT be reported as complete; protected reads and restore/recovery activation for the affected data MUST remain FAIL-CLOSED. Only after the independent persistence acknowledgement may the operation be exposed as complete and the affected protected operations become eligible for reconsideration against the current D state.

If the process crashes after the D commit succeeds but before the witness advance is durably acknowledged, recovery or restart MUST treat the generation as unconfirmed: enter `RESTORE_FENCED` / `QUARANTINED`, recover and reconcile the D-authoritative committed record/checkpoint with the independently obtained witness, and deny protected reads and restore activation until the discrepancy is resolved. If the N+1 D commit cannot be established from surviving D-authoritative evidence, recovery MUST remain quarantined and fail closed. A restored candidate MUST NOT be activated solely because `restored_generation >= witness_high_water_mark`; equality can still admit generation N when the durable D commit at N+1 was not yet reflected in the witness. The recovery path MUST reconcile the candidate against the latest recoverable D-authoritative commit/checkpoint and obtain the corresponding independent witness confirmation before release. Recovery MUST NOT treat the restored candidate, or a D ledger/checkpoint recovered from the same rollback domain as that candidate, as independent proof that no later D commit exists. It MUST obtain current D-authoritative commit/checkpoint evidence that survives the candidate's rollback domain; if that evidence is unavailable or cannot establish whether N+1 committed, the candidate MUST remain quarantined.

A reproducible fault-injection acceptance test MUST execute the following scenarios as two independent test cases, with separate setup, execution and evidence records. The scenarios MUST NOT be combined into one state sequence.

**Scenario A — restore an older snapshot after the witness has durably advanced:** Retain a known-good Fence snapshot at generation N. D commits the generation-N+1 Forget record and its authenticated checkpoint; the independent witness then durably advances to N+1 and acknowledges that checkpoint. After that acknowledgement, attempt to restore the older but internally consistent generation-N snapshot in an isolated recovery environment. Restore verification MUST reject activation of that snapshot (`SNAPSHOT_EPOCH_REGRESSION`) and keep the affected data in `RESTORE_FENCED`. Any protected read, publication, cursor advancement, indexing, delivery, inference or disclosure of the Forgotten target MUST NOT succeed.

**Scenario B — D committed but the witness had not durably advanced/acknowledged before the crash:** Retain a known-good Fence snapshot at generation N. D commits the generation-N+1 Forget record and its authenticated checkpoint (leaving `fence_generation_pending = Some(N+1)`); inject a crash before the independent witness advances or returns its durable acknowledgement. Then attempt to restore the generation-N snapshot in an isolated recovery environment. Recovery MUST keep the candidate in `RESTORE_FENCED` until it obtains authoritative D commit/checkpoint evidence that survives outside the candidate's rollback domain, reconciles that evidence with the independently obtained witness, and obtains the required confirmation. If that evidence is unavailable or cannot establish whether N+1 committed, the candidate MUST remain quarantined and MUST NOT be activated. Any protected read, publication, cursor advancement, indexing, delivery, inference or disclosure of the Forgotten target MUST NOT succeed.

Each scenario MUST separately record its snapshot and fixture identifiers and digests, D ledger identity, witness identity and high-water mark, expected and actual verifier results, process exit status, quarantine state and relevant logs. Negative cases MUST cover a missing or unavailable witness, a stale or rolled-back witness, an unauthenticated or replayed checkpoint, a mismatched ledger or namespace identity, equivocation, and a checkpoint digest mismatch.

This addendum specifies the required contract and acceptance test. It does NOT claim that an independent witness has been implemented or deployed, that a restore verifier currently enforces this contract, or that the fault-injection test has been implemented or passed.

## Pure-Architecture Logical Contract Boundaries (`RestoreGateContract` & `ForgetFenceContract`)

All historical Rust source-file mappings have been removed to uphold the repository's Pure-Architecture boundary (zero source-tree bindings). The following logical contract boundaries govern every conforming realization of `RestoreGateContract` and `ForgetFenceContract`:

| Logical contract boundary | Required contract distinction | Fail-closed enforcement interpretation |
|---|---|---|
| **Local HMAC Anchor integrity != Independent-fault-domain Witness freshness proof** | Local authenticated anchor verification validates file integrity under a caller-supplied MAC key only; it does not establish independent fault-domain custody. | Successful local HMAC verification MUST NOT substitute for `LocalHardwareWitness` (`AR-T2`) or `CloudExternalWitness` (`AR-T3`) freshness proof. |
| **Local Live Authority comparison != External monotonic control plane** | Comparing candidate watermarks against local canonical state detects single-file skew only. | Whole-host or disk-image rollback rolls candidate and local state back together; local watermark equality MUST NOT release `RESTORE_FENCED` without independent witness verification. |
| **Logical Forget & app-layer purge != Physical media sanitization** | D Fence provides logical suppression; application-layer overwrite/unlink yields an application-level `BackupPurgeReceipt` (`APP_CLEAR`) only. | Application-layer purge MUST NOT be promoted to media-level physical erasure (`CRYPTO_PURGE` / NIST SP 800-88 Rev. 2) without cryptographic key destruction or media sanitization proof. |
| **`tombstone_retention_ttl` anti-resurrection bound** | Both `tombstone_retention_ttl > max_backup_retention_ttl` and the lease-extended `AntiResurrectionRetentionAttestation` remain **Pending Joint D/I Ratification**. | Unknown, unbounded, non-positive, or unattested backup-retention ceilings MUST fail closed immediately; strict inequality enforcement activates upon explicit joint D/I ratification. |
| **Disabled legacy local issuance & restore paths** | Historical read-only compatibility MUST NOT permit local Forget sequence issuance or unverified legacy restore activation. | Any legacy local issuance or bypass restore path MUST remain disabled and route exclusively through `RestoreGateContract` fail-closed adjudication. |

These controls are deliberately layered. D remains the logical Fence authority; Owner I governs independent Witness evidence and restore anti-rollback adjudication. A local Anchor, local watermark comparison, and application-layer purge add defense in depth, but create neither another authority nor an independent failure domain.

## Owner I `RESTORE_FENCED` Lockout and Audit-Before-Unseal Break-Glass Gate

Owner I MUST enforce five mandatory triggers that lock a store or partition into **`RESTORE_FENCED`** (denying all protected reads, writes, publication, indexing, delivery, and inference):

1. **Witness unavailability or authentication failure:** Witness ACK is missing, timed out, unreachable, or fails `AIMBA-TRUST-CHAIN` signature/trust-domain verification.
2. **Unresolved pre-commit discrepancy:** `fence_generation_pending` is non-null on startup/recovery and rollback-domain-surviving D commit evidence cannot establish whether `N+1` committed.
3. **Rollback or equivocation detection:** Candidate generation regresses behind witness high-water mark (`SNAPSHOT_EPOCH_REGRESSION`) or two checkpoints share a generation with diverging digests (`EQUIVOCATION_EVIDENCE`).
4. **Hardware root reset or offline lease expiry:** `TPM2_Clear()` / counter zeroing occurs, `monotonic_tick_origin_id` is unverifiable across reboot, or `max_offline_witness_sync_lease_ms` expires without authenticated `CloudExternalWitness` reconciliation.
5. **Unbounded or unattested retention ceiling:** Any governed backup class lacks a finite, strictly positive, catalog-attested retention ceiling (or, once jointly ratified by Owners D and I, violates the anti-resurrection TTL inequality).

### Audit-Before-Unseal Break-Glass Preconditions

Unsealing a `RESTORE_FENCED` partition via privileged Break-Glass MUST fail closed unless **all five** preconditions are satisfied in strict order:

1. **`break_glass_incident_id`:** Globally unique, non-reusable incident identifier bound to the affected `d_authority_id` and `tenant_shard_partition`.
2. **Cross-role 2-of-3 `dual_custody_approvals`:** Independently signed approvals from at least two distinct governance roles (self-approval by the requesting operator MUST be rejected).
3. **`reconciliation_evidence_digest`:** Cryptographic digest of the verified D-authoritative ledger state and witness reconciliation bundle.
4. **`immutable_audit_anchor` (Audit-Before-Unseal):** The complete Break-Glass decision record MUST be durably anchored to the immutable audit log **before** the unseal transition is permitted.
5. **`post_unseal_re_anchor`:** Immediately upon unseal, the independent witness MUST advance to a fresh authenticated checkpoint binding the reconciled D generation before normal serving resumes.

## Repeatable Restore Acceptance Matrix and Red-Team Gates (`RT-AR-01..08`)

This matrix refines Scenario A, Scenario B, and the four baseline fail-closed rows into eight falsifiable red-team acceptance gates (`RT-AR-01..08`). Keep each gate as an independent repeatable fault-injection test with separate setup and evidence; do not combine scenarios into one state sequence or define a third Witness authority. Every unresolved row prohibits transition to `Active`.

| Gate ID | Independent failure / red-team case | Trigger | Required fail-closed result |
|---|---|---|---|
| **RT-AR-01** | **Stale backup restore (Scenario A)** | Witness or D authority durably advanced to `N+1`, then generation `N` is restored, including whole-host rollback leaving local Live Authority stale. | MUST NOT enter `Active`; reject with `SNAPSHOT_EPOCH_REGRESSION` and remain `RESTORE_FENCED`. |
| **RT-AR-02** | **Witness ACK loss / forged single Witness** | Witness durable ACK is missing, timed out, unreachable, forged, or signed by an untrusted/compromised single key outside `witness_trust_domain_id`. | MUST NOT enter `Active`; remain `RESTORE_FENCED` and retain evidence of missing/invalid ACK. |
| **RT-AR-03** | **Offline clone fork (Equivocation)** | Two checkpoints assert the same `fence_generation_committed` with diverging `checkpoint_digest_sha256`. | MUST NOT enter `Active`; emit `EQUIVOCATION_EVIDENCE` and lock `RESTORE_FENCED`. |
| **RT-AR-04** | **NTP wall-clock rollback / tick disconnect** | Host system clock is rolled backward or `monotonic_tick_origin_id` cannot be verified across reboot to extend an offline lease. | MUST NOT extend lease or enter `Active`; expire lease immediately and lock `RESTORE_FENCED`. |
| **RT-AR-05** | **Crash-after-commit / Witness partition (Scenario B)** | D committed `N+1` (`fence_generation_pending = Some(N+1)`) and crashed or partitioned before durable Witness ACK. | MUST NOT enter `Active`; remain `RESTORE_FENCED` until rollback-domain-surviving D evidence reconciles with Witness. |
| **RT-AR-06** | **TPM disorderly jump vs `TPM2_Clear()` zeroing** | Distinguish positive power-loss `MAX_ORDERLY_COUNT` jump from hardware counter reset/zeroing (`TPM2_Clear()`). | Disorderly positive jump logs `ORDERLY_GAP_AUDIT` and reconciles against D; counter reset MUST immediately lock `RESTORE_FENCED`. |
| **RT-AR-07** | **Single-actor or pre-audit Break-Glass bypass** | Operator attempts to unseal `RESTORE_FENCED` with single-actor approval, self-approval, or without committed `immutable_audit_anchor`. | MUST reject unseal (`FAIL-CLOSED`) and preserve `RESTORE_FENCED` lockout. |
| **RT-AR-08** | **TTL out of bounds & Pure-Arch static purity** | Backup TTL is unknown, unbounded, non-positive, or unattested (or violates `tombstone_retention_ttl > max_backup_retention_ttl` once jointly ratified by Owners D and I; **Pending Joint D/I Ratification**); or spec introduces Rust source-tree bindings or invariants beyond canonical `I-01`–`I-24`. | MUST NOT enter `Active`; reject activation on invalid TTL bounds and fail static gate on any Pure-Arch boundary violation. |

Each case MUST independently record fixture/snapshot ID and digest, D ledger identity, Witness identity and high-water mark, TTL inputs and backup-directory evidence where applicable, verifier decision and reason, process exit/error status, and quarantine/isolation state. The record MUST distinguish an observed ACK from an attempted send and distinguish independent D evidence from data recovered inside the candidate's rollback domain.

These eight rows are contract-level acceptance criteria until external Witness verification and TTL hard enforcement are implemented and tested. They are not a claim that the runtime controls or fault-injection tests have already shipped or passed.

- **Reproducibility:** reruns MUST use the recorded source revision and immutable fixture digests. Each execution MUST retain its own result and MUST NOT overwrite a prior failure record.
- **Quarantine verification:** Before adjudication, candidate data MUST remain unavailable for serving; process restart, retry, or equality of local watermarks MUST NOT automatically release `RESTORE_FENCED` quarantine.
- **Adjudication boundary:** Only after verified D-authoritative evidence and independent Witness evidence have been reconciled, finite, positive, evidenced backup-retention bounds are established (plus strict validation of `tombstone_retention_ttl > max_backup_retention_ttl` once jointly ratified by Owners D and I; **Pending Joint D/I Ratification**), and (where triggered) Audit-Before-Unseal Break-Glass preconditions have completed, may subsequent `Active` adjudication proceed.
