---
document_metadata:
  domain: security-governance
  role: normative-standard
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
        - "Issue #3247: Break-Glass emergency authorization cross-layer contract and source-vs-spec gap register"
        - "Owner #1128 Option B (convergence path 3) and #1191 Option C boundary preservation"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract closing #3247 only; Phase 1 Rust implementation conformance remains a separate follow-up."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: "Establishes the Break-Glass emergency authorization contract (#3247)."
      effective_date: "2026-12-09"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Break-Glass emergency authorization cross-layer contract and source-vs-spec deviation register"
    canonical_scope_id: "security-governance/break-glass-emergency-authorization"
    canonical_scope_keywords:
      - break-glass
      - emergency-authorization
      - permission-epoch
      - anti-replay
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/break-glass-emergency-authorization-contract.md"
---
- Source revision: fde1138028dad5660bce0f730ed7b40401dcfabb
- Source: [canonical source](../../../09-security-governance/break-glass-emergency-authorization-contract.md)

# Break-Glass Emergency Authorization Contract

- **Lead Owner:** Owner I (Security & Governance); **Co-sign:** Owner B (Domain Model)
- **Closes:** Issue #3247 — Break-Glass emergency authorization cross-layer contract and source-vs-spec gap register.
- **Baseline:** `release/2026-12-10`
- **Boundary:** Normative architecture contract only. Runtime implementation and conformance remain separate follow-up work.

## 1. Authority and scope

