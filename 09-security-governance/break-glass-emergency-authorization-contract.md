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
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/break-glass-emergency-authorization-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/break-glass-emergency-authorization-contract.md"
---

# Break-Glass Emergency Authorization Contract

- **Lead Owner:** Owner I (`09-security-governance`) | **Co-sign:** Owner B (`02-domain-model`)
- **Tracks:** `#3247` (atomic split from `#3251`; zero overlap with `#3259` on `scope-and-revocation-policy.md`)
- **Scope Boundary:** Standalone zero-overlap prerequisite normative pure-architecture contract (`0` edits to `crates/**`, `scripts/ci/**`, `.github/workflows/**`, `INDEX.md`); mounting and synchronization into existing `scope-and-revocation-policy.md` §15, `principal-actor-and-authorization-contract.md`, and `09-security-governance/README.md` are explicitly split into an independent downstream PR after `#3259` merges.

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

Every `BreakGlassGrant` MUST bind all 17 fields below (missing, empty, or malformed fields MUST fail closed):

| Field | Required Type / Constraint | Security Purpose |
|---|---|---|
| `grant_ref` | `BreakGlassGrantRef` (globally unique per issuance) | Immutable audit & revocation identifier; never reused |
| `tenant_id` / `policy_domain` | Authenticated `TenantId` + registered `PolicyDomainId` | Hard tenant isolation; binds `PermissionEpoch` and revocation stream |
| `principal` | Authenticated human/admin `PrincipalRef` | Requester identity; MUST NOT be routine automation or service |
| `operation` / `resource` / `audience` / `scope_set` | Exact single action, target resource and service; `scope_set` is an explicit singleton exactly matching that action/resource | Prevents privilege broadening, lateral movement, and token confusion |
| `permission_epoch` / `revocation_handle` | Authoritative issuance `PermissionEpoch` + `RevocationHandle` (`target_type=break_glass_grant`, `target_id=grant_ref`, `issuer`, `policy_domain`, `permission_epoch`, `seq`) | Anchors grant to monotonic generation and enables immediate mid-window revocation |
| `nonce` | `SingleUseNonce` (`>= 128` bits entropy, bound to `(tenant_id, policy_domain, grant_ref, operation, resource)`) | Single-operation consumption & anti-replay |
| `reason` | Typed `BreakGlassReason` object containing required `incident_ref: IncidentRef`, `reason_code: BreakGlassReasonCode`, and `explanation` (`>= 16` non-whitespace characters) | Mandatory typed incident traceability; `incident_ref` is part of the signed grant |
| `approvers` | `Vec<PrincipalRef>` (`len >= 2`, distinct by canonical identity tuple `(issuer_id, security_domain, principal_id)`, none equal to `principal`'s canonical identity tuple; duplicate tuples with identical or differing metadata MUST be rejected fail-closed before sorting or quorum counting) | Dual-control separation of duties; prevents a single approver from being double-counted toward quorum |
| `approver_attestations` | Exact 1-to-1 binding with `approvers` (`approver_id`, `approver_key_id`, `algorithm_version`, `role_claim_ref`, `signed_at_secs`, signature) | Eliminates forged `PrincipalRef` and metadata tampering; aligns with [Principal, ActorRef and Authorization Contract](principal-actor-and-authorization-contract.md) |
| `issued_at_secs` / `expires_at_secs` | `u64` timestamps (`0 < expires_at_secs - issued_at_secs <= 900`) | Hard 15-minute ceiling (`MAX_BREAK_GLASS_LIFETIME_SECS = 900`) |
| `obligations` | Non-empty set containing `Audit`, `NotifySecurity`, `Review`, `RevokeAfterUse` | Pre-execution audit evidence, notification, review, and immediate post-use termination |

- **Emergency Activation Predicate (fail-closed):** A grant MAY be activated only for a declared, active critical incident whose required typed `reason.incident_ref: IncidentRef` identifies that incident, with credible imminent material harm to confidentiality, integrity, or availability, and a documented containment action for which the ordinary authorization path is unavailable or cannot meet the containment deadline; the action MUST be necessary, proportionate, and the narrowest safe option. Approval requires at least two distinct, authenticated human Break-Glass Approvers in the same `(tenant_id, policy_domain)`, neither the requester, with a valid attestation from every listed approver (no one-person override); activation and use MUST remain within the grant’s single-use binding and `<= 900`-second lifetime. Routine, planned, convenience, testing, or non-emergency work MUST use ordinary authorization and MUST NOT activate Break-Glass. Missing/uncertain typed incident evidence, `reason.incident_ref`, quorum, role, attestation, or TTL MUST deny activation.
- **Audit Obligation Fail-Closed:** Before any protected action or disclosure, an immutable audit record binding the complete structured `reason` (including typed `reason.incident_ref`, `reason.reason_code`, and `reason.explanation`), grant digest, requester, exact operation/resource/scope, all approver identities and attestations, `PermissionEpoch`, `ForgetFence` validation context, nonce, and expiry MUST be durably persisted and its successful persistence confirmed. The `reason.incident_ref` MUST be bound into this immutable pre-execution audit record. Audit unavailability, write failure, uncertain persistence, or inability to establish immutability MUST deny execution; asynchronous, best-effort, volatile, or post-execution audit is not a substitute. A later final-CAS denial may leave the immutable denial-attempt record, but MUST release no protected effect.
- **Least-Privilege / No-Wildcard Scope Bound:** `scope_set` MUST be a finite, non-empty, explicitly enumerated singleton exact `(resource, operation)` pair matching the grant’s `resource` and `operation`; `*`, `**`, glob/prefix patterns, `all`, implicit defaults, and any wildcard or indirect expansion are forbidden. The grant authorizes only that exact pair for one invocation, one nonce consumption, and no delegation; broader work requires ordinary authorization or a separately approved grant.

- **First-Layer Grant Digest (`BreakGlassGrantSigningPayloadV1`):** Serialize all authorization-boundary fields (`schema_version="BreakGlassGrantSigningPayloadV1"`, `grant_ref`, `tenant_id`, `policy_domain`, `principal`, `operation`, `resource`, `audience`, sorted deduplicated `scope_set`, `permission_epoch`, `revocation_handle`, `nonce`, the complete structured `reason` object (including required typed `reason.incident_ref`, `reason.reason_code`, and `reason.explanation`), `approvers` (after explicitly rejecting any duplicate `(issuer_id, security_domain, principal_id)` tuple—even when auxiliary/descriptive metadata differs—before sorting by `(issuer_id, security_domain, principal_id)`, so no single approver can be silently deduplicated or double-counted toward quorum), `issued_at_secs`, `expires_at_secs`, sorted deduplicated `obligations`; excluding `approver_attestations`) via **RFC 8785 JCS (UTF-8)** and hash as `canonical_grant_digest = SHA-256("aimba.break_glass.grant.v1\x00" || JCS_UTF8(payload))`. `reason.incident_ref` MUST therefore be serialized as part of `reason` and cryptographically bound by `canonical_grant_digest`; missing or extra fields MUST fail closed.
- **Second-Layer Attestation Digest (`ApproverAttestationSigningPayloadV1`):** Each approver MUST sign using registered, non-revoked keys over `SHA-256("aimba.break_glass.attestation.v1\x00" || JCS_UTF8(payload))` covering `schema_version="ApproverAttestationSigningPayloadV1"`, `canonical_grant_digest`, `approver_id`, `approver_key_id`, `algorithm_version`, `role_claim_ref`, and `signed_at_secs` (excluding signature). Each `approver_id` MUST resolve unambiguously to its canonical `(issuer_id, security_domain, principal_id)` tuple; verification MUST enforce exact 1-to-1 `approvers` <-> `approver_attestations` binding on that canonical tuple, and duplicates, unlisted approvers, or key/metadata tampering MUST fail closed with `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`).

