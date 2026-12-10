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
        - "Issue #3769 (SEC20-02): English mirror of Phase 1 TrustedKey lifecycle and fail-closed verifier contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3769 (SEC20-02); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner A, D, H"
---

# Phase 1 TrustedKey Immutable Lifecycle, Algorithm Allowlist & Fail-Closed Verifier Contract (SEC20-02)

> Mirror of `09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` — Source revision: `d1c2648e024e6380d35b049de8b52e35f0339e1a`
> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3769` / `SEC20-02`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner A, D, H.

## 1. Purpose & Non-Goals

This English mirror reflects the canonical contract freezing Phase 1 `TrustedKey` immutability, algorithm allowlisting, lifecycle transitions, dual-context verification separation, and fail-closed verifier outcomes.

- **In Scope**: Key record immutability, algorithm allowlist, lifecycle FSM, fail-closed verifier mapping, and `GATE-SEC20-02-01..06`.
- **Out of Scope**: Runtime code changes, CI script edits, or invariants beyond `I-01..I-24`.

## 2. `Phase1TrustedKeyRecordV1`

- **Immutable Composite Primary Key**: `(key_id, key_version)` is globally immutable; in-place overwrite rejects with `ERR_TRUSTED_KEY_IMMUTABLE_CONFLICT`.
- **Strict `algorithm_allowlist`**: `{Ed25519, ECDSA-P256-SHA256}` ONLY.
- **Explicit Algorithm Prohibitions**: `alg: none`, MD5, SHA-1, RSA-PKCS1v15-SHA1, and symmetric `HS*` algorithms reject before verifier core (`ERR_ALGORITHM_NOT_ALLOWED`).

## 3. `TrustedKeyLifecycleTransitionContractV1`

- **Allowed State Transitions**: `ACTIVE -> GRACE -> RETIRED | REVOKED` (plus emergency `ACTIVE -> REVOKED`); `REVOKED` is irreversible and unconditionally overrides future `not_after`.
- **Dual Verification Context Separation**:
  - `LIVE_CREDENTIAL`: Accepts ONLY `ACTIVE` and bounded `GRACE`; rejects `RETIRED`/`REVOKED` (`ERR_KEY_NOT_VALID_FOR_LIVE`).
  - `HISTORICAL_AUDIT`: Permits `RETIRED` keys within valid historical windows subject to revocation timelines.
- **Uncalibrated Parameters**: `grace_window_sec [TO_VALIDATE]` and `max_clock_skew_sec [TO_VALIDATE]`.

## 4. `FailClosedVerifierOutcomeContractV1`

Missing key ID, algorithm mismatch, malformed signature, window violation, or unreachable revocation metadata MUST map to `UNKNOWN -> FAIL_CLOSED_DENY` (`DENY_VERIFIER_UNKNOWN`). Silent downgrade or verification skip is forbidden.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-02-01..06`)

Anchored strictly to `I-13`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-02-01` | Disallowed algorithms (`ADV-05`) | `100%` rejected with `ERR_ALGORITHM_NOT_ALLOWED`. |
| `GATE-SEC20-02-02` | `REVOKED` key with `now < not_after` (`ADV-06`) | `100%` denied on `LIVE_CREDENTIAL`. |
| `GATE-SEC20-02-03` | `RETIRED` key separation | Denied on `LIVE_CREDENTIAL`; allowed on `HISTORICAL_AUDIT` in window. |
| `GATE-SEC20-02-04` | Unknown key / malformed sig / outage (`ADV-07`) | `100%` returns `DENY_VERIFIER_UNKNOWN`. |
| `GATE-SEC20-02-05` | `(key_id, key_version)` overwrite attempt | `100%` rejected with `ERR_TRUSTED_KEY_IMMUTABLE_CONFLICT`. |
| `GATE-SEC20-02-06` | Bilingual parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-04`, `ADV-05..07`).
