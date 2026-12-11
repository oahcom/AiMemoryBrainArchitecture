---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Owner D logical Fence; Owner I Witness adjudication)"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "Pure-architecture contract for Issue #3064; does not claim runtime external Witness or TTL hard enforcement has shipped."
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
    canonical_status: Candidate
    canonical_scope: "Pure-architecture Forget/Restore independent Witness gap mapping and repeatable acceptance matrix for Issue #3064"
    canonical_scope_id: "security-governance/forget-restore-independent-witness-acceptance-matrix"
    canonical_scope_keywords:
      - "forget"
      - "restore"
      - "anti-rollback"
      - "witness"
      - "acceptance-matrix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/forget-restore-independent-witness-acceptance-matrix.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/forget-restore-independent-witness-acceptance-matrix.md"
---

# Forget / Restore Independent Witness Gap Mapping and Acceptance Matrix

- Source: [09-security-governance/forget-restore-independent-witness-acceptance-matrix.md](../../../09-security-governance/forget-restore-independent-witness-acceptance-matrix.md)
- Source revision: d0667b25893f60bc9894e0b1b7fcb1ff2f5262b0


## 1. Authority Boundary and Pure-Architecture Scope

Owner D holds sole logical authority for monotonic Forget Fence issuance, generation, and commit cursors. Owner I governs independent-fault-domain Witness adjudication and restore anti-rollback policy. This contract defines pure-architecture acceptance criteria for Issue #3064 without modifying `crates/**` and MUST NOT be interpreted as a claim that runtime external Witness verification or hard TTL enforcement has shipped.

## 2. Core Implementation Gap Mapping

| Gap ID | Architectural Requirement | Current Baseline Gap | Fail-Closed Rule |
|---|---|---|---|
| GAP-W1 | Independent-fault-domain Witness freshness (`LocalHardwareWitness` / `CloudExternalWitness`) | Local file HMAC Anchor verification is host-local and is NOT an independent-fault-domain Witness freshness proof. | Candidate activation MUST NOT treat local HMAC Anchor verification as external Witness freshness. |
| GAP-W2 | External monotonic control plane detecting whole-host rollback | Local Live Authority comparison cannot detect whole-host or whole-disk rollback that reverts candidate and live state together. | Restore verification MUST reject reliance on local-only watermark equality. |
| GAP-W3 | Media-level physical erasure proof | Logical Forget and application-layer overwrite or unlink do not prove physical erasure of remapped media blocks or lower-level snapshots. | Documentation and telemetry MUST NOT overclaim logical overwrite as physical media sanitization. |
| GAP-W4 | Runtime hard enforcement of `tombstone_retention_ttl > max_backup_retention_ttl` | Hard enforcement with a finite positive evidenced backup-retention bound is not implemented in `restore_gate.rs`. | Missing, non-positive, unbounded, or unverified backup TTL MUST force quarantine. |
| GAP-W5 | Disabled legacy Fence baseline and honest cleanup reporting | Legacy Event Store schema remains readable while local `record_forget()` and `restore_backup()` remain disabled in `forget_fence.rs`; restore activation cleanup has both best-effort and error-returning paths. | Cleanup outcomes MUST NOT be overclaimed as guaranteed zero-residue physical removal. |

## 3. Repeatable Restore Acceptance Matrix (All States Prohibit Active)

Every failure state below is an independent, repeatable fault-injection test. Activation into `Active` MUST be prohibited in all four states, and the candidate MUST remain `QUARANTINED` or fail closed.

| Failure State | Trigger Condition | Required Adjudication | Required Isolation & Error State |
|---|---|---|---|
| Witness ACK Loss | Witness ACK is missing, timed out, unreachable, or cryptographically invalid. | MUST reject activation and remain `QUARANTINED`. | Record missing-ACK evidence; `Active` prohibited. |
| Crash-After-Commit (Scenario B) | D durably committed generation `N+1`, but Witness did not durably acknowledge `N+1` before crash. | MUST quarantine candidate and require independent D-ledger reconciliation evidence. | Block serving until reconciled; `Active` prohibited. |
| Stale Backup Restore (Scenario A) | Witness or D authority durably advanced to `N+1` and generation `N` is restored, including whole-host rollback leaving local Live Authority stale. | MUST reject activation with `StaleVersion` rollback isolation. | Retain `QUARANTINED` isolation; `Active` prohibited. |
| TTL Out of Bounds | `tombstone_retention_ttl <= max_backup_retention_ttl`, or backup TTL is unknown, unbounded, non-positive, or unsupported by backup-directory evidence. | MUST reject activation and remain `QUARANTINED`. | Emit TTL-bound rejection evidence; `Active` prohibited. |

## 4. Mandatory Fault-Injection Evidence Record

Each repeatable acceptance run MUST record: fixture or snapshot ID and digest, D-ledger identity, Witness identity and high-water mark, TTL inputs (where applicable), validation decision, process exit or error state, and final isolation state. Reruns MUST NOT overwrite prior failure records, and process restarts MUST NOT automatically release `QUARANTINED` candidates.