## 3. Deterministic 10-Step Fail-Closed Validation & Atomic CAS Linearization


Every protected Break-Glass operation MUST execute all 10 checks in strict order as inputs to one atomic commit/disclosure linearization operation; the first failure MUST abort fail-closed:

1. **System State Precedence:** Deny if typed system state is `RESTORE_FENCED` or `QUARANTINED` (`STALE_FENCE` / `BREAK_GLASS_BLOCKED_BY_RESTORE_FENCE`, `BREAK_GLASS_BLOCKED_BY_QUARANTINE`).
2. **ForgetFence Non-Bypass:** Deny if the target resource or any covered lineage is under an active Owner D `ForgetFence` (`FORGOTTEN_TOMBSTONE` / `BREAK_GLASS_FORGET_FENCE_DENIED`). This check strictly precedes Authority/HWM evaluation.
3. **Authority & HWM Continuity:** Deny if policy authority is unavailable, HWM is gapped/`uncertain`, or its authoritative continuity token cannot be verified (`GRANT_REVOCATION_UNAVAILABLE` / `BREAK_GLASS_AUTHORITY_UNCERTAIN`).
4. **Tenant & Domain Isolation:** Require exact match of `tenant_id` and `policy_domain` (`SCOPE_DENIED` / `BREAK_GLASS_TENANT_MISMATCH`, `BREAK_GLASS_DOMAIN_MISMATCH`).
5. **Lifetime & Freshness:** Require `0 < expires_at_secs - issued_at_secs <= 900`, `issued_at_secs <= now_secs < expires_at_secs`, and bounded clock skew (`GRANT_INVALID` / `BREAK_GLASS_INVALID_LIFETIME`, `BREAK_GLASS_NOT_YET_VALID`, `BREAK_GLASS_EXPIRED`).
6. **Reason & Obligations:** Require an incident-linked reason of at least 16 non-whitespace characters and all four mandatory obligations, including pre-execution `Audit` (`GRANT_INVALID` / `BREAK_GLASS_INVALID_REASON`, `BREAK_GLASS_MISSING_OBLIGATION`).
7. **Approver Quorum, Role & Attestation:** Before sorting or quorum counting, explicitly reject any duplicate canonical `(issuer_id, security_domain, principal_id)` tuple in `approvers` (even when auxiliary/descriptive metadata differs) so a single approver cannot be double-counted toward quorum (`GRANT_INVALID` / `BREAK_GLASS_APPROVER_QUORUM_FAILED`). Verify at least two distinct active human approvers (by `(issuer_id, security_domain, principal_id)`, none equal to `principal`) with Break-Glass Approver role in `(tenant_id, policy_domain)` and valid two-layer JCS signatures (`SIGNATURE_INVALID` / `BREAK_GLASS_APPROVER_UNVERIFIED`; `AUTH_FAILED` / `BREAK_GLASS_APPROVER_ROLE_DENIED`; `GRANT_INVALID` / `BREAK_GLASS_APPROVER_QUORUM_FAILED`).
8. **Epoch, Mid-Window Revocation & Approver Cascade:** Verify unrevoked `revocation_handle`, current `permission_epoch`, and continuing qualification of every approver (`GRANT_INVALID` / `BREAK_GLASS_REVOKED`, `BREAK_GLASS_APPROVER_REVOKED`, `BREAK_GLASS_EPOCH_STALE`).
9. **Exact Binding & No-Delegation:** Verify exact `principal`, `operation`, `resource`, `audience`, and singleton `scope_set`; reject `delegate`, wildcard expansion, and routine automation (`SCOPE_DENIED` / `BREAK_GLASS_BINDING_MISMATCH`; `GRANT_INVALID` / `BREAK_GLASS_DELEGATION_FORBIDDEN`).
10. **Final Atomic CAS, Steps 1–9 Revalidation, Nonce Consumption & Anti-TOCTOU:** At the final commit/external-disclosure linearization point, one atomic conditional operation MUST revalidate all preconditions of Steps 1–9 against the validated snapshots to prevent TOCTOU races—explicitly including typed `RESTORE_FENCED`/`QUARANTINED` system state (Step 1), Owner D `ForgetFence` (Step 2), Authority/HWM continuity (Step 3), tenant/domain isolation and exact single-action binding/no-delegation invariants (Steps 4 & 9), trusted current time `issued_at_secs <= now_secs < expires_at_secs` (Step 5), durable immutable pre-execution `Audit` persistence confirmation and mandatory obligations (Step 6), distinct approver quorum/attestation validity (Step 7), and unrevoked `revocation_handle`, current `PermissionEpoch`, and continuing qualification of every approver (Step 8). At that same linearization point it MUST atomically require `issued_at_secs <= now_secs < expires_at_secs` using a determinable trusted `now_secs`; if trusted current time is unavailable or indeterminate, or `now_secs >= expires_at_secs`, it MUST fail closed with `GRANT_INVALID` / `BREAK_GLASS_EXPIRED` (and `GRANT_INVALID` / `BREAK_GLASS_NOT_YET_VALID` when `now_secs < issued_at_secs`), produce zero protected mutation/disclosure, and MUST NOT consume the nonce. Only if every Steps 1–9 precondition, state, version, fence, and TTL comparison succeeds MAY the operation consume `(tenant_id, policy_domain, grant_ref, nonce)` and commit/disclose the single authorized action atomically. Any other Steps 1–9 drift, unavailable or indeterminate authority, active fence, revocation/approver cascade, or failed comparison MUST likewise deny with zero protected mutation/disclosure and MUST NOT consume the nonce. Duplicate nonce MUST deny (`IDEMPOTENCY_CONFLICT` / `BREAK_GLASS_NONCE_REPLAYED`); indeterminate replay state MUST deny (`GRANT_REVOCATION_UNAVAILABLE` / `BREAK_GLASS_REPLAY_STATE_UNCERTAIN`).

