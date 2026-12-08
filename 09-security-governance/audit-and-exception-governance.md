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
    source: null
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

### 3.1 Mandatory Fields & Class-Specific Approval Matrix (Preserving §11 Minimum Contract)

Preserving `global-forget-target-inventory-and-completion-evidence.md` §11 as the minimum normative contract and extending it with audit-ledger cryptographic bindings, every `PolicyException` record MUST contain all of the following fields (any omission or malformation invalidates the exception and forces `Reopened`):

1. `exception_id`: Unique immutable identifier.
2. `target_binding`: Exact operation/Forget ID, `TargetId`(s), `ScopeRef`, and explicit **residual data class** (wildcard or global perpetual exceptions are forbidden).
3. `unmet_requirement_and_impossibility`: Exact unmet action/evidence and concrete explanation of why technical completion cannot be achieved.
4. `rationale_and_risk_assessment`: Machine-readable reason code, legal/statutory-hold basis, and documented risk assessment.
5. `approving_authority_and_independent_reviewer`: Named class-specific approving authority AND named independent reviewer satisfying **separation of duties**:
   - **Class-specific approval matrix (per §11)**:
     - Legal hold: `Legal + Privacy`
     - Backup delay: `Storage owner + Privacy/Security`
     - External non-response: `Privacy/Legal + data owner + Security`
     - Regulatory retention: `Legal/Privacy + audit owner`
     - Availability exception: `Service owner + Security` (plus `Privacy` if retention is involved)
     - Provider retention: `Legal/Privacy + Security + product/data owner`
   - **Hard prohibitions**: An operator or request handler MUST NOT self-approve (`requester != independent_reviewer`); Owner I (Security Architect) acting alone MUST NOT accept legal or privacy risk.
6. `validity_and_revocation_bounds`: Explicit `effective_time` (`issued_at`), finite `hard_expiry` (`expires_at > issued_at`), scheduled `review_date`, and explicit `revocation_condition` (perpetual or unbounded exceptions are strictly forbidden).
7. `compensating_controls`: Concrete active controls enforcing **isolation**, **encryption**, **access restriction**, and **no-derivation / no-delivery** boundaries (blocking index, Context, retrieval, training, and normal backup propagation; or disabling an `UNSUPPORTED` adapter).
8. `risk_owner_and_user_disclosure`: Named accountable `risk_owner` plus explicit `user_disclosure` requirement and disclosure status.
9. `signed_audit_record_and_digest`: Cryptographically **signed audit record** plus its RFC 8785 JCS `audit_evidence_digest` linked to the immutable audit ledger.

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
