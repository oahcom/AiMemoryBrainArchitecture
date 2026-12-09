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

## 2. `PolicyException` Contract, Approval Matrix, and Fail-Closed Lifecycle

Preserves `global-forget-target-inventory-and-completion-evidence.md` §11 as the minimum contract and extends it with audit-ledger cryptographic bindings. Any missing or malformed field invalidates the exception fail-closed and forces `Reopened`:

| # | Mandatory Field | Requirement |
|---|---|---|
| 1 | `exception_id` | Unique immutable identifier |
| 2 | `target_binding` | Exact operation/Forget ID, `TargetId`(s), `ScopeRef`, and explicit residual data class (wildcards forbidden) |
| 3 | `unmet_requirement_and_impossibility` | Exact unmet action/evidence and why technical completion is impossible |
| 4 | `rationale_and_risk_assessment` | Machine-readable reason code, legal/statutory-hold basis, and documented risk assessment |
| 5 | `approving_authority_and_independent_reviewer` | Named class-specific approver tuple (below) AND independent reviewer (`requester != independent_reviewer`; Owner I alone MUST NOT accept legal/privacy risk) |
| 6 | `validity_and_revocation_bounds` | `effective_time` (`issued_at`), finite `hard_expiry` (`expires_at > issued_at`), `review_date`, and `revocation_condition` (perpetual/unbounded exceptions forbidden) |
| 7 | `compensating_controls` | Active isolation, encryption, access restriction, and no-derivation/no-delivery boundaries (blocking index, Context, retrieval, training, backup propagation; or disabling `UNSUPPORTED` adapter) |
| 8 | `risk_owner_and_user_disclosure` | Named accountable `risk_owner` plus explicit `user_disclosure` requirement and status |
| 9 | `signed_audit_record_and_digest` | Signed audit record plus RFC 8785 JCS `audit_evidence_digest` linked to the audit ledger |

**Class-Specific Approval Matrix (§11)**: Legal hold (`Legal + Privacy`) · Backup delay (`Storage owner + Privacy/Security`) · External non-response (`Privacy/Legal + data owner + Security`) · Regulatory retention (`Legal/Privacy + audit owner`) · Availability exception (`Service owner + Security`, plus `Privacy` if retention involved) · Provider retention (`Legal/Privacy + Security + product/data owner`).

**Minimal State Machine & Fail-Closed Invariants**:
- **States**: `Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`; on `Expired` or `Revoked`, the bound Forget operation atomically enters `Reopened` and closes only via technical confirmation (`Resolved`) or a freshly approved `Requested -> Approved -> Active` exception.
- **Atomic Reopen (`I-FGT-10`)**: At `now_utc >= expires_at` or `Revoked`, `CompletedWithPolicyException` MUST atomically transition to `Reopened` (`Pending` / `Unknown`), requiring technical confirmation or a freshly approved, audited exception.
- **Strict Non-Equivalence & Mutual Exclusivity**: `PolicyException` NEVER maps to technical `Confirmed` or `PhysicallyErased`. `PhysicalErasureComplete` and `ApprovedRetentionException` are strictly mutually exclusive (`XOR`); `ApprovedRetentionException` contributes only to `CompletedWithPolicyException`. Immutable/WORM backups stay `BackupPending` or approved `PolicyException` until verified expiry/crypto-erasure; offline/`UNKNOWN`/`UNSUPPORTED` H adapter ACKs stay `Unknown` until independent approval and compensating controls are registered.

## 3. Key Lifecycle and Break-Glass Governance

| Control | Phase 1 (`DECIDED` Boundary) | Phase 2 (`CANDIDATE`) |
|---|---|---|
| Registration & algorithm pinning | Manual/config `TrustedKey` registry (`key_version`, `public_key_material`, `algorithm_allowlist`) | Automated KMS & issuer federation |
| Rotation & grace window | New signing uses newest `ACTIVE` key; prior key enters finite `GRACE` (verify-only); audit event emitted | Zero-downtime multi-region rotation |
| Revocation | `REVOKED` invalidates key immediately regardless of `not_after`; logged to audit ledger | Federated CRL/OCSP distribution |
| Emergency break-glass | Time-boxed (`expires_at`), dual-party approved, post-incident audit within 24h; never disables Forget suppression or tenant isolation | Automated break-glass workflow |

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
