---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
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
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md"
---

- Source: [09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md](../../../09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md)
- Source revision: 69275c9288942c05e41823ed9c21e96354e13519

# Producer Identity, Environment Isolation & Non-Authoritative `AcceptedReceipt` Security Contract (`SEC18-01`)

- **Tracking Issue**: `#3554` (`SEC18-01`, closes `INT-P1-03` & `INT-P1-04`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing producer binding, environment isolation, and receipt authority gaps in `09-security-governance/principal-actor-and-authorization-contract.md` and `09-security-governance/scope-and-revocation-policy.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Orthogonal to `SEC16-02` (`#3485` anti-replay nonce/clock-skew) and `SEC15-02` (`#3447` delegation attenuation lattice).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-sign `Owner C`, `Owner E`, `Owner H`, `Owner G`, `Owner B`.

## 1. `AttestedProducerIdentityBinding` (`INT-P1-03`)

- **Fields**:
  - `attested_producer_id`: single-SAN SPIFFE URI extracted strictly from **Owner H** transport mTLS/DPoP handshake (never trusted from request payload).
  - `proof_mechanism ∈ {MTLS_X509_SVID, DPOP_BOUND_TOKEN, ATTESTED_LOCAL_IPC_PEER}`, `credential_thumbprint` (SHA-256), `attested_tenant_id`, `attested_project_id`, `attested_actor_ref`, `effective_scope_digest`, `binding_verified_at_ms`, `producer_cert_max_ttl_secs [TO_VALIDATE]` (`I-22`).
  - `payload_claim_verification ∈ {EXACT_MATCH, MISMATCH_REJECTED, UNVERIFIABLE_REJECTED}`: any discrepancy between transport attestation and payload claims MUST fail closed with zero silent overwrite (mitigating confused-deputy SSRF classes such as `CVE-2026-15583`).
- **Fail-Closed Error Codes**: `ERR_PRODUCER_ATTESTATION_MISSING`, `ERR_PRODUCER_MULTI_SAN_AMBIGUOUS`, `ERR_PRODUCER_CLAIM_MISMATCH`, `ERR_PRODUCER_CERT_TTL_EXCEEDED`, `ERR_PRODUCER_PROOF_STALE_HOP`.

## 2. `EnvironmentIsolationBinding` (`INT-P1-04`)

- **Fields**:
  - `attested_environment ∈ {PROD, STAGING, DEV, SANDBOX}` derived strictly from SPIFFE `trust_domain` + RFC 8707 `target_audience`.
  - `cross_env_policy ∈ {STRICT_DENY_ALL, EXPLICIT_SANDBOX_MIRROR}`, `trust_bundle_max_cache_secs [TO_VALIDATE]` (`I-22`).
- **Fail-Closed Error Codes**: `ERR_ENV_TRUST_DOMAIN_MISMATCH`, `ERR_ENV_AUDIENCE_MISMATCH`, `ERR_ENV_CLAIM_MISMATCH`, `ERR_ENV_CROSS_BOUNDARY_FORBIDDEN`, `ERR_ENV_TRUST_BUNDLE_STALE`.

## 3. `NonAuthoritativeAcceptedReceipt` (`INT-P1-04`)

- **Fields**: `receipt_id`, `event_id`, `bound_tenant_id`, `bound_environment`, `bound_producer_id`, `authority_class: CONST NON_AUTHORITATIVE_STATUS_HANDLE` (normatively locked; strictly forbidden as standing authorization), `retention_expires_at_ms` (bounded by `receipt_max_retention_secs [TO_VALIDATE]`), `issued_revocation_epoch` (invalidated immediately on principal/scope revocation), `receipt_state ∈ {ACCEPTED_PENDING_MATERIALIZATION, MATERIALIZED, EXPIRED, REVOKED_INVALIDATED}`, and `receipt_integrity_mac`.
- **Fail-Closed Error Codes**: `ERR_RECEIPT_NOT_STANDING_PERMISSION`, `ERR_RECEIPT_INVALIDATED_BY_REVOCATION`, `ERR_RECEIPT_RETENTION_EXPIRED`, `ERR_RECEIPT_SCOPE_OR_ENV_MISMATCH`, `ERR_RECEIPT_MAC_INVALID`.

## 4. Falsifiable Red-Team Verification Gates (`GATE-SEC18-01-01..06`)

- `GATE-SEC18-01-01`: Multi-SAN certificates or missing transport attestation return `ERR_PRODUCER_MULTI_SAN_AMBIGUOUS` / `ERR_PRODUCER_ATTESTATION_MISSING`.
- `GATE-SEC18-01-02`: Transport `attested_tenant_id` mismatching payload claims returns `ERR_PRODUCER_CLAIM_MISMATCH` with zero silent overwrite.
- `GATE-SEC18-01-03`: Presenting a `STAGING` trust domain or mismatched RFC 8707 `resource`/`audience` to `PROD` returns `ERR_ENV_TRUST_DOMAIN_MISMATCH` / `ERR_ENV_AUDIENCE_MISMATCH`.
- `GATE-SEC18-01-04`: Submitting a valid `AcceptedReceipt` as an authorization credential to read, replay, or re-write endpoints returns `ERR_RECEIPT_NOT_STANDING_PERMISSION`.
- `GATE-SEC18-01-05`: Using a prior-epoch `AcceptedReceipt` after `revocation_epoch` advances returns `ERR_RECEIPT_INVALIDATED_BY_REVOCATION`.
- `GATE-SEC18-01-06`: 100% EN/zh-CN mirror parity (`I-23`/`I-24`) with all uncalibrated thresholds marked `[TO_VALIDATE]` (`I-22`).

## 5. Primary Normative References

- [SPIFFE X.509-SVID Standard](https://github.com/spiffe/spiffe/blob/main/standards/X509-SVID.md)
- [RFC 8705 — OAuth 2.0 Mutual-TLS Client Authentication](https://www.rfc-editor.org/info/rfc8705)
- [RFC 9449 — OAuth 2.0 DPoP](https://datatracker.ietf.org/doc/html/rfc9449)
- [RFC 8707 — Resource Indicators for OAuth 2.0](https://www.rfc-editor.org/info/rfc8707/)
- [NVD — CVE-2026-15583](https://nvd.nist.gov/vuln/detail/CVE-2026-15583)
