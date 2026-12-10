---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner A/D/H (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-466/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3769 pinned to root blob 616a7e7c14c0150a270227d7e2494635c3a403b8; Owner adjudication and runtime verification pending."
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
    canonical_status: Candidate
    canonical_scope: "phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract"
    canonical_scope_id: "security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract"
    canonical_scope_keywords:
      - "sec20-02"
      - "trusted-key"
      - "algorithm-allowlist"
      - "fail-closed-verifier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
---

# Phase 1 TrustedKey Immutable Lifecycle, Algorithm Allowlist, and Fail-Closed Verifier Contract

- Source: [Normative source specification](../../../09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md)
- Source revision: 616a7e7c14c0150a270227d7e2494635c3a403b8
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner A/D/H (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3769` (`SEC20-02`); invariants `I-13`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/threat-model-and-adversarial-test-plan.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `SEC20-02` normative gaps for Issue `#3769` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-13`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate SEC12-05 (KeyDestructionReceipt cryptographic erasure) or SEC20-06 (JCS UTF-16 canonicalization). Focuses exclusively on Phase 1 `TrustedKey` composite-key immutability, strict asymmetric algorithm allowlist, lifecycle separation between `LIVE_CREDENTIAL` and `HISTORICAL_AUDIT`, and `UNKNOWN -> FAIL_CLOSED_DENY` verifier semantics.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/threat-model-and-adversarial-test-plan.md` (L25, L40 `TM-04`, L46–60 Phase 1 `TrustedKey` structure, L75–77 `ADV-05..07` `NOT RUN`, L90 `OPEN` blocking `MO-2`).
- Existing docs outline basic `TrustedKey` fields only, lacking standalone contracts for immutable `(key_id, key_version)` + algorithm allowlist, lifecycle separation (`LIVE_CREDENTIAL` vs `HISTORICAL_AUDIT`), and mandatory `UNKNOWN -> FAIL_CLOSED_DENY` (`DENY_VERIFIER_UNKNOWN`).

## 2. Production Failure Modes Prevented

1. **FM-01 (Algorithm confusion / `alg: none` / weak hash bypass)**: Verifier accepts `alg: none`, SHA-1, or symmetric `HS*` tokens on asymmetric verification paths (cf. RFC 8725, GHSA-c7hr-j4mj-j2w6).
2. **FM-02 (Revoked key accepted prior to `not_after`)**: Verifier checks expiration timestamp without enforcing irreversible `REVOKED` terminal state (violates `I-13`).
3. **FM-03 (In-place public-key overwrite on `(key_id, key_version)`)**: Reusing or mutating key material breaks audit attribution and enables key substitution.
4. **FM-04 (Verifier fail-open on unknown/malformed inputs)**: Unknown `key_id`, malformed signatures, or unreachable revocation metadata degrade to permissive booleans instead of `DENY_VERIFIER_UNKNOWN`.

## 3. Normative Field-Level Contracts

### 3.1 `Phase1TrustedKeyRecordV1`

Composite primary key `(key_id, key_version)` MUST be globally immutable; overwriting public-key material or algorithm parameters in place MUST NOT occur.

`algorithm_allowlist` MUST be strictly restricted to `{Ed25519, ECDSA-P256-SHA256}`; `none`, MD5, SHA-1, `RSA-PKCS1v15-SHA1`, and all symmetric `HS*` algorithms on asymmetric verification paths MUST be explicitly rejected (cf. RFC 8725 and CVE-2022-21449).

### 3.2 `TrustedKeyLifecycleTransitionContractV1`

Lawful lifecycle transitions MUST follow `ACTIVE -> GRACE -> RETIRED | REVOKED`; terminal `REVOKED` MUST be irreversible and MUST unconditionally override any future `not_after` timestamp.

Verification purposes MUST be explicitly separated: `LIVE_CREDENTIAL` (MUST accept only `ACTIVE` and bounded `GRACE` window; MUST reject `RETIRED`/`REVOKED`) vs `HISTORICAL_AUDIT` (MAY verify audit evidence with `RETIRED` keys within valid historical windows while strictly honoring revocation timelines). Default `GRACE` duration and clock-skew tolerance ceilings MUST be marked `[TO_VALIDATE]` (`I-22`).

### 3.3 `FailClosedVerifierOutcomeContractV1`

Any missing key, algorithm mismatch, malformed signature encoding, out-of-bounds time window, or unreachable revocation source MUST map to `UNKNOWN -> FAIL_CLOSED_DENY` (P0 canonical error code `DENY_VERIFIER_UNKNOWN`).

Silent degradation, verification bypass, or returning ambiguous booleans MUST NOT occur.

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `DENY_VERIFIER_UNKNOWN`, `ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT`, `ERR_SEC20_02_ALGORITHM_FORBIDDEN`, `ERR_SEC20_02_KEY_REVOKED`, `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`

1. **`GATE-SEC20-02-01`**: Illegal algorithms (alg: none, SHA-1, HS256 confusion) 100% rejected before entering verification core (maps ADV-05).
2. **`GATE-SEC20-02-02`**: REVOKED keys 100% rejected on LIVE_CREDENTIAL path even when now < not_after (maps ADV-06).
3. **`GATE-SEC20-02-03`**: RETIRED keys rejected on LIVE_CREDENTIAL but succeed on HISTORICAL_AUDIT within valid historical time windows.
4. **`GATE-SEC20-02-04`**: Unknown key_id, malformed signature, or unreachable metadata strictly outputs DENY_VERIFIER_UNKNOWN (maps ADV-07).
5. **`GATE-SEC20-02-05`**: Duplicate writes or public-key tampering on same (key_id, key_version) flagged as illegal conflicts.
6. **`GATE-SEC20-02-06`**: EN/ZH-CN fields, state transition tables, error codes, and [TO_VALIDATE] markers achieve 100% parity (I-23/I-24).

## 5. External Authoritative References

- [RFC 8725: JSON Web Token Best Current Practices](https://www.rfc-editor.org/info/rfc8725/)
- [RFC 8032: Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/)
- [NIST SP 800-57 Part 1 Rev. 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)
- [The Update Framework (TUF) Specification](https://theupdateframework.github.io/specification/latest/)
- [NVD CVE-2022-21449: Java ECDSA Psychic Signatures](https://nvd.nist.gov/vuln/detail/cve-2022-21449)
- [GHSA-c7hr-j4mj-j2w6: PyJWT Algorithm Confusion](https://github.com/advisories/GHSA-c7hr-j4mj-j2w6)
