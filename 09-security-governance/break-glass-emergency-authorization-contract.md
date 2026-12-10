---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Security & Governance); Co-sign: Owner B (Domain Model)"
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
        - "Issue #3247: Break-Glass emergency authorization cross-layer contract (atomic split from PR #3251)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-architecture contract for #3247 with zero physical-source bindings; Rust implementation conformance in memory-authorization remains a separate follow-up."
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
    canonical_status: Canonical
    canonical_scope: "Break-Glass emergency authorization cross-layer contract and logical gap register (#3247)"
    canonical_scope_id: "security-governance/break-glass-emergency-authorization"
    canonical_scope_keywords:
      - break-glass
      - emergency-authorization
      - permission-epoch
      - anti-replay
      - approver-attestation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/break-glass-emergency-authorization-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/break-glass-emergency-authorization-contract.md"
---

# Break-Glass Emergency Authorization Contract

- **Lead Owner:** Owner I (`09-security-governance`) | **Co-sign:** Owner B (`02-domain-model`)
- **Tracks:** `#3247` (atomic split from `#3251`; zero overlap with `#3259` on `scope-and-revocation-policy.md`)
- **Scope Boundary:** Pure-architecture contract (`0` edits to `crates/**`, `scripts/ci/**`, `.github/workflows/**`, `INDEX.md`).

<a id="measured-source-vs-spec-gap-register"></a>
## 1. Logical Conformance Gap Register (`BG-GAP-01..03`)

| Gap ID | Logical Component | Contract-Bypass Gap | Classification |
|---|---|---|---|
| `BG-GAP-01` | `memory-authorization` (`BreakGlassGrant`) | Omits `tenant_id`, `policy_domain`, `permission_epoch`, `revocation_handle`, `nonce`, and `approver_attestations`. | `CONTRACT_BYPASS_GAP` (Phase 1 impl follow-up) |
| `BG-GAP-02` | `memory-authorization` (`validate_break_glass`) | Lacks cryptographic identity attestation, role authorization, persistent anti-replay nonce enforcement, system-state precedence (`RESTORE_FENCED`/`QUARANTINED`), authority/HWM continuity, tenant/domain isolation, `PermissionEpoch`, mid-window revocation, and `ForgetFence`. | `CONTRACT_BYPASS_GAP` (Phase 1 impl follow-up) |
| `BG-GAP-03` | `memory-authorization` (`validate_break_glass`) | Accepts unverified distinct `PrincipalRef` values without human identity/role/attestation verification, four mandatory obligations, or atomic single-use nonce consumption. | `CONTRACT_BYPASS_GAP` (Phase 1 impl follow-up) |

Until a dedicated Phase 1 implementation closes `BG-GAP-01..03` with full regression vectors, the Break-Glass validator MUST NOT be treated as conformant or production-ready.

<a id="part-i-break-glass-emergency-authorization-contract"></a>
## 2. Mandatory `BreakGlassGrant` Schema & Canonical Signing Payload

Every `BreakGlassGrant` MUST bind all 16 fields below (missing, empty, or malformed fields MUST fail closed):

| Field | Required Type / Constraint | Security Purpose |
|---|---|---|
| `grant_ref` | `BreakGlassGrantRef` (globally unique per issuance) | Immutable audit & revocation identifier; never reused |
| `tenant_id` / `policy_domain` | Authenticated `TenantId` + registered `PolicyDomainId` | Hard tenant isolation; binds `PermissionEpoch` and revocation stream |
| `principal` | Authenticated human/admin `PrincipalRef` | Requester identity; MUST NOT be routine automation or service |
| `operation` / `resource` / `audience` / `scope_set` | Exact single action (NEVER `delegate`), target resource, target service, explicit scopes | Prevents privilege broadening, lateral movement, and token confusion |
| `permission_epoch` / `revocation_handle` | Authoritative issuance `PermissionEpoch` + `RevocationHandle` (`target_type=break_glass_grant`, `target_id=grant_ref`, `issuer`, `policy_domain`, `permission_epoch`, `seq`) | Anchors grant to monotonic generation and enables immediate mid-window revocation |
| `nonce` | `SingleUseNonce` (`>= 128` bits entropy, bound to `(tenant_id, policy_domain, grant_ref, operation, resource)`) | Single-operation consumption & anti-replay |
| `reason` | Structured `reason_code` + explanation (`>= 16` non-whitespace chars) | Mandatory incident traceability |
| `approvers` | `Vec<PrincipalRef>` (`len >= 2`, distinct, none equal to `principal`) | Dual-control separation of duties |
| `approver_attestations` | Exact 1-to-1 binding with `approvers` (`approver_id`, `approver_key_id`, `algorithm_version`, `role_claim_ref`, `signed_at_secs`, signature) | Eliminates forged `PrincipalRef` and metadata tampering; aligns with [Principal, ActorRef and Authorization Contract](principal-actor-and-authorization-contract.md) |
| `issued_at_secs` / `expires_at_secs` | `u64` timestamps (`0 < expires_at_secs - issued_at_secs <= 900`) | Hard 15-minute ceiling (`MAX_BREAK_GLASS_LIFETIME_SECS = 900`) |
| `obligations` | Non-empty set containing `Audit`, `NotifySecurity`, `Review`, `RevokeAfterUse` | Post-incident accountability and immediate post-use termination |

