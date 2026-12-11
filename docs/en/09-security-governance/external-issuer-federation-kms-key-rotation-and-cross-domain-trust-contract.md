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
    source: "09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md"
---

- Source: [09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md](../../../09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md)
- Source revision: 8ce5bbb5237658e9d37ece9f3780270a5e2e5e18

# Phase-2 External Issuer Federation, Cross-Domain Non-Transitive Trust & KMS Key Rotation Contract (`SEC18-02`)

- **Tracking Issue**: `#3555` (`SEC18-02`, closes `DG-OPEN-03`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing Phase-2 external issuer federation and key rotation `CANDIDATE` gaps in `09-security-governance/README.md`, `09-security-governance/principal-actor-and-authorization-contract.md`, and `09-security-governance/security-and-identity-overview.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Orthogonal to PR `#3483` (Phase-1 static signing-key registry) and `SEC15-01` (`#3446` data-plane DEK cryptographic erasure).
- **Invariants**: `I-13`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-sign `Owner H`, `Owner B`, `Owner A`, `Owner D`.

## 1. `ExternalIssuerFederationAdmissionContract`

- **Tenant-Issuer Binding**: Hard-bound tuple `(tenant_id, canonical_issuer_uri, expected_audiences)` with `require_explicit_typ_header: true` and explicit tenant-claim matching (mitigating multi-tenant cache confusion such as `CVE-2023-6236`).
- **Algorithm & Header Allowlist**: `allowed_algorithms ∈ {EDDSA_ED25519, ES256, ES384, PS256}`. Strictly forbids `none`, `HS*`, and inline `jwk`/`jku`/`x5u`/`x5c` headers (mitigating `CVE-2026-48526` and `CVE-2018-0114`).
- **Endpoint Policy**: `allow_http_redirects: false`, `deny_private_and_link_local_cidrs: true`, `fetch_timeout_ms [TO_VALIDATE]`, `max_response_bytes [TO_VALIDATE]`, `max_token_ttl_s [TO_VALIDATE]`, `max_clock_skew_s [TO_VALIDATE]`.
- **Fail-Closed Error Codes**: `ERR_FED_ISSUER_UNREGISTERED`, `ERR_FED_TENANT_CLAIM_MISMATCH`, `ERR_FED_DISALLOWED_ALG_OR_HEADER`, `ERR_FED_ENDPOINT_SSRF_OR_REDIRECT`, `ERR_FED_PHASE2_DISABLED`.

## 2. `CrossDomainTrustAnchorContract`

- **Non-Transitivity Lock**: `transitivity_mode: CONST STRICT_NON_TRANSITIVE`, `max_federation_hops: CONST 1` (forbids `A -> B -> C` transitive federation).
- **Constraints**: `subject_namespace_constraints`, `bound_tenant_ids`, `review_expiry_utc` bounded by `max_review_period_days [TO_VALIDATE]` (expired anchors auto-quarantine).
- **Fail-Closed Error Codes**: `ERR_XDOM_TRANSITIVE_TRUST_FORBIDDEN`, `ERR_XDOM_NAMESPACE_VIOLATION`, `ERR_XDOM_TENANT_NOT_BOUND`, `ERR_XDOM_ANCHOR_EXPIRED_OR_QUARANTINED`.

## 3. `TrustBundleKeyRotationAndEmergencyRevocationContract`

- **Monotonic Epoch**: Strictly monotonic `bundle_epoch` (rollback rejected).
- **Key Lifecycle States**: `PRE_ACTIVE_STAGED | ACTIVE_SIGNING | VERIFY_ONLY_OVERLAP | RETIRED_REJECT | COMPROMISED_REVOKED` (distinguishing NIST SP 800-57 Originator vs. Recipient Usage Periods).
- **Cache & Amplification Defense**: `min_refresh_interval_s [TO_VALIDATE]`, `unknown_kid_negative_cache_ttl_s [TO_VALIDATE]` (mitigating `CVE-2026-101917` JWKS amplification), `max_stale_grace_s [TO_VALIDATE]`, `rotation_overlap_min_s [TO_VALIDATE]`.
- **`IssuerRevocationTombstone`**: Signed tombstone overriding all local JWKS/Trust Bundle TTLs immediately (`propagation_sla_s [TO_VALIDATE]`).
- **Fail-Closed Error Codes**: `ERR_KEY_UNKNOWN_OR_MISSING_KID`, `ERR_KEY_LIFECYCLE_REJECTED`, `ERR_BUNDLE_EPOCH_ROLLBACK_DETECTED`, `ERR_BUNDLE_STALE_GRACE_EXCEEDED`, `ERR_ISSUER_TOMBSTONE_ACTIVE`.

## 4. Falsifiable Red-Team Verification Gates (`GATE-SEC18-02-01..06`)

- `GATE-SEC18-02-01`: JWTs with `alg: none`, `alg: HS256`, or inline `jwk`/`jku`/`x5u` return `ERR_FED_DISALLOWED_ALG_OR_HEADER`.
- `GATE-SEC18-02-02`: Tenant A issuer tokens presented against unbound Tenant B or transitive hops return `ERR_FED_TENANT_CLAIM_MISMATCH` / `ERR_XDOM_TRANSITIVE_TRUST_FORBIDDEN`.
- `GATE-SEC18-02-03`: JWKS 302 redirects to private/IMDS addresses return `ERR_FED_ENDPOINT_SSRF_OR_REDIRECT`.
- `GATE-SEC18-02-04`: Random unknown `kid` floods hit `unknown_kid_negative_cache_ttl_s` and return `ERR_KEY_UNKNOWN_OR_MISSING_KID` without upstream JWKS amplification.
- `GATE-SEC18-02-05`: Lower `bundle_epoch` or tombstoned keys return `ERR_BUNDLE_EPOCH_ROLLBACK_DETECTED` and `ERR_ISSUER_TOMBSTONE_ACTIVE`.
- `GATE-SEC18-02-06`: 100% EN/zh-CN mirror parity (`I-23`/`I-24`) with all uncalibrated parameters marked `[TO_VALIDATE]` (`I-22`).

## 5. Primary Normative References

- [RFC 8725 — JSON Web Token Best Current Practices](https://www.rfc-editor.org/info/rfc8725/)
- [RFC 7517 — JSON Web Key (JWK)](https://www.rfc-editor.org/info/rfc7517/)
- [NIST SP 800-57 Part 1 Rev. 5 — Key Management](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)
- [OpenID Federation 1.0](https://openid.net/specs/openid-federation-1_0.html)
- [SPIFFE Federation Standard](https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE_Federation.md)
- [NVD — CVE-2026-101917](https://nvd.nist.gov/vuln/detail/CVE-2026-101917)