This document defines the canonical Break-Glass signing payload, attestation, and fail-closed verification contract. It elaborates and preserves all seven mandatory Break-Glass conditions in [Scope and Revocation Policy §15](../../../09-security-governance/scope-and-revocation-policy.md#15-capability-propagation-and-break-glass-boundary) without weakening any existing requirement, and does not change the authority of other security contracts. The measured implementation gaps BG-GAP-01..03 remain open; this document does not claim runtime conformance.

A Break-Glass grant is a short-lived, explicit, single-operation human/admin authorization. It MUST NOT be treated as superuser access, a routine automation credential, a delegation grant, or an exemption from fail-closed checks.

## 2. Required grant fields

| Field | Normative requirement |
|---|---|
| `schema_version` | Fixed value `BreakGlassGrantSigningPayloadV1`. |
| `grant_ref`, `tenant_id`, `policy_domain` | Stable grant identity and exact tenant/domain binding. |
| `principal`, `operation`, `resource`, `audience` | Exact authenticated caller, one operation, one target and one service audience. |
| `scope_set` | Explicit, validated ownership/applicability scopes; never inferred or widened. |
| `permission_epoch`, `revocation_handle` | Issuance epoch and authoritative revocation identity/high-water-mark binding. |
| `nonce` | At least 128 bits of entropy; unique to tenant, domain, grant, operation and resource. |
| `reason` | Valid reason code plus at least 16 non-whitespace explanation characters. |
| `approvers` | At least two distinct human PrincipalRefs, none equal to the requesting principal. |
| `approver_attestations` | Exactly one valid, independently verifiable attestation for each approver. |
| `issued_at_secs`, `expires_at_secs` | `issued_at_secs` is the recorded Break-Glass activation timestamp; positive validity interval no longer than 900 seconds (15 minutes) measured from recorded activation. |
| `obligations` | Non-empty and includes `Audit`, `NotifySecurity`, `Review`, and `RevokeAfterUse`. |

## 3. Canonical signing payload

`BreakGlassGrantSigningPayloadV1` contains every authorization-boundary field listed above except `approver_attestations`. It MUST reject missing required fields and unknown/extra fields.

Before serialization, reject any repeated complete canonical object in an array (including objects that become equal after RFC 8785 JCS canonicalization); do not silently deduplicate. Sort each array by its complete composite key:

1. **`approvers`:** `(issuer_id, security_domain, principal_id)` ascending, comparing each exact wire value as unsigned UTF-8 bytes; break ties with the complete `PrincipalRef` object's RFC 8785 JCS UTF-8 bytes in unsigned lexicographic order.
2. **`scope_set`:** the canonical Owner B Scope identity tuple `(scope_id, scope_kind, namespace_key)` defined in [Scope and Permission Model](../../../02-domain-model/scope-and-permission-model.md) ascending, comparing each exact wire value as unsigned UTF-8 bytes; reject any repeated `(scope_id, scope_kind, namespace_key)` identity tuple before serialization even if non-identity metadata differs.
3. **`obligations`:** the complete canonical RFC 8785 JCS UTF-8 bytes of each obligation entry (whether a canonical obligation token such as `"Audit"`, `"NotifySecurity"`, `"Review"`, `"RevokeAfterUse"`, or a structured obligation object) ascending in unsigned lexicographic byte order.

All byte comparisons are locale-independent, case-sensitive, perform no Unicode normalization, and place a shorter equal-prefix byte string first. The complete composite key MUST be injective: if two entries compare equal on the full key, reject the array and fail closed. No implementation-defined map, set, locale, insertion order or duplicate collapse is permitted.

Serialize the complete payload with RFC 8785 JCS to UTF-8. Define the grant domain string as the exact ASCII bytes `aimba.break_glass.grant.v1` (excluding the NUL octet), separated from the JCS UTF-8 payload by exactly one NUL octet (`0x00`, one byte, never the four-character escape text `\x00`):

`canonical_grant_digest = SHA-256(ASCII("aimba.break_glass.grant.v1") || 0x00 || JCS_UTF8(payload))`.

Each approver separately signs an `ApproverAttestationSigningPayloadV1` containing exactly `schema_version` (fixed value `"ApproverAttestationSigningPayloadV1"`), `canonical_grant_digest`, `approver_id` (the exact canonical `PrincipalRef` `(issuer_id, security_domain, principal_id)` matching one distinct entry in `approvers` within the same `(tenant_id, policy_domain)`), `approver_key_id`, `algorithm_version`, `role_claim_ref`, and `signed_at_secs`. Define the attestation domain string as the exact ASCII bytes `aimba.break_glass.attestation.v1` (excluding the NUL octet), separated from the JCS UTF-8 attestation payload by exactly one NUL octet (`0x00`, one byte, never `\x00`):

`attestation_digest = SHA-256(ASCII("aimba.break_glass.attestation.v1") || 0x00 || JCS_UTF8(attestation_payload))`.

**Signing input and envelope relationship:** This Break-Glass attestation profile is a dedicated domain-separated signing profile distinct from the generic `AIMBA-SIGNED-PAYLOAD` protected-request envelope in [Principal, Actor, and Authorization Contract](../../../09-security-governance/principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope) (the attestation payload already binds `approver_key_id`, `algorithm_version`, `role_claim_ref`, and `signed_at_secs`, and domain separation is bound by `aimba.break_glass.attestation.v1 || 0x00`). The approver's signature MUST be computed directly over the exact raw 32-byte `attestation_digest` using the registered canonical signature-output encoding for `algorithm_version` (the attestation signature is excluded from its own payload; generic `AIMBA-SIGNED-PAYLOAD` wrapping MUST NOT be substituted or double-wrapped). The verifier MUST independently recompute `canonical_grant_digest` from the grant payload, verify byte-for-byte equality with `attestation_payload.canonical_grant_digest`, independently recompute the 32-byte `attestation_digest`, validate `approver_key_id`/`algorithm_version` and canonical signature encoding against registered key policy, and verify the raw signature directly against the 32-byte `attestation_digest`.

The verifier MUST enforce a strict one-to-one mapping between `approvers` and `approver_attestations` by exact canonical `PrincipalRef` equality (`approver_id == (issuer_id, security_domain, principal_id)`) within the same `(tenant_id, policy_domain)`, verify each key belongs to that exact approver and tenant/domain, and reject duplicates, missing/unlisted attestations, revoked keys, metadata substitution, or invalid signatures.

## 4. Fail-closed validation order

Every protected operation MUST perform all checks in this single authoritative order as inputs to the atomic commit/disclosure decision. The first failure denies the operation:

1. **System state:** `RESTORE_FENCED` or `QUARANTINED` blocks immediately.
2. **ForgetFence:** an active Owner D fence on the target or its lineage (or unavailable/uncertain ForgetFence state) blocks immediately before any epoch or grant evaluation.
3. **Authority continuity:** policy authority and continuous `PermissionEpoch` high-water mark MUST be available and certain.
4. **Revocation and epoch validity:** grant, issuer/key, `PermissionEpoch`, every approver's active role, and every approver's registered signing key MUST remain non-revoked and valid at the current authoritative high-water mark.
5. **Tenant/domain:** grant tenant and policy domain MUST exactly match the authenticated context.
6. **Lifetime:** `issued_at_secs <= now < expires_at_secs`; duration measured from recorded activation (`issued_at_secs`) MUST be positive and at most 900 seconds (15 minutes), bounded by the earliest applicable credential, policy, session, or scope expiry; clock skew MUST satisfy policy.
7. **Reason, obligations, and auditability:** reason format and all four mandatory obligations MUST be present, and durable audit-record persistence for activation, use, expiry, and termination MUST be available (unavailable or uncertain audit persistence fails closed).
8. **Approvers and attestations:** quorum, active-human role binding, registered-key ownership, `canonical_grant_digest`, and every `attestation_digest` cryptographic signature MUST verify one-to-one (following Step 4 revocation checks).
9. **Exact binding:** principal, operation, resource, audience and scope MUST match exactly; delegation and routine automation are forbidden.
10. **Single use and durable audit commit:** For protected state commits sharing an atomic transaction boundary, nonce consumption, durable persistence of the mandatory activation/use audit record, and the protected commit MUST execute as one atomic conditional transaction (if durable audit persistence or the transaction aborts, neither the protected mutation nor nonce consumption commits). For non-transactional or external disclosure boundaries, durable activation/use audit persistence and durable nonce consumption MUST complete before crossing the disclosure boundary: if durable audit persistence fails before nonce consumption, abort fail-closed without consuming the nonce or disclosing; once the nonce is durably marked consumed/in-flight, it MUST NOT be rolled back or reused on downstream failure or crash (a new grant and fresh nonce are required). Duplicate or uncertain nonce or audit-commit state always denies fail-closed, and grant expiry and termination MUST likewise emit durable audit records per [Scope and Revocation Policy §15](../../../09-security-governance/scope-and-revocation-policy.md#15-capability-propagation-and-break-glass-boundary).

All unavailable, malformed, stale, ambiguous or indeterminate security evidence MUST fail closed. An earlier ALLOW, cache entry or local snapshot cannot substitute for current authority.

## 5. Revocation and decision precedence

A grant expires automatically at the earliest of its 900-second ceiling from recorded activation (`issued_at_secs`), declared `expires_at_secs`, credential expiry, policy expiry, session expiry, or scope expiry, and MUST emit durable expiry or termination audit records per [Scope and Revocation Policy §15](../../../09-security-governance/scope-and-revocation-policy.md#15-capability-propagation-and-break-glass-boundary). Revocation of the grant, its issuer/key, the permission epoch, or any approver's active role or registered signing key immediately invalidates the grant. `RevokeAfterUse` is mandatory.

Decision precedence strictly matches §4: restore/quarantine fence (Step 1) → ForgetFence (Step 2) → authority continuity and grant/issuer/approver-role/approver-key revocation & epoch validity (Steps 3–4) → tenant/domain, lifetime, reason/obligations/auditability, approver attestations, and exact binding (Steps 5–9) → atomic nonce consumption and durable audit commit (Step 10). No later positive condition overrides an earlier denial.

## 6. Negative fail-closed vectors

| Case | Expected result |
|---|---|
| Missing/extra payload field, changed signed field, attestation domain-separator mismatch, duplicate JCS object, or non-canonical array order | Deny; `SIGNATURE_INVALID`. |
| Audit sink unavailable preflight, or durable audit-record persistence fails before nonce consumption / inside an atomic commit | Deny/abort protected execution fail-closed without executing protected action (atomic abort leaves nonce unconsumed; once durably consumed before disclosure, nonce is never reused). |
| Duplicate approver, missing/unlisted attestation, or key belonging to another approver | Deny; `BREAK_GLASS_APPROVER_UNVERIFIED`. |
| Missing mandatory obligation or invalid reason | Deny; `GRANT_INVALID`. |
| Expired grant, stale epoch, revoked issuer/key or revoked approver role | Deny; no protected operation. |
| Tenant, domain, resource, audience or scope mismatch | Deny; `SCOPE_DENIED`. |
| Restore/quarantine or ForgetFence active | Deny before grant execution. |
| Replayed nonce or uncertain replay state | Deny; `IDEMPOTENCY_CONFLICT` or `GRANT_REVOCATION_UNAVAILABLE`. |
| Attempted delegation, downstream delegation validation or routine automation | Deny; `GRANT_INVALID`. |

Cross-module error-code registration remains governed by Issue #3116; this contract does not create a second error-code registry.

## 7. Rollback and non-goals

This is a documentation-only, atomic LIFO change. Reverting it restores the prior Break-Glass documentation state without modifying implementation or critical-path code. It does not implement Rust runtime behavior, alter Forget/Restore policy, or claim timing-side-channel resistance.
