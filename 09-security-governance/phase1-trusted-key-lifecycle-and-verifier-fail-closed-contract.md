---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3769 (SEC20-02): Phase 1 TrustedKey Immutable Lifecycle, Algorithm Allowlist & Fail-Closed Verifier Contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3769 (SEC20-02); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Phase 1 immutable TrustedKey lifecycle, algorithm allowlist, and fail-closed verifier outcome contract"
    canonical_scope_id: "security-governance/phase1-trusted-key-lifecycle-verifier-fail-closed"
    canonical_scope_keywords:
      - "trusted-key-lifecycle"
      - "algorithm-allowlist"
      - "fail-closed-verifier"
      - "tm-04"
      - "sec20-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner A, D, H"
---

# Phase 1 TrustedKey Immutable Lifecycle, Algorithm Allowlist & Fail-Closed Verifier Contract (SEC20-02)

> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3769` / `SEC20-02`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner A, D, H.
> **Upstream Anchor**: `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-04`, `ADV-05..07`).

## 1. Purpose & Non-Goals

This contract closes the specification gap around Phase 1 `TrustedKey` immutability, cryptographic algorithm allowlisting, lifecycle transitions, dual-purpose verification separation (`LIVE_CREDENTIAL` vs `HISTORICAL_AUDIT`), and mandatory fail-closed verifier outcomes.

- **In Scope**: Key record immutability, algorithm allowlist, lifecycle FSM, fail-closed verifier mapping, and `GATE-SEC20-02-01..06`.
- **Out of Scope**: Runtime cryptographic code, CI script modifications, or invariants beyond `I-01..I-24`.

## 2. `Phase1TrustedKeyRecordV1`

- **Immutable Composite Primary Key**: `(key_id, key_version)` is globally immutable once registered. In-place mutation of public key material, algorithm identifier, or key parameters is strictly forbidden and MUST reject with `ERR_TRUSTED_KEY_IMMUTABLE_CONFLICT`.
- **Strict `algorithm_allowlist`**: `{Ed25519, ECDSA-P256-SHA256}` ONLY.
- **Explicit Algorithm Prohibitions**: `alg: none`, MD5, SHA-1, RSA-PKCS1v15-SHA1, and all symmetric `HS*` algorithms MUST be rejected prior to signature verification (`ERR_ALGORITHM_NOT_ALLOWED`), preventing algorithm-confusion and degenerate-signature bypasses.

## 3. `TrustedKeyLifecycleTransitionContractV1`

- **Allowed State Transitions**: `ACTIVE -> GRACE -> RETIRED | REVOKED` (plus direct emergency `ACTIVE -> REVOKED`). Terminal state `REVOKED` is irreversible and unconditionally overrides any future `not_after` timestamp.
- **Dual Verification Context Separation**:
  - `LIVE_CREDENTIAL`: Accepts ONLY `ACTIVE` and bounded `GRACE` keys within valid `[not_before, not_after]`; unconditionally rejects `RETIRED` and `REVOKED` (`ERR_KEY_NOT_VALID_FOR_LIVE`).
  - `HISTORICAL_AUDIT`: Permits `RETIRED` keys ONLY for audit artifacts timestamped within the key's historically valid window prior to retirement or revocation; `REVOKED` keys remain bound to their exact revocation cutoff timestamp.
- **Uncalibrated Operational Parameters**: Default `grace_window_sec [TO_VALIDATE]` and `max_clock_skew_sec [TO_VALIDATE]` MUST remain explicitly marked until empirical calibration.

## 4. `FailClosedVerifierOutcomeContractV1`

Every verifier invocation MUST emit a typed three-valued internal decision collapsed fail-closed at the enforcement boundary:

- Any missing `(key_id, key_version)`, algorithm mismatch, malformed signature encoding, time-window violation, or unreachable revocation/key metadata store MUST map to `UNKNOWN -> FAIL_CLOSED_DENY` with P0 normative error code `DENY_VERIFIER_UNKNOWN`.
- Silent downgrade, verification skip, or ambiguous boolean fallback is strictly prohibited.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-02-01..06`)

Anchored strictly to `I-13`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-02-01` | Disallowed algorithms (`alg: none`, SHA-1, `HS256` confusion; `ADV-05`) | `100%` rejected before verifier core with `ERR_ALGORITHM_NOT_ALLOWED`. |
| `GATE-SEC20-02-02` | `REVOKED` key with `now < not_after` on `LIVE_CREDENTIAL` (`ADV-06`) | `100%` denied regardless of future `not_after`. |
| `GATE-SEC20-02-03` | `RETIRED` key context separation (`LIVE_CREDENTIAL` vs `HISTORICAL_AUDIT`) | Denied on `LIVE_CREDENTIAL`; verified on `HISTORICAL_AUDIT` inside valid historical window. |
| `GATE-SEC20-02-04` | Unknown key ID, malformed signature, or metadata outage (`ADV-07`) | `100%` fail-closed returning `DENY_VERIFIER_UNKNOWN`. |
| `GATE-SEC20-02-05` | Duplicate write or public-key overwrite on `(key_id, key_version)` | `100%` rejected with `ERR_TRUSTED_KEY_IMMUTABLE_CONFLICT`. |
| `GATE-SEC20-02-06` | Bilingual structural & normative parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `09-security-governance/threat-model-and-adversarial-test-plan.md` to close `TM-04` and `ADV-05..07` normative references.
