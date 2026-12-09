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

- **Scope & Non-Claims**: Candidate specification (`PROPOSED` / `Draft`) for `#3146` (umbrella `#1872`; cross-refs `#2915`, `#3101`, `#3064`; referenced by `security-and-identity-overview.md` §8, `global-forget-target-inventory-and-completion-evidence.md` §11, `forget-retention-backup-and-erasure-policy.md`). Governs tamper-evident audit evidence, key lifecycle, and `PolicyException` risk acceptance; does **not** claim Owner approval, canonical ratification, or deployed `crates/**` enforcement.

## 1. Tamper-Evident Audit Ledger Contract

All security-critical decisions—authorization grants/denials, privileged long-term memory writes (`TM-01`), `PermissionEpoch` transitions (`DG-OPEN-01`), reinstatement rejections (`DG-OPEN-02`), Forget evaluations, key rotations/revocations, and `PolicyException` lifecycle events—MUST emit append-only structured records:

| Field | Normative Requirement |
|---|---|
| `event_id`, `recorded_at_utc` | Monotonic/unique ID and UTC timestamp |
| `actor_ref`, `scope_ref` | Typed `ActorRef` / `ScopeRef` (raw unvalidated strings forbidden) |
| `permission_epoch` / `fence_generation` | Disjoint typed namespaces; MUST NOT be compared or substituted across domains |
| `decision`, `reason_code` | Explicit outcome (`ALLOW` \| `DENY` \| `UNKNOWN` \| `POLICY_EXCEPTION`) and machine-readable reason |
| `canonical_digest` | SHA-256 over **RFC 8785 JCS (UTF-16 code-unit sorted)** payload |
| `signer_key_id`, `signer_key_version` | Bound to an `ACTIVE` Phase 1 `TrustedKey` (`threat-model-and-adversarial-test-plan.md` §3) |
| `pii_redaction_invariant` | Zero raw forgotten memory plaintext, credentials, or unredacted user secrets |

## 2. `PolicyException` Audit Extension and Fail-Closed Lifecycle

Normative baseline fields (exact operation/`TargetId`/`ScopeRef`/residual data class, unmet requirement & impossibility, rationale/legal basis & risk assessment, class-specific approval matrix, validity/revocation bounds, compensating controls, and `risk_owner`/`user_disclosure`) are defined once in `global-forget-target-inventory-and-completion-evidence.md` §11 and inherited verbatim without duplication. This specification adds the audit-ledger cryptographic bindings and fail-closed lifecycle rules:

- **Audit-Ledger Extensions**: Every `PolicyException` record binds an immutable `exception_id`, a cryptographically signed audit record, and an RFC 8785 JCS `audit_evidence_digest` linked to the append-only audit ledger (§1). Wildcard targets are forbidden; missing or malformed §11/audit fields invalidate the exception fail-closed and force `Reopened`.
- **Separation of Duties & Finite Bounds**: `requester != independent_reviewer`; Owner I alone MUST NOT accept legal/privacy risk. Every exception requires `effective_time` (`issued_at`) and finite `hard_expiry` (`expires_at > issued_at`); perpetual or unbounded exceptions MUST NOT be approved.
- **Minimal State Machine & Atomic Reopen (`I-FGT-10`)**: `Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`. At `now_utc >= expires_at` or `Revoked`, `CompletedWithPolicyException` MUST atomically transition to `Reopened` (`Pending` / `Unknown`), requiring technical confirmation or a freshly approved, audited exception.
- **Strict Non-Equivalence & Mutual Exclusivity**: `PolicyException` MUST NOT map to technical `Confirmed` or `PhysicallyErased`. `PhysicalErasureComplete` and `ApprovedRetentionException` are strictly mutually exclusive (`XOR`); `ApprovedRetentionException` contributes only to `CompletedWithPolicyException`. Immutable/WORM backups stay `BackupPending` or approved `PolicyException` until verified expiry/crypto-erasure; offline/`UNKNOWN`/`UNSUPPORTED` H adapter ACKs stay `Unknown` until independent approval and compensating controls are registered.

## 3. Key Lifecycle and Break-Glass Governance

| Control | Phase 1 (`DECIDED` Boundary) | Phase 2 (`CANDIDATE`) |
|---|---|---|
| Registration & algorithm pinning | Manual/config `TrustedKey` registry (`key_version`, `public_key_material`, `algorithm_allowlist`) | Automated KMS & issuer federation |
| Rotation & grace window | New signing uses newest `ACTIVE` key; prior key enters finite `GRACE` (verify-only); audit event emitted | Zero-downtime multi-region rotation |
| Revocation | `REVOKED` invalidates key immediately regardless of `not_after`; logged to audit ledger | Federated CRL/OCSP distribution |
| Emergency break-glass | Time-boxed (`expires_at`), dual-party approved, post-incident audit within 24h; MUST NOT disable Forget suppression or tenant isolation | Automated break-glass workflow |

## 4. Acceptance Criteria (`NOT RUN`) and Owners

| Check ID | Verification Target | Expected Fail-Closed Outcome | Status |
|---|---|---|---|
| `AUD-EXC-01` | `PolicyException` missing any mandatory field (`expires_at`, `risk_owner`, `compensating_controls`, `independent_approver`) | Rejected fail-closed; operation stays `Pending` / `Unknown` | `NOT RUN` |
| `AUD-EXC-02` | Self-approval attempt (`requester == independent_approver`) | Rejected (`DENY_SOD_VIOLATION`) | `NOT RUN` |
| `AUD-EXC-03` | `PolicyException` reaches `expires_at` (`I-FGT-10`) | `CompletedWithPolicyException` atomically reopens to `Reopened` | `NOT RUN` |
| `AUD-EXC-04` | Label `ApprovedRetentionException` target as `PhysicalErasureComplete` or unconditional `Completed` | Rejected (`DENY_MUTUALLY_EXCLUSIVE_OUTCOME`) | `NOT RUN` |
| `AUD-EXC-05` | Adapter returns `UNSUPPORTED` or `UNKNOWN` without active `PolicyException` | Target remains `Unknown`; completion blocked | `NOT RUN` |
| `AUD-EXC-06` | Audit record emitted for Forget / revocation / denial | Contains RFC 8785 JCS digest, `signer_key_id`, `key_version`, zero raw forgotten plaintext/secrets | `NOT RUN` |

**Owners**: Audit & `PolicyException` policy -> Owner I / Architecture Owner (`PROPOSED` / `Draft`); audit signing & key-revocation enforcement -> `CRATES/memory-authorization` (`OPEN`, blocking `MO-2`); legal-hold/retention approvals -> Legal / Privacy Officer & Risk Owner.
