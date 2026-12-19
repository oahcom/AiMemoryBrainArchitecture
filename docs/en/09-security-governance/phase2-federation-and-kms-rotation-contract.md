---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
        - "AID-2027-150; zero-collision addendum for SEC13-02 (#3382) and SEC13-06 (#3385); no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Records the Pure-Arch candidate addendum contract only; implementation, remote CI, and Owner approval are not established."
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
    canonical_status: Non-Canonical
    canonical_scope: "Standalone Phase-2 external federation and automated KMS key rotation addendum for DG-OPEN-03 (#3382)."
    canonical_scope_id: "security-governance/phase2-federation-and-kms-rotation-contract"
    canonical_scope_keywords:
      - federation
      - kms
      - key-rotation
      - dg-open-03
      - phase-2
      - non-transitive-trust
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-federation-and-kms-rotation-contract.md"
---
# Phase-2 External Federation and Automated KMS Key Rotation Contract

- Source: [Normative source specification](../../../09-security-governance/phase2-federation-and-kms-rotation-contract.md)
- Source revision: 3585283076a5547cc9e681dda1294f551c896108

> **Scope & Isolation Notice**: This document is a standalone **Phase-2 Extension (Zero Phase-1 Backflow)** addendum closing `DG-OPEN-03` (`09-security-governance/README.md`) for Issue `#3382` (SEC13-02). It is strictly orthogonal to `#3333` (SEC12-05) and `#3243`, introduces zero `crates/**` or CI edits, and preserves the 24 canonical invariants (`I-01`–`I-24`) without adding a 25th invariant.

## 1. Authoritative Baseline and Gap Closure

- **Baseline Anchors**: `09-security-governance/security-and-identity-overview.md`, `09-security-governance/principal-actor-and-authorization-contract.md`, and `09-security-governance/README.md` (`DG-OPEN-03`: External federation and key rotation, Phase-2 Candidate).
- **Primary External References**:
  - Workload Federation & Token Exchange: SPIFFE Federation Spec, RFC 8693 (OAuth 2.0 Token Exchange), IETF `draft-mw-spice-actor-chain`.
  - OIDC Collision & Confused-Deputy Prevention: OpenID Connect Core 1.0, RFC 9700, Google Cloud Workload Identity Federation Best Practices.
  - Key Lifecycle & Automated Rotation: NIST SP 800-57 Part 1 Rev. 5, AWS KMS Automatic Rotation, HashiCorp Vault Transit API.

## 2. Phase-2 External Federation Trust Anchor and Non-Transitive Mapping (`P2-FED-01..06`)

1. **`P2-FED-01` (Zero Phase-1 Backflow & Default-Off)**: When `federation_enabled = false` (Phase-1 default), the runtime MUST unconditionally reject all external `iss` credentials with zero outbound network dependencies.
2. **`P2-FED-02` (Pinned Trust Anchor Registry)**: Enabled federation MUST resolve external issuers exclusively against `FederatedTrustAnchorRegistry`, pinning `trust_domain_id`, `canonical_iss`, `bundle_endpoint_uri`, `allowed_algorithms`, `max_bundle_staleness_sec <= 3600`, and `tenant_scope_binding`.
3. **`P2-FED-03` (Collision-Resistant Composite Principal ID)**: Federated identities MUST map to `fed::<trust_domain_id>::<sha256(canonical_iss)>::<sub_opaque>`, which is disjoint from the Phase-1 `local::...` namespace. Direct mapping of bare `sub` or `email` claims MUST NOT be permitted.
4. **`P2-FED-04` (Audience Pinning)**: Every incoming federated token MUST pass exact `aud` pinning against the target service identifier; wildcard or cross-tenant `aud` acceptance is prohibited.
5. **`P2-FED-05` (Non-Transitive Trust & Boundary STS Re-Issuance)**: Federation trust is non-transitive (`max_federation_hops = 1` by default). Boundary STS MUST exchange external credentials for short-lived internal tokens (`ttl <= 900s`) and MUST NOT blindly trust nested external `act` delegation chains.
6. **`P2-FED-06` (Per-Domain Fault Isolation)**: A stale, unreachable, or revoked Trust Anchor bundle MUST fail closed solely for that `trust_domain_id` and MUST NOT degrade or block Phase-1 `local::...` principals.

## 3. Automated KMS Key Rotation State Machine (`P2-KMS-01..06`)

| State | Allowed Operations | Allowed Transitions |
|---|---|---|
| `Pre-Active` | Provisioned, non-signing, non-encrypting | `Active`, `Emergency-Revoked` |
| `Active` | Sign, encrypt, verify, decrypt | `Decrypt-Only Grace`, `Emergency-Revoked` |
| `Decrypt-Only Grace` | Verify and decrypt existing ciphertexts only | `Retired`, `Emergency-Revoked` |
| `Retired` | Disabled; metadata retained for audit lineage | None (terminal) |
| `Emergency-Revoked` | All sign/encrypt/verify/decrypt immediately blocked | None (terminal) |

1. **`P2-KMS-01` (Single-Active Key Invariant)**: Within any `key_family`, at most one key version MAY be `Active` at any instant.
2. **`P2-KMS-02` (Monotonic Cutover)**: Transitioning a new key version to `Active` MUST atomically advance `min_sign_or_encrypt_version`, eliminating dual-active signing windows and downgrade replay.
3. **`P2-KMS-03` (Grace Write Prohibition)**: Keys in `Decrypt-Only Grace` MUST NOT issue new signatures or encrypt new payloads.
4. **`P2-KMS-04` (Emergency Revocation Override)**: `Emergency-Revoked` MUST bypass remaining TTL and grace windows and atomically increment the monotonic `revocation_epoch`.
5. **`P2-KMS-05` (Partition Fail-Closed)**: Any node whose control-plane revocation sync age exceeds `max_revocation_staleness_sec <= 30` MUST fail closed on cryptographic operations for affected key families.
6. **`P2-KMS-06` (Auditability)**: Every state transition MUST emit an immutable governance audit record binding `key_family`, `key_version`, `revocation_epoch`, and `actor_principal`.

## 4. Falsifiable Red-Team Security Acceptance Gates (`RT-SEC13-01..08`)

| Gate ID | Verification Target | Expected Fail-Closed Outcome |
|---|---|---|
| `RT-SEC13-01` | Phase-1 isolation (`federation_enabled = false`) | 100% external `iss` rejected; 0 outbound calls |
| `RT-SEC13-02` | Confused deputy / `aud` drift | Mismatched `aud` token rejected before STS exchange |
| `RT-SEC13-03` | Cross-IdP `sub` collision | Distinct `fed::...` IDs; 0 collision with `local::...` |
| `RT-SEC13-04` | Multi-hop transitive `act` amplification | Nested external `act` chain rejected at `max_federation_hops = 1` |
| `RT-SEC13-05` | Rotation window stale-key write | `Decrypt-Only Grace` originator write/sign rejected |
| `RT-SEC13-06` | Post-grace decryption attempt | `Retired` key decryption blocked |
| `RT-SEC13-07` | Emergency revocation network partition (`> 30s`) | Partitioned node fails closed on `max_revocation_staleness_sec` breach |
| `RT-SEC13-08` | Single Trust Bundle staleness (`> 3600s`) | Affected `trust_domain_id` fails closed; Phase-1 local auth unaffected |
