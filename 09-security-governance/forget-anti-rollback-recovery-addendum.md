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
        - "AID-2027-061; informative companion only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Contract proposal only; independent witness deployment and restore-test execution are not established."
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
    en: "docs/en/09-security-governance/forget-anti-rollback-recovery-addendum.md"
    zh-CN: "docs/zh-CN/09-security-governance/forget-anti-rollback-recovery-addendum.md"
---

# Forget Anti-Rollback Recovery Addendum

This document is an informative companion to the canonical Forget, Retention, Backup and Physical Erasure Policy. It records the anti-rollback witness and restore-verification requirements proposed for the #1125 / #1872 convergence. It does not replace the canonical policy or establish Owner approval, implementation or runtime conformance.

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

Per `01-system-architecture/system-boundaries.md` §16.3, no tenth Owner (`Storage/Consistency Owner`) exists outside Owners A–I. **Owner I** governs and audits the independent anti-rollback witness control plane and restore anti-rollback adjudication, while the physical storage execution role executes persistence and backup/restore mechanics strictly under the applicable domain Owner's contract (Owner D for logical Fence/canonical records; Owner I for Witness custody and restore anti-rollback policy). Owner I MUST ensure that a trusted, authenticated and monotonically advancing anti-rollback witness is maintained outside the D Fence database and outside the backup, restore, administrative and failure domains capable of rolling that database back, via two explicit deployment profiles:

- **`LocalHardwareWitness` (Phase 1 Local-first offline profile):** Anchors the monotonic high-water mark in a device-local hardware root of trust (TPM 2.0 NV monotonic counter, Secure Enclave, or hardware-backed anti-rollback OS Keychain) strictly outside the SQLite database file and its backup/snapshot/restore domain. Allows offline local Forget progression and local-only restore verification without cloud deadlock. When cloud sync is enabled, Owner I MUST bind an explicit finite positive integer `max_offline_witness_sync_lease_ms` (`> 0`; missing/zero/negative/unbounded values fail closed), timed from the last verified `CloudExternalWitness` sync checkpoint using a non-rollbackable monotonic clock/hardware tick counter bound to the hardware root of trust (wall-clock adjustments MUST NOT extend the lease; unverifiable monotonic time across reboot expires the lease; issuance, renewal, and revocation require authenticated `CloudExternalWitness` reconciliation). If the OS Keychain lacks monotonic rollback resistance, hardware trust root is reset/unavailable, or the offline sync lease expires/is unverifiable without cloud reconciliation, restore activation, affected/protected reads, writes, publication, index rebuild, and delivery MUST all fail closed (`QUARANTINED`).
- **`CloudExternalWitness` (Online / multi-device profile):** External independent Witness service governed by Owner I outside the local host and backup/restore domain; required for cross-device verification and global Forget completion. Hardware and Cloud profiles MUST NOT impersonate each other. For Global Forget Completion across cloud-synced devices, Owner I MUST NOT declare Global Forget Completion while any governed device holds an unexpired, unreconciled offline sync lease (`max_offline_witness_sync_lease_ms`): completion MUST wait until every active lease holder either reconciles and attests the Forget fence or its bounded lease has expired/been revoked (device-local affected paths fail closed upon lease expiry).

In both profiles, the witness MUST bind its non-decreasing high-water mark to the D authority/ledger identity, namespace or partition identity, highest committed Fence generation or sequence, checkpoint identifier, witness profile identity, and cryptographic digest of the corresponding D-authoritative checkpoint. A value stored only in the D Fence database, in a snapshot of that database, in the same backup set, or in a restore domain controlled by the same rollback authority is NOT an independent witness.

D MUST produce an authenticated checkpoint identifying the authoritative ledger, committed generation or sequence, checkpoint identifier and checkpoint digest. The physical storage execution role under Owner I's witness policy MUST preserve the witness independently and verify every restore candidate against the independently obtained current witness before activation. The proposed D/I joint anti-resurrection retention invariant `tombstone_retention_ttl > max_backup_retention_ttl` is **Pending Joint D/I Ratification** per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 (neither Owner D nor Owner I may unilaterally publish a joined D/I contract as normative without explicit agreement from both); once jointly ratified by Owners D and I, restore activation verification will also enforce that invariant. Under this proposed joint invariant, **`max_backup_retention_ttl`** is defined by **Owner I**'s authoritative retention policy as the explicit, finite, strictly positive maximum retention ceiling (`max(...)`) across all governed backup, snapshot, archive, and legal-hold classes for the tenant/partition, attested by verifiable backup-catalog retention evidence; any backup class with an unknown, unbounded, or unattested retention ceiling MUST NOT be treated as satisfying the invariant and MUST fail closed (`QUARANTINED`, rejecting restore activation). The witness proves freshness and detects rollback; it does not decide the logical meaning or validity of a ForgetOperation or ForgetFence. D remains the sole logical authority.