- **First-Layer Grant Digest (`BreakGlassGrantSigningPayloadV1`):** Serialize all authorization-boundary fields (`schema_version="BreakGlassGrantSigningPayloadV1"`, `grant_ref`, `tenant_id`, `policy_domain`, `principal`, `operation`, `resource`, `audience`, sorted deduplicated `scope_set`, `permission_epoch`, `revocation_handle`, `nonce`, `reason`, sorted deduplicated `approvers`, `issued_at_secs`, `expires_at_secs`, sorted deduplicated `obligations`; excluding `approver_attestations`) via **RFC 8785 JCS (UTF-8)** and hash as `canonical_grant_digest = SHA-256("aimba.break_glass.grant.v1\x00" || JCS_UTF8(payload))`. Missing or extra fields MUST fail closed.
- **Second-Layer Attestation Digest (`ApproverAttestationSigningPayloadV1`):** Each approver MUST sign `SHA-256("aimba.break_glass.attestation.v1\x00" || JCS_UTF8(payload))` over `schema_version="ApproverAttestationSigningPayloadV1"`, `canonical_grant_digest`, `approver_id`, `approver_key_id`, `algorithm_version`, `role_claim_ref`, and `signed_at_secs` (excluding signature). Verification MUST enforce exact 1-to-1 `approvers` <-> `approver_attestations` binding; duplicates, unlisted approvers, or key/metadata tampering MUST fail closed with `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`).

## 3. Deterministic 10-Step Fail-Closed Validation & Atomic CAS Linearization

Every protected Break-Glass operation MUST execute all 10 checks in strict order as inputs to one atomic commit/disclosure linearization operation; the first failure MUST abort fail-closed:

1. **System State Precedence:** Deny if `RESTORE_FENCED` or `QUARANTINED` (`STALE_FENCE` / `BREAK_GLASS_BLOCKED_BY_RESTORE_FENCE`, `BREAK_GLASS_BLOCKED_BY_QUARANTINE`).
2. **Authority & HWM Continuity:** Deny if policy authority is unavailable or HWM is gapped/`uncertain` (`GRANT_REVOCATION_UNAVAILABLE` / `BREAK_GLASS_AUTHORITY_UNCERTAIN`).
3. **Tenant & Domain Isolation:** Require exact match of `tenant_id` and `policy_domain` (`SCOPE_DENIED` / `BREAK_GLASS_TENANT_MISMATCH`, `BREAK_GLASS_DOMAIN_MISMATCH`).
4. **Lifetime & Freshness:** Require `0 < expires_at_secs - issued_at_secs <= 900`, `issued_at_secs <= now_secs < expires_at_secs`, and bounded clock skew (`GRANT_INVALID` / `BREAK_GLASS_INVALID_LIFETIME`, `BREAK_GLASS_NOT_YET_VALID`, `BREAK_GLASS_EXPIRED`).
5. **Reason & Obligations:** Require `reason >= 16` non-whitespace chars and all four mandatory obligations (`GRANT_INVALID` / `BREAK_GLASS_INVALID_REASON`, `BREAK_GLASS_MISSING_OBLIGATION`).
6. **Approver Quorum, Role & Attestation:** Verify `>= 2` distinct active human approvers (`!= principal`) with Break-Glass Approver role in `(tenant_id, policy_domain)` and valid two-layer JCS signatures (`SIGNATURE_INVALID` / `BREAK_GLASS_APPROVER_UNVERIFIED`; `AUTH_FAILED` / `BREAK_GLASS_APPROVER_ROLE_DENIED`; `GRANT_INVALID` / `BREAK_GLASS_APPROVER_QUORUM_FAILED`).
7. **Epoch, Mid-Window Revocation & Approver Cascade:** Verify unrevoked `revocation_handle`, valid `permission_epoch`, and continuing qualification of every approver at current HWM (`GRANT_INVALID` / `BREAK_GLASS_REVOKED`, `BREAK_GLASS_APPROVER_REVOKED`, `BREAK_GLASS_EPOCH_STALE`).
8. **ForgetFence Non-Bypass:** Deny if target resource/lineage is covered by active Owner D `ForgetFence` (`FORGOTTEN_TOMBSTONE` / `BREAK_GLASS_FORGET_FENCE_DENIED`).
9. **Exact Binding & No-Delegation:** Verify exact `principal`, `operation`, `resource`, `audience`, `scope_set`; reject `delegate` and routine automation (`SCOPE_DENIED` / `BREAK_GLASS_BINDING_MISMATCH`; `GRANT_INVALID` / `BREAK_GLASS_DELEGATION_FORBIDDEN`).
10. **Atomic Single-Use Nonce Consumption & Anti-TOCTOU CAS:** The authoritative boundary MUST execute one atomic conditional CAS against the typed pair `(PermissionEpoch, ForgetFence)` while committing/disclosing and consuming `(tenant_id, policy_domain, grant_ref, nonce)`. A failed CAS MUST NOT consume the nonce or emit protected bytes; duplicate nonce MUST deny (`IDEMPOTENCY_CONFLICT` / `BREAK_GLASS_NONCE_REPLAYED`); indeterminate replay store MUST deny (`GRANT_REVOCATION_UNAVAILABLE` / `BREAK_GLASS_REPLAY_STATE_UNCERTAIN`).

