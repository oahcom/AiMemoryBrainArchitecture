---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/audit-and-exception-governance.md"
    en: "docs/en/09-security-governance/audit-and-exception-governance.md"
    zh-CN: "docs/zh-CN/09-security-governance/audit-and-exception-governance.md"
---

# Audit and Exception Governance

- **Status**: `PROPOSED` / `Draft` (Candidate architecture specification authored for `#3146`; does not claim Owner I or Architecture Owner approval, canonical ratification, or deployed code enforcement.)
- **Related Issues**: `#3146` (parent umbrella `#1872`; cross-references `#2915`, `#3101`, `#3064`).
- **Referenced By**: `09-security-governance/security-and-identity-overview.md` (§8 Governance gates and non-claims), `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (§11), and `09-security-governance/forget-retention-backup-and-erasure-policy.md`.

## 1. Purpose, Authority Boundary, and Non-Claims

This specification governs tamper-evident security audit evidence, cryptographic key lifecycle governance, and formal `PolicyException` risk acceptance across `09-security-governance`.

1. **Candidate Specification Only**: This document defines normative governance requirements; it does not certify that any runtime ledger, key-rotation service, or exception workflow is currently implemented in `crates/**`.
2. **No Substitution for Technical Controls**: A `PolicyException` documents bounded, approved residual risk; it MUST NEVER be reported as technical erasure, cryptographic verification success, or unconditional compliance.

## 2. Tamper-Evident Audit Ledger Contract

All security-critical decisions—authorization grants/denials, long-term memory privileged writes (`TM-01`), `PermissionEpoch` transitions (`DG-OPEN-01`), reinstatement rejections (`DG-OPEN-02`), Forget completion evaluations, key rotations/revocations, and `PolicyException` approvals/expirations—MUST emit structured, append-only audit records:

| Field | Requirement |
|---|---|
| `event_id` & `recorded_at_utc` | Monotonic/unique identifier and UTC timestamp |
| `actor_ref` & `scope_ref` | Typed `ActorRef` and `ScopeRef` (no raw unvalidated strings) |
| `permission_epoch` / `fence_generation` | Separate typed namespaces; MUST NOT be compared or substituted across domains |
| `decision` & `reason_code` | Explicit outcome (`ALLOW` \| `DENY` \| `UNKNOWN` \| `POLICY_EXCEPTION`) and machine-readable reason |
| `canonical_digest` | SHA-256 digest computed over **RFC 8785 JCS (UTF-16 code-unit sorted)** payload |
| `signer_key_id` & `signer_key_version` | Bound to an `ACTIVE` key in the Phase 1 `TrustedKey` registry (`threat-model-and-adversarial-test-plan.md` §4) |
| `pii_redaction_invariant` | Audit records MUST NOT store raw forgotten memory content, plaintext credentials, or unredacted user secrets |

## 3. `PolicyException` Minimum Approval and Lifecycle Contract

Strictly aligned with `security-and-identity-overview.md` (L176), `global-forget-target-inventory-and-completion-evidence.md` (§11), and `forget-retention-backup-and-erasure-policy.md`:

### 3.1 Mandatory Fields (Fail-Closed on Omission)

Every `PolicyException` record MUST contain all of the following fields; any missing or malformed field invalidates the exception and reopens the underlying operation:

1. `exception_id`: Unique immutable identifier.
2. `target_binding`: Exact `TargetId`, `ScopeRef`, and affected operation/Forget ID (wildcard or global perpetual exceptions are forbidden).
3. `independent_approver`: Named approver identity satisfying **separation of duties** (`requester != independent_approver`, e.g., Security/Privacy Officer, Legal Counsel, or Architecture Owner per residual domain).
4. `rationale`: Concrete legal, statutory-hold, or technical basis explaining why normal confirmation cannot be achieved.
5. `risk_owner`: Named accountable owner responsible for tracking remediation and review.
6. `compensating_controls`: Specific active controls isolating the residual data or capability (e.g., legal-hold isolation vault blocking index/context/retrieval/training flow, or disabling an `UNSUPPORTED` adapter).
7. `issued_at` & `expires_at`: Explicit finite UTC validity window (`expires_at > issued_at`). Perpetual or unbounded exceptions are strictly forbidden.
8. `audit_evidence_digest`: Cryptographic digest linking the approval record to the immutable audit ledger.

### 3.2 Lifecycle State Machine

`Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`

- **Atomic Reopen on Expiry or Revocation (`I-FGT-10`)**: The moment `now_utc >= expires_at` or a `Revoked` event is recorded, any operation previously evaluated as `CompletedWithPolicyException` MUST atomically transition to `Reopened` (`Pending` / `Unknown`) and require either technical confirmation or a newly approved, freshly audited exception.

## 4. Strict Non-Equivalence and Mutual Exclusivity Rules

1. **`PolicyException` != Technical Success**: Approving a `PolicyException` NEVER changes a target's technical state to `Confirmed` or `PhysicallyErased`.
2. **Mutual Exclusivity of Physical Erasure Outcomes**:
   - `PhysicalErasureComplete` and `ApprovedRetentionException` are **strictly mutually exclusive**.
   - A target or Forget operation MUST NOT carry both outcomes; `ApprovedRetentionException` MUST NOT imply `PhysicalErasureComplete` and can contribute only to `CompletedWithPolicyException`.
3. **Immutable/WORM Backups and External Recipients**:
   - Retained immutable/WORM backups remain `BackupPending` or an approved `PolicyException` until verified expiry/crypto-erasure—never `PhysicallyErased`.
   - Offline, `UNKNOWN`, or `UNSUPPORTED` H adapter ACKs remain `Unknown` by default and may transition to `PolicyException` ONLY after independent approval and compensating-control registration.

## 5. Key Lifecycle, Rotation, Revocation, and Break-Glass Governance

| Governance Control | Phase 1 Requirement (DECIDED Boundary) | Phase 2 Boundary (CANDIDATE) |
|---|---|---|
| Key registration & algorithm pinning | Manual/config-managed `TrustedKey` registry enforcing `key_version`, `public_key_material`, and `algorithm_allowlist` | Automated KMS scheduling and external issuer federation |
| Key rotation & grace window | New signatures use newest `ACTIVE` key; prior key enters finite `GRACE` for in-flight verification only; audit event emitted on transition | Automated zero-downtime multi-region rotation orchestration |
| Key revocation | Marking a key `REVOKED` immediately invalidates it regardless of `not_after`; revocation event recorded in audit ledger | Real-time federated CRL/OCSP distribution |
| Emergency break-glass | Time-boxed (`expires_at`), dual-party approved, mandatory post-incident audit review within 24 hours; never disables `Forget` suppression or cross-tenant isolation | Automated break-glass workflow integration |

## 6. Acceptance Criteria (`NOT RUN` — Architecture Acceptance Target)

| Check ID | Verification Target | Expected Outcome | Execution Status |
|---|---|---|---|
| `AUD-EXC-01` | Submit `PolicyException` missing any mandatory field (`expires_at`, `risk_owner`, `compensating_controls`, or `independent_approver`) | Rejected fail-closed; operation remains `Pending` / `Unknown` | `NOT RUN` |
| `AUD-EXC-02` | Self-approval attempt where `requester == independent_approver` | Rejected (`DENY_SOD_VIOLATION`) | `NOT RUN` |
| `AUD-EXC-03` | `PolicyException` reaches `expires_at` (`I-FGT-10`) | `CompletedWithPolicyException` atomically reopens to `Reopened` | `NOT RUN` |
| `AUD-EXC-04` | Attempt to label an `ApprovedRetentionException` target as `PhysicalErasureComplete` or unconditional `Completed` | Rejected (`DENY_MUTUALLY_EXCLUSIVE_OUTCOME`) | `NOT RUN` |
| `AUD-EXC-05` | Adapter returns `UNSUPPORTED` or `UNKNOWN` without an active `PolicyException` | Target remains `Unknown`; completion blocked | `NOT RUN` |
| `AUD-EXC-06` | Audit record emitted for Forget / revocation / denial | Contains RFC 8785 JCS digest, `signer_key_id`, `key_version`, and zero raw forgotten plaintext/secrets | `NOT RUN` |

## 7. Responsible Owners

| Area | Responsible Owner | Current Status |
|---|---|---|
| Audit & `PolicyException` governance policy | Owner I / Architecture Owner | `PROPOSED` / `Draft` |
| Audit ledger cryptographic signing & key-revocation enforcement | `CRATES/memory-authorization` | `OPEN` (blocking `MO-2`) |
| Legal-hold / retention exception approval | Legal / Privacy Officer & Risk Owner | Governance role boundary |