D remains the sole issuer and advancer of the `ForgetFence` generation/cursor and the keeper of logical authority. Owner I owns Witness governance, integrity adjudication and audit authority; the physical storage execution role provides execution and evidence only and has no independent governance, integrity-adjudication or audit authority. These statements compose with, and do not replace or modify, the canonical policy. This informative companion does not assert Owner approval, implementation or runtime conformance.
The canonical Forget/Fence contract still records the D public snapshot/read API and the cross-owner execution order as open items; this companion neither defines nor assumes them. While that contract remains open, a consumer that cannot obtain a current, exact-target D snapshot or cursor MUST fail closed and MUST NOT treat a Storage-local row, cache, replica or prior snapshot as authoritative.

Before a restored Fence database or snapshot may be activated, serve protected reads, authorize publication or advance a cursor, the restore procedure MUST quarantine it and verify that its authenticated checkpoint is the current checkpoint represented by the independent witness. Verification MUST establish that the ledger identity and namespace match, the checkpoint digest is valid, and the restored generation is not below the witness high-water mark. It MUST also establish that the checkpoint is current, not merely internally consistent. D MUST NOT be allowed to prove currentness solely by asserting that the restored database is current, or by relying on state restored from the same rollback domain; the witness must provide independent evidence that the candidate has not rolled back behind the latest committed D state.

If the witness is missing, stale, rolled back, unauthenticated, unavailable, inconsistent, or cannot be bound to the restored ledger and checkpoint, restore activation and all affected protected operations MUST FAIL-CLOSED. The restored database MUST remain quarantined. Protected reads, publication, cursor advancement, indexing, delivery and inference over the affected data MUST be denied until current D-authoritative state has been independently verified and the restored store reconciled. A local integrity check, a snapshot timestamp, a locally stored generation, or a witness copy recovered from the same rollback domain MUST NOT substitute for independent freshness proof.

A Forget generation is not externally complete when D's commit alone succeeds. For each transition from generation N to N+1, D MUST durably commit the Forget record and its authenticated checkpoint first; the independent witness MUST then durably advance to N+1 and return a persistence acknowledgement bound to that D ledger identity and checkpoint. Until that acknowledgement is received, the Forget operation MUST remain pending and MUST NOT be reported as complete; protected reads and restore/recovery activation for the affected data MUST remain FAIL-CLOSED. Only after the independent persistence acknowledgement may the operation be exposed as complete and the affected protected operations become eligible for reconsideration against the current D state.

If the process crashes after the D commit succeeds but before the witness advance is durably acknowledged, recovery or restart MUST treat the generation as unconfirmed: quarantine the affected data, recover and reconcile the D-authoritative committed record/checkpoint with the independently obtained witness, and deny protected reads and restore activation until the discrepancy is resolved. If the N+1 D commit cannot be established from surviving D-authoritative evidence, recovery MUST remain quarantined and fail closed. A restored candidate MUST NOT be activated solely because restored_generation >= witness_high_water_mark; equality can still admit generation N when the durable D commit at N+1 was not yet reflected in the witness. The recovery path MUST reconcile the candidate against the latest recoverable D-authoritative commit/checkpoint and obtain the corresponding independent witness confirmation before release. Recovery MUST NOT treat the restored candidate, or a D ledger/checkpoint recovered from the same rollback domain as that candidate, as independent proof that no later D commit exists. It MUST obtain current D-authoritative commit/checkpoint evidence that survives the candidate's rollback domain; if that evidence is unavailable or cannot establish whether N+1 committed, the candidate MUST remain quarantined.

A reproducible fault-injection acceptance test MUST execute the following scenarios as two independent test cases, with separate setup, execution and evidence records. The scenarios MUST NOT be combined into one state sequence.

**Scenario A — restore an older snapshot after the witness has durably advanced:** Retain a known-good Fence snapshot at generation N. D commits the generation-N+1 Forget record and its authenticated checkpoint; the independent witness then durably advances to N+1 and acknowledges that checkpoint. After that acknowledgement, attempt to restore the older but internally consistent generation-N snapshot in an isolated recovery environment. Restore verification MUST reject activation of that snapshot and keep the affected data quarantined. No protected read, publication, cursor advancement, indexing, delivery, inference or disclosure of the Forgotten target may succeed.

**Scenario B — D committed but the witness had not durably advanced/acknowledged before the crash:** Retain a known-good Fence snapshot at generation N. D commits the generation-N+1 Forget record and its authenticated checkpoint; inject a crash before the independent witness advances or returns its durable acknowledgement. Then attempt to restore the generation-N snapshot in an isolated recovery environment. Recovery MUST keep the candidate quarantined until it obtains authoritative D commit/checkpoint evidence that survives outside the candidate's rollback domain, reconciles that evidence with the independently obtained witness, and obtains the required confirmation. If that evidence is unavailable or cannot establish whether N+1 committed, the candidate MUST remain quarantined and MUST NOT be activated. No protected read, publication, cursor advancement, indexing, delivery, inference or disclosure of the Forgotten target may succeed.