## 4. State Machine, Approver Cascade & Priority Matrix

- **Terminal States:** `ISSUED` -> `ACTIVE` -> terminal `{CONSUMED, REVOKED_MID_WINDOW, INVALIDATED_BY_APPROVER, EXPIRED}`. Terminal grants MUST NEVER be reactivated; any follow-up action requires a new `grant_ref`, fresh dual attestations, and a fresh `nonce`.
- **Approver Cascade:** Revoking, suspending, or demoting any approver advances `PermissionEpoch` and immediately transitions the grant to `INVALIDATED_BY_APPROVER` even within the 15-minute window.
- **Strict Precedence:** `RESTORE_FENCED` > `QUARANTINED` > Owner D `ForgetFence` > Authority/HWM availability > valid single-use Break-Glass grant.

## 5. `#3116` Target Error-Code Alignment & Negative Test Vectors (`BG-V01..BG-V18`)

Issue `#3116` (`OPEN`) owns the 27-symbol cross-module error-code registry in `01-system-architecture/system-architecture-specification.md`; this contract introduces zero new top-level codes and pairs 21 domain-local `BREAK_GLASS_*` audit `reason_code` values 1-to-1 with target `#3116` codes:

| Vector ID | Adversarial / Fault Scenario | Expected `#3116` `error_code` (`reason_code`) |
|---|---|---|
| `BG-V01` / `BG-V02` | Forged `PrincipalRef` without valid attestation / approver lacks active role | `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`) / `AUTH_FAILED` (`BREAK_GLASS_APPROVER_ROLE_DENIED`) |
| `BG-V03` / `BG-V04` | Mid-window grant revocation / mid-window approver revocation or demotion | `GRANT_INVALID` (`BREAK_GLASS_REVOKED`) / `GRANT_INVALID` (`BREAK_GLASS_APPROVER_REVOKED`) |
| `BG-V05` / `BG-V06` | Single-use `nonce` replay / anti-replay store unavailable or indeterminate | `IDEMPOTENCY_CONFLICT` (`BREAK_GLASS_NONCE_REPLAYED`) / `GRANT_REVOCATION_UNAVAILABLE` (`BREAK_GLASS_REPLAY_STATE_UNCERTAIN`) |
| `BG-V07` / `BG-V08` | Store in `RESTORE_FENCED` or `QUARANTINED` / target covered by `ForgetFence` | `STALE_FENCE` (`BREAK_GLASS_BLOCKED_BY_RESTORE_FENCE`/`_QUARANTINE`) / `FORGOTTEN_TOMBSTONE` (`BREAK_GLASS_FORGET_FENCE_DENIED`) |
| `BG-V09` / `BG-V10` | Mismatched tenant, stale epoch, or uncertain HWM / missing mandatory obligation | `SCOPE_DENIED` (`BREAK_GLASS_TENANT_MISMATCH`) / `GRANT_INVALID` (`BREAK_GLASS_EPOCH_STALE`, `BREAK_GLASS_MISSING_OBLIGATION`) / `GRANT_REVOCATION_UNAVAILABLE` (`BREAK_GLASS_AUTHORITY_UNCERTAIN`) |
| `BG-V11`–`BG-V14` | Post-sign field tampering, cross-tenant or cross-resource transplant, or 1-to-1 approver binding violation | `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`) |
| `BG-V15`–`BG-V17` | Post-sign attestation metadata tampering (`signed_at_secs`, `role_claim_ref`, or `algorithm_version`) | `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`) |
| `BG-V18` | Concurrent revocation or Forget advances `(PermissionEpoch, ForgetFence)` before CAS linearization | `DENY`; CAS fails with zero mutation/disclosure (`GRANT_INVALID` / `BREAK_GLASS_EPOCH_STALE` or `FORGOTTEN_TOMBSTONE` / `BREAK_GLASS_FORGET_FENCE_DENIED`) |

## 6. LIFO Rollback & Non-Goals

- **LIFO Rollback:** Pure-architecture documentation delta limited to `09-security-governance` and its EN/zh-CN mirrors; reverting restores prior state without affecting implementation or critical paths.
- **Non-Goals:** Does NOT modify Rust crates (`crates/**`), `scope-and-revocation-policy.md` (serialized behind `#3259`), `partial-scope-projection-addendum.md` (`#3123` split), or `14-ai-development/work-items/INDEX.md`.
