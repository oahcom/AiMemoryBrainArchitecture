---
title: Signed Append-Only Audit Ledger, Independent Witness Checkpoint & AUDIT_UNAVAILABLE Fail-Closed Recovery Contract
status: Active
owner: Owner I
version: 1.0.0
last_updated: 2026-12-10
domain: security-governance
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md
  en: docs/en/09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md
  zh-CN: docs/zh-CN/09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md
---

- Source: [Normative source specification](../../../09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md)
- Source revision: bc242b8d68c5733d096475867f4b5561d549f2d4

# Signed Append-Only Audit Ledger, Independent Witness Checkpoint & `AUDIT_UNAVAILABLE` Fail-Closed Recovery Contract (SEC17-02)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract resolving the RFC 9162 Merkle chain, C2SP synchronous witness cosigning, `AUDIT_UNAVAILABLE` fail-closed recovery, and `I-20` zero-PII redaction gaps in `09-security-governance/audit-and-exception-governance.md` (L29, L49, L64, L85).
- **Zero-Overlap Boundaries**: Distinct from `SEC16-06` (`#3489` GDPR Art. 15/20 subject export) and `SEC15-04` (`#3449` TEE RATS).
- **Owners**: **Owner I** (primary), **Owner G** (Storage/Context), **Owner D** (Memory Brain).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-22` (all latency/batch/timeout thresholds marked `TO_VALIDATE`), `I-23`, `I-24`.

## 2. `SignedAuditEntryEnvelope` & RFC 9162 Merkle Chain
- **Domain-Separated Merkle Tree**: Leaf hash `SHA-256(0x00 || entry_bytes)`, internal node `SHA-256(0x01 || left || right)` per RFC 9162.
- **Mandatory Fields**: `sequence_number` (1-indexed contiguous), `prev_entry_digest_sha256`, `merkle_root_sha256` (acyclic), `event_class`, `commit_phase ∈ { PRE_COMMIT_INTENT, FINAL_DECISION, COMMIT_CONFIRMED, COMPENSATED_ABORT }`, `idempotency_key_hash`, `actor_ref_hash` & `scope_ref_hash` (HMAC keyed by per-subject cryptographically shreddable `subject_audit_pepper_epoch`), `decision_outcome`, `zero_pii_payload_digest`, `signer_key_id`, `signature`.
- **Zero-PII Rule (`I-20`)**: Raw memory plaintext, prompts, embeddings, or raw emails are strictly forbidden. Shredding `subject_audit_pepper_epoch` renders `actor_ref_hash` unlinkable while preserving 100% Merkle root & Witness verifiability.

## 3. `IndependentWitnessCheckpointContract` (C2SP Signed Note)
- **Trust Tiers**: Phase 1 (`DECIDED`) mandates `>= 1` synchronous Witness in an independent host/KMS/storage trust domain; Phase 2 (`CANDIDATE`) extends to an M-of-N quorum Witness set with public monitoring checkpoints.
- **Append-Only Enforcement**: Before returning a cosignature, the Witness MUST verify canonical Base64, log signature, and RFC 9162 `prove_append_only`, and `fsync` its latest checkpoint locally.
- **Equivocation Quarantine**: Any rollback (`new_size < W_last`), split-view (same `tree_size`, distinct `merkle_root_sha256`), or consistency failure MUST immediately emit `ERR_AUDIT_EQUIVOCATION_DETECTED`, enter `QUARANTINED_EQUIVOCATION`, preserve dual-signed fraud proofs, and forbid automatic recovery.

## 4. `AuditUnavailableFailClosedAndRecoveryProtocol`
- **Five-State Machine**: `HEALTHY | DEGRADED_PROBING | FAIL_CLOSED_AUDIT_UNAVAILABLE | RECOVERING_RECONCILE | QUARANTINED_EQUIVOCATION`.
- **Zero Best-Effort Degradation (`I-13`)**: Disk `ENOSPC`, KMS failure, or Witness unreachability MUST return `AUDIT_UNAVAILABLE` with `0` Owner D/G state mutations; async in-memory buffering is strictly forbidden.
- **Ingress DoS Isolation & Bounded Micro-Batching (`I-22`)**: Unauthenticated deny floods are aggregated at ingress as `DENY_RATE_LIMIT_AGGREGATE`. Authenticated security-critical decisions are never dropped; bounded synchronous micro-batching (`T_batch_max_ms [TO_VALIDATE]`, `N_batch_max_entries [TO_VALIDATE]`) MUST block all callers until the Witness cosigns `covered_ledger_sequence >= sequence_number`.
- **Crash-Orphan Reconciliation (`I-16`)**: Replaying `idempotency_key` after a crash between Witness cosign and Owner G commit reconciles against Owner G receipts and appends `RECOVERY_COMMIT_CONFIRMED` or `RECOVERY_COMPENSATED_ABORT` without mutating or deleting the original `PRE_COMMIT_INTENT`.

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-SEC17-02-01` | Local ledger tail truncation, reordering, or tampering is detected `100%` by Witness `prove_append_only` -> `ERR_AUDIT_EQUIVOCATION_DETECTED`. |
| `GATE-SEC17-02-02` | Submitting two checkpoints with identical `tree_size` and distinct `merkle_root_sha256` immediately enters `QUARANTINED_EQUIVOCATION`, retains fraud proofs, and blocks auto-recovery. |
| `GATE-SEC17-02-03` | Injecting `ENOSPC`, KMS outage, or Witness blackhole returns `AUDIT_UNAVAILABLE` (`100%`) with `0` Owner D/G state changes and `0` in-memory fallback. |
| `GATE-SEC17-02-04` | Crash injection before/after Owner G commit + `idempotency_key` replay produces zero duplicate mutation, preserves `PRE_COMMIT_INTENT`, and appends `RECOVERY_COMMIT_CONFIRMED` or `RECOVERY_COMPENSATED_ABORT` (`I-16`). |
| `GATE-SEC17-02-05` | Full envelope scan confirms `0` plaintext PII/emails/prompts; shredding `subject_audit_pepper_epoch` breaks subject linkability while preserving 100% Merkle & Witness verification (`I-20`). |
| `GATE-SEC17-02-06` | All SLO/batch/timeout thresholds carry `TO_VALIDATE` (`I-22`), with 1:1 EN/zh-CN mirror parity (`I-23`, `I-24`). |