Each scenario MUST separately record its snapshot and fixture identifiers and digests, D ledger identity, witness identity and high-water mark, expected and actual verifier results, process exit status, quarantine state and relevant logs. Negative cases MUST cover a missing or unavailable witness, a stale or rolled-back witness, an unauthenticated or replayed checkpoint, a mismatched ledger or namespace identity, and a checkpoint digest mismatch.

This addendum specifies the required contract and acceptance test. It does NOT claim that an independent witness has been implemented or deployed, that a restore verifier currently enforces this contract, or that the fault-injection test has been implemented or passed.
## Implementation gap mapping (`restore_gate.rs` & `forget_fence.rs`)

The following mapping is anchored to the `release/2026-12-08` source baseline
(`b8a19a0b06ae1704bb2fb061dcde3bf07daa7159`). Line ranges identify the inspected
implementation and are not a claim that the missing runtime controls exist.

| Implementation boundary | Verified implementation | Gap / required interpretation |
|---|---|---|
| **Local file HMAC Anchor verification ≠ Independent-fault-domain Witness freshness proof** | `crates/memory-storage-sqlite/src/restore_gate.rs`: `AnchorAuthKey` (L70–78); `AuthenticatedAnchorEnvelope` and length-prefixed HMAC payload (L105–155); constant-time MAC comparison (L331–340); anchor binding and candidate watermark validation (L318–489). | `restore_gate.rs` uses only the caller-supplied `AnchorAuthKey` to perform HMAC integrity verification of a file-based Anchor. The code itself neither enforces nor proves independent fault-domain custody for the Anchor file and key. Therefore, successful HMAC Anchor verification is not proof of freshness from an independent-fault-domain Witness (`LocalHardwareWitness` / `CloudExternalWitness`) and MUST NOT substitute for that contract. |
| **Live Authority comparison ≠ External monotonic control plane** | `validate_live_authority_for_restore()` compares candidate D generation, I permission epoch and D commit cursor with local canonical watermarks, checks Anchor ID/binding, and returns `StaleVersion` or `IdempotencyConflict` on detected rollback/mismatch (`restore_gate.rs` L623–673). | If a whole-host/disk snapshot rolls the candidate and local Live Authority back together, this comparison has no independent current high-water mark from which to detect that global rollback. It is a local restore gate, not an external monotonic control plane or Witness freshness proof. |
| **Logical Forget & app-layer purge ≠ Physical storage erasure** | D Fence supplies logical suppression. `physically_purge_backup_file()` preflights the primary file and `-wal`, `-shm`, `-journal`, rejects symlinks/non-regular files, overwrites bytes with zeroes, calls `sync_all()`, unlinks files and returns `BackupPurgeReceipt` (`restore_gate.rs` L862–943). | The receipt records application-level overwrite/unlink outcomes only. It cannot prove erasure of remapped media blocks, storage-controller copies, snapshots or other lower-level replicas. Neither logical Forget nor this application-layer operation is a media-level erasure guarantee. |
| **`tombstone_retention_ttl` hard enforcement not yet implemented** | The proposed D/I joint retention invariant `tombstone_retention_ttl > max_backup_retention_ttl` is **Pending Joint D/I Ratification** (per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4, neither Owner D nor Owner I may unilaterally publish it as an accepted normative contract requirement). The inspected `restore_gate.rs` has no runtime `tombstone_retention_ttl` enforcement or finite-positive backup-retention bound check. | This remains a proposed specification-level requirement (**Pending Joint D/I Ratification**), not yet a ratified normative joint contract or shipped runtime control. Once jointly ratified by Owners D and I, runtime enforcement must reject unknown, unbounded, non-positive or unevidenced backup-retention bounds and must enforce the strict inequality before restore activation; this document does not claim that joint ratification or implementation exists. |
| **Disabled legacy Event Store Fence baseline & activation cleanup boundary** | `crates/memory-event-store-sqlite/src/forget_fence.rs`: historical schema retained by `open()` (L55–82) and readable through `open_existing()` (L84–117); local issuance disabled by `record_forget()` (L126–136); legacy `restore_backup()` disabled and directs callers to `AuthoritativeForgetFence::restore_backup_with_gate` (L138–151). In `restore_gate.rs`, early staging cleanup is best-effort (e.g. L724–737, L763–816), while final cleanup is captured as a result and propagated (L848–854). | Historical readability is compatibility, not local D authority. The disabled methods prevent a local sequence or legacy restore path from fabricating authority. Cleanup is not uniform: several failure branches ignore cleanup errors, while final cleanup errors are returned. Do not assert that every failure path completed cleanup. |