## 4. State Machine, Approver Cascade & Priority Matrix

- **Terminal States:** `ISSUED` -> `ACTIVE` -> terminal `{CONSUMED, REVOKED_MID_WINDOW, INVALIDATED_BY_APPROVER, EXPIRED}`. Terminal grants MUST NEVER be reactivated; any follow-up action requires a new `grant_ref`, fresh dual attestations, and a fresh `nonce`.
- **Approver Cascade:** Revoking, suspending, or demoting any approver advances `PermissionEpoch` and immediately transitions the grant to `INVALIDATED_BY_APPROVER` even within the 15-minute window.
- **Strict Precedence:** `RESTORE_FENCED` > `QUARANTINED` > Owner D `ForgetFence` > Authority/HWM availability > valid single-use Break-Glass grant; ForgetFence MUST strictly precede Authority/HWM.

## 5. `#3116` Target Error-Code Alignment & Negative Test Vectors (`BG-V01..BG-V18`)

**Pending External Dependency (`#3116`):** Issue `#3116` (`OPEN`, not yet merged into `01-system-architecture/system-architecture-specification.md` at this revision) owns the target 27-symbol cross-module error-code registry. Accordingly, this contract does **not** claim verified conformance against a merged `#3116` registry; it introduces zero new top-level codes and specifies provisional 1-to-1 target pairings of 21 domain-local `BREAK_GLASS_*` audit `reason_code` values subject to reconciliation when `#3116` lands:

| Vector ID | Adversarial / Fault Scenario | Expected `#3116` `error_code` (`reason_code`) |
|---|---|---|
| `BG-V01` / `BG-V02` | Forged `PrincipalRef` without valid attestation / approver lacks active role | `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`) / `AUTH_FAILED` (`BREAK_GLASS_APPROVER_ROLE_DENIED`) |
| `BG-V03` / `BG-V04` | Mid-window grant revocation / mid-window approver revocation or demotion | `GRANT_INVALID` (`BREAK_GLASS_REVOKED`) / `GRANT_INVALID` (`BREAK_GLASS_APPROVER_REVOKED`) |
| `BG-V05` / `BG-V06` | Single-use `nonce` replay / anti-replay store unavailable or indeterminate | `IDEMPOTENCY_CONFLICT` (`BREAK_GLASS_NONCE_REPLAYED`) / `GRANT_REVOCATION_UNAVAILABLE` (`BREAK_GLASS_REPLAY_STATE_UNCERTAIN`) |
| `BG-V07` / `BG-V08` | Store in `RESTORE_FENCED` or `QUARANTINED` / target covered by `ForgetFence` | `STALE_FENCE` (`BREAK_GLASS_BLOCKED_BY_RESTORE_FENCE`, `BREAK_GLASS_BLOCKED_BY_QUARANTINE`) / `FORGOTTEN_TOMBSTONE` (`BREAK_GLASS_FORGET_FENCE_DENIED`) |
| `BG-V09` / `BG-V10` | Mismatched tenant, stale epoch, or uncertain HWM / missing mandatory obligation | `SCOPE_DENIED` (`BREAK_GLASS_TENANT_MISMATCH`) / `GRANT_INVALID` (`BREAK_GLASS_EPOCH_STALE`, `BREAK_GLASS_MISSING_OBLIGATION`) / `GRANT_REVOCATION_UNAVAILABLE` (`BREAK_GLASS_AUTHORITY_UNCERTAIN`) |
| `BG-V11`–`BG-V14` | Post-sign field tampering, cross-tenant or cross-resource transplant, or 1-to-1 approver binding violation | `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`) |
| `BG-V15`–`BG-V17` | Post-sign attestation metadata tampering (`signed_at_secs`, `role_claim_ref`, or `algorithm_version`) | `SIGNATURE_INVALID` (`BREAK_GLASS_APPROVER_UNVERIFIED`) |
| `BG-V18` | Any Step 1–9 precondition (`RESTORE_FENCED`/`QUARANTINED`, `ForgetFence`, Authority/HWM, `PermissionEpoch`, mid-window revocation/approver cascade, or TTL) drifts before final commit/external-disclosure CAS | `CAS_CONFLICT_ABORT` (or the drifting Step 1–9 `#3116` code: `STALE_FENCE` / `FORGOTTEN_TOMBSTONE` / `GRANT_REVOCATION_UNAVAILABLE` / `GRANT_INVALID`, preserving its domain-local `BREAK_GLASS_*` `reason_code`); atomic comparison fails with zero protected mutation/disclosure and no nonce consumption |

## 6. LIFO Rollback & Non-Goals

- **LIFO Rollback:** Pure-architecture documentation delta limited to the 3 trilingual contract files under `09-security-governance` / `docs/{en,zh-CN}/09-security-governance` plus the 3 Work Item files under `14-ai-development/work-items/AID-2027-162/` (6 files total); reverting restores prior state without affecting implementation or critical paths.
- **Non-Goals:** Does NOT modify Rust crates (`crates/**`), `scope-and-revocation-policy.md` §15, `principal-actor-and-authorization-contract.md`, or `09-security-governance/README.md` (mounting/synchronization into those three existing documents is explicitly split into a downstream PR after `#3259` merges), `partial-scope-projection-addendum.md` (`#3123` split), or `14-ai-development/work-items/INDEX.md`.