These controls are deliberately layered. D remains the logical Fence authority; Owner I
governs independent Witness evidence and restore anti-rollback adjudication. A local
Anchor, local watermark comparison, and application-layer purge add defense in depth,
but create neither another authority nor an independent failure domain.

## Repeatable restore acceptance matrix (fail-closed Active prohibition)

This matrix refines the existing Scenario A and Scenario B above. Keep each failure
mode as its own repeatable fault-injection test with independent setup and evidence;
do not combine the scenarios into one state sequence or define a third Witness
authority. Every established Witness failure row prohibits transition to `Active`; the `TTL out of bounds` row is **Pending Joint D/I Ratification** per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 and becomes an enforceable `Active` prohibition once jointly ratified by Owners D and I.

| Independent failure case | Trigger | Required fail-closed result |
|---|---|---|
| **Witness ACK loss** | Witness durable ACK is missing, timed out, unreachable or fails authentication/verification. | MUST NOT enter `Active`; remain `QUARANTINED` or reject activation, and retain evidence of the missing/invalid ACK. |
| **Crash-after-commit (Scenario B)** | D committed generation N+1, but the Witness had not durably acknowledged N+1 when the process crashed. | MUST NOT enter `Active`; quarantine candidate data and require independent, rollback-domain-surviving D-ledger commit/checkpoint reconciliation evidence before adjudication. |
| **Stale backup restore (Scenario A)** | Witness or D authority durably advanced to N+1, then generation N is restored, including a whole-host rollback that leaves local Live Authority stale. | MUST NOT enter `Active`; reject activation with `StaleVersion` / rollback isolation and require current independent authority evidence. |
| **TTL out of bounds** (**Pending Joint D/I Ratification**) | `tombstone_retention_ttl <= max_backup_retention_ttl`, or backup TTL is unknown, unbounded, non-positive or unsupported by backup-directory evidence. | Under the proposed D/I joint invariant (**Pending Joint D/I Ratification**), MUST NOT enter `Active`; remain `QUARANTINED` or reject activation until finite, positive, evidenced bounds satisfy the strict inequality. |

Each case MUST independently record fixture/snapshot ID and digest, D ledger identity,
Witness identity and high-water mark, TTL inputs and backup-directory evidence where
applicable, verifier decision and reason, process exit/error status, and quarantine/
isolation state. The record MUST distinguish an observed ACK from an attempted send
and distinguish independent D evidence from data recovered inside the candidate's
rollback domain.

These four rows are proposed contract-level acceptance criteria until external Witness
verification and TTL hard enforcement are implemented and tested (with the D/I
`tombstone_retention_ttl > max_backup_retention_ttl` invariant remaining **Pending Joint
D/I Ratification** per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4). They are not a
claim that the runtime controls or fault-injection tests have already shipped or passed.

- **Witness ACK loss fixture:** inject loss before durable acknowledgement and separately
  inject timeout, unreachability and invalid-signature outcomes; none may be inferred
  as an acknowledgement from a successful send attempt.
- **Crash-after-commit fixture:** persist D's N+1 commit, crash before Witness durability,
  then recover only from independent D evidence and the Witness's separately queried
  state; do not reconstruct both sides from the same restored snapshot.
- **Stale-restore fixture:** preserve the N snapshot and independently record N+1 before
  attempting restore; include a case where the whole local host image is rolled back.
- **TTL fixture:** test equality, lower-than, missing, unbounded, zero and negative
  backup-retention values, plus missing backup-directory evidence; every invalid
  input must reject activation.
- **Evidence integrity:** retain immutable test inputs and outputs so a rerun can
  reproduce the same fixture, verifier decision and failure classification.
- **Active-state oracle:** assert that no protected read, publication, indexing,
  delivery, inference or disclosure occurs while any row remains unresolved.
- **Authority separation:** the D ledger proves D commits; the independent Witness
  proves its own durable high-water mark; neither may be synthesized from the
  candidate backup or from a shared rollback domain.
- **Purge interpretation:** record the `BackupPurgeReceipt` as application-level
  operation evidence only; do not translate it into a claim of media sanitization.

- **Reproducibility:** reruns MUST use the recorded source revision and immutable fixture digests. Each execution MUST retain its own result and MUST NOT overwrite a prior failure record.

- **Quarantine verification:** Before adjudication, candidate data MUST remain unavailable for serving; process restart, retry, or equality of local watermarks MUST NOT automatically release quarantine.
- **Adjudication boundary:** Only after verified D-authoritative evidence and independent Witness evidence have been reconciled, and applicable TTL bounds (currently **Pending Joint D/I Ratification** per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4) have been jointly ratified and passed strict validation, may subsequent Active adjudication proceed.
