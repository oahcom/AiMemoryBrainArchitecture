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
        - "14-ai-development/work-items/AID-2027-466/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3769 pinned to root blob 36dddee9fd94f2a3e1dd2c3db0c6ba6924cc61c9; Owner adjudication and runtime verification pending."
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
- Source: [Normative source specification](../../../09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md) | Source revision: 36dddee9fd94f2a3e1dd2c3db0c6ba6924cc61c9 | Owner: Owner I (Primary, Security/Auth/Isolation); Owner A/D/H (Cross-Domain Co-Review) | Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3769` (`SEC20-02`); invariants `I-13`, `I-22`, `I-23`, `I-24`. | Baseline anchors: `09-security-governance/threat-model-and-adversarial-test-plan.md`, `09-security-governance/audit-and-exception-governance.md`.
## 1. Scope, Non-Overlap Boundary, and Baseline Anchors
This Stage 1 pure-architecture contract closes the `SEC20-02` normative gaps for Issue `#3769` (originated on baseline `origin/release/2026-12-10 @ acf223d17` and aligned onto target `origin/release/2026-12-11`; invariants `I-13`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.
- **Non-overlap boundary**: Does not duplicate SEC12-05 (KeyDestructionReceipt cryptographic erasure) or SEC20-06 (JCS UTF-16 canonicalization). Focuses exclusively on Phase 1 `TrustedKey` composite-key immutability, strict asymmetric algorithm allowlist, lifecycle transitions (including immediate emergency revocation), separation between `LIVE_CREDENTIAL` and `HISTORICAL_AUDIT` (inheriting `audit-and-exception-governance.md` §1.1–§1.2), and `UNKNOWN -> FAIL_CLOSED_DENY` verifier semantics.
### 1.1 Exact Baseline Gap Anchors
- `09-security-governance/threat-model-and-adversarial-test-plan.md` (L25, L40 `TM-04`, L46–60 Phase 1 `TrustedKey` structure, L75–77 `ADV-05..07` `NOT RUN`, L90 `OPEN` blocking `MO-2`).
- `09-security-governance/audit-and-exception-governance.md` (§1.1 Witness-anchored pre-retirement historical audit continuity, §1.2 emergency revocation tombstone durability under `AUDIT_UNAVAILABLE`, §3 key lifecycle governance).
- Existing docs outline basic `TrustedKey` fields only, lacking standalone contracts for immutable `(key_id, key_version)` + algorithm allowlist, explicit lifecycle state-transition table, `LIVE_CREDENTIAL` vs `HISTORICAL_AUDIT` verification boundaries, and mandatory `UNKNOWN -> FAIL_CLOSED_DENY` (`DENY_VERIFIER_UNKNOWN`).
## 2. Production Failure Modes Prevented
1. **FM-01 (Algorithm confusion / `alg: none` / weak hash bypass)**: Verifier accepts `alg: none`, SHA-1, or symmetric `HS*` tokens on asymmetric verification paths (cf. RFC 8725, GHSA-c7hr-j4mj-j2w6).
2. **FM-02 (Revoked key accepted prior to `not_after` or delayed by `GRACE`)**: Verifier checks expiration timestamp without enforcing immediate irreversible `REVOKED` terminal state (violates `I-13`).
3. **FM-03 (In-place public-key overwrite on `(key_id, key_version)`)**: Reusing or mutating key material breaks audit attribution and enables key substitution.
4. **FM-04 (Verifier fail-open on unknown/malformed inputs or backdated historical records)**: Unknown `key_id`, malformed signatures, unreachable revocation metadata, or backdated post-retirement records degrade to permissive booleans instead of failing closed (`DENY_VERIFIER_UNKNOWN` / `DENY_AUDIT_CONTINUITY_VIOLATION`).
## 3. Normative Field-Level Contracts
### 3.1 `Phase1TrustedKeyRecordV1`
Composite primary key `(key_id, key_version)` MUST be globally immutable; overwriting public-key material or algorithm parameters in place MUST NOT occur (`ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT`).
`algorithm_allowlist` MUST be strictly restricted to `{Ed25519, ECDSA-P256-SHA256}` (`Ed25519` default; sole Phase 1 allowlist per Issue `#4243` SSOT-2 arbitration, superseding non-canonical aliases `EdDSA`, `ES256`, `EcdsaP256Fixed`); `PS256`, `RS256`, `none`, MD5, SHA-1, `RSA-PKCS1v15-SHA1`, and all symmetric `HS*` algorithms on asymmetric verification paths MUST be explicitly rejected (`ERR_SEC20_02_ALGORITHM_FORBIDDEN` / upstream `DENY_INVALID_ALGORITHM`; cf. RFC 8725 and CVE-2022-21449).
| Field | Normative Constraint | Fail-Closed Error Code |
|---|---|---|
| `(key_id, key_version)` | Globally unique, immutable issuer-namespaced `key_id` paired with strictly positive monotonic `key_version` per issuer lineage | `ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT` |
| `public_key_material` | Explicit raw/SPKI public-key bytes matching declared algorithm; non-empty and immutable | `DENY_VERIFIER_UNKNOWN` / `DENY_UNTRUSTED_KEY` |
| `algorithm_allowlist` | Strictly `{Ed25519, ECDSA-P256-SHA256}`; forbids `PS256`, `RS256`, `none`, MD5, SHA-1, `RSA-PKCS1v15-SHA1`, `HS*`, and non-canonical aliases (`#4243`) | `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM` |
| `not_before` / `not_after` | Explicit UTC validity window (`not_before < not_after`) with local verifier-configured `max_clock_skew_sec` subject to hard ceiling `0 < max_clock_skew_sec <= 300` seconds (provisional default baseline `30s` `[TO_VALIDATE]`) via checked `uint64` arithmetic | `DENY_VERIFIER_UNKNOWN` |
| `rotation_grace_window` | Finite registered rotation-overlap boundary restricted strictly to offline historical archive/recovery replay verification (`GRACE_HISTORICAL_REPLAY` / `OFFLINE_HISTORICAL_REPLAY`, `#4243` SSOT-2 arbitration + `#3220` A1 / `V7`: inside grace boundary, authenticated integrity-bound historical timestamp, credential `not_before`/`not_after` covers that timestamp); default duration marked `[TO_VALIDATE]` (`I-22`); new signing and live protected requests (`LIVE_CREDENTIAL`) forbidden during `GRACE` | `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` |
| `revocation_status` | Sole Phase 1 enum `{ACTIVE, GRACE, RETIRED, REVOKED}` (`#4243`, superseding `GRACE_VERIFY_ONLY`/`EMERGENCY_REVOKED`) with `retired_at` (`RETIRED`) or `revoked_at` + `revocation_reason` (`REVOKED`) metadata | `ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED` |
### 3.2 `TrustedKeyLifecycleTransitionContractV1`
Normal rotation MUST follow `ACTIVE -> GRACE -> RETIRED`, and emergency compromise revocation MUST be permitted immediately from `ACTIVE`, `GRACE`, or `RETIRED` directly to terminal `REVOKED`. Terminal `REVOKED` MUST be irreversible and MUST unconditionally override any future `not_after` timestamp. Emergency `REVOKED` transitions MUST immediately persist a monotonic revocation tombstone in the independent durable `TrustedKey` security-control authority even when the audit ledger is unavailable (`audit-and-exception-governance.md` §1.2).
| Current State | Trigger / Event | Required Next State | Normative Rule & Failure Outcome |
|---|---|---|---|
| `ACTIVE` | Normal key rotation | `GRACE` | New signing switches to newest `ACTIVE` key; prior key enters finite offline-historical-replay-only `GRACE` window (`#4243`; forbidden for new signing and rejected on `LIVE_CREDENTIAL`); requires durable audit + Witness checkpoint (`AUDIT_UNAVAILABLE` on failure). |
| `ACTIVE` | Emergency compromise / revocation | `REVOKED` | Immediate direct revocation bypassing `GRACE`; persists monotonic revocation tombstone in independent authority even under `AUDIT_UNAVAILABLE`. |
| `GRACE` | Grace window expires normally | `RETIRED` | Anchors authenticated pre-retirement Witness checkpoint (`retired_at <= not_after`, `retired_at_checkpoint_seq`, `retired_at_ledger_sequence = covered_ledger_sequence`). |
| `GRACE` | Emergency compromise / revocation | `REVOKED` | Immediate revocation overriding `not_after`; persists monotonic revocation tombstone in independent authority. |
| `RETIRED` | Post-retirement compromise / revocation | `REVOKED` | Immediate irreversible revocation invalidating compromised timelines per `audit-and-exception-governance.md` §1.1–§1.2. |
| `RETIRED` | Attempted reinstatement to `ACTIVE` / `GRACE` | `DENY` | Forbidden transition (`ERR_SEC20_02_LIFECYCLE_VIOLATION`). |
| `REVOKED` | Any attempted transition or restoration | `DENY` | Terminal irreversible state (`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`); unconditionally overrides future `not_after`. |
Verification purposes MUST be explicitly separated:
- `LIVE_CREDENTIAL`: **SSOT-2 Arbitration (`Issue #4243`)** — MUST accept **ONLY `ACTIVE` keys** (new signing and live protected requests MUST use newest `ACTIVE` key plus current `i_permission_epoch`); MUST reject `GRACE` (`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `AUTHORIZATION_INDETERMINATE` / `V6`; prior live-`GRACE` allowance is **SUPERSEDED**), `RETIRED` (`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`), and `REVOKED` (`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`).
- `GRACE_HISTORICAL_REPLAY` (`OFFLINE_HISTORICAL_REPLAY` / `GRACE` boundary): Restricted strictly to offline read-only historical archive/recovery replay verification of unrevoked prior keys in `GRACE` (`scope-and-revocation-policy.md` §16–§17, `di-authority-proof-envelope-and-key-rotation-contract.md` §5 `V7`, `#3220` A1). Verification MUST succeed ONLY when all four conditions hold: (1) verification occurs inside the registered `rotation_grace_window` start/end boundary, (2) the historical operation timestamp is signed inside the archived record or proof envelope payload and cryptographically integrity-bound to that archived record (never caller-supplied), (3) the credential's signed `not_before`/`not_after` interval covers that authenticated historical timestamp (within `[not_before, grace_entered_at_utc)`), and (4) an independent Witness pre-GRACE existence proof (`audit-and-exception-governance.md` §1.1) proves inclusion in the authenticated pre-GRACE Witness checkpoint anchored on `ACTIVE -> GRACE` (`checkpoint_seq <= grace_entered_at_checkpoint_seq`, `sequence_number <= grace_entered_at_ledger_sequence`, preventing backdated forging by an unrevoked `GRACE` key). Any `GRACE` key presented for new signing or `LIVE_CREDENTIAL` verification, outside the registered grace boundary, without an authenticated integrity-bound historical timestamp, without or post-cutover from an independent Witness pre-GRACE existence proof (including backdated `GRACE`-key records), with an out-of-window credential timestamp, or after transition to `REVOKED` (which strictly overrides `GRACE`) MUST be rejected fail-closed (`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `ERR_SEC20_02_KEY_REVOKED` / `DENY_VERIFIER_UNKNOWN`).
- `HISTORICAL_AUDIT`: Explicitly inherits `09-security-governance/audit-and-exception-governance.md` §1.1 as the authoritative verification contract. A normally `RETIRED` key MAY verify (a) historical audit records whose `recorded_at_utc` falls within `[not_before, retired_at)` and whose `sequence_number <= retired_at_ledger_sequence` is independently proven included in an authenticated pre-retirement Witness checkpoint (`checkpoint_seq <= retired_at_checkpoint_seq`), and (b) historical Witness checkpoints whose `signed_at_utc` falls within `[not_before, retired_at)` and whose `checkpoint_seq <= retired_at_checkpoint_seq` (`covered_ledger_sequence <= retired_at_ledger_sequence`) in the contiguous Witness chain. Any `RETIRED`-key signature on post-cutover or backdated records (`sequence_number > retired_at_ledger_sequence`), post-cutover checkpoints (`checkpoint_seq > retired_at_checkpoint_seq` or `covered_ledger_sequence > retired_at_ledger_sequence`), out-of-window timestamps, `REVOKED` or unknown signers, or non-monotonic/equivocating checkpoint replay MUST be rejected fail-closed (`DENY_AUDIT_CONTINUITY_VIOLATION` / `ERR_SEC20_02_KEY_REVOKED` / `DENY_VERIFIER_UNKNOWN`).
Default `rotation_grace_window` duration and provisional `clock_skew_tolerance` baseline (default `30s` within the `0 < max_clock_skew_sec <= 300` seconds hard ceiling per `scope-and-revocation-policy.md` §16) MUST be marked `[TO_VALIDATE]` (`I-22`).
### 3.3 `FailClosedVerifierOutcomeContractV1`
Forbidden or mismatched algorithms MUST fail closed with `ERR_SEC20_02_ALGORITHM_FORBIDDEN` (`DENY_INVALID_ALGORITHM`), whereas any missing/untrusted key, malformed signature encoding, out-of-bounds time window, or unreachable revocation source MUST map to `UNKNOWN -> FAIL_CLOSED_DENY` (P0 canonical error code `DENY_VERIFIER_UNKNOWN`, compatible with `DENY_UNTRUSTED_KEY`).
Silent degradation, verification bypass, or returning ambiguous booleans MUST NOT occur.
## 4. Fail-Closed Error Codes, Upstream Compatibility, and Falsifiable Acceptance Gates
| SEC20-02 Canonical Error Code | Upstream Baseline Code (`threat-model` / `audit-and-exception`) | Normative Trigger |
|---|---|---|
| `DENY_VERIFIER_UNKNOWN` | `UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_UNTRUSTED_KEY` (`ADV-05`, `ADV-07`) | Missing key/material, malformed signature, out-of-window timestamp, or unreachable revocation/verifier metadata |
| `ERR_SEC20_02_ALGORITHM_FORBIDDEN` | `DENY_INVALID_ALGORITHM` (`ADV-05`) | `alg: none`, MD5, SHA-1, `RSA-PKCS1v15-SHA1`, symmetric `HS*`, or unlisted/mismatched algorithm |
| `ERR_SEC20_02_KEY_REVOKED` | `DENY_KEY_REVOKED` (`ADV-06`, `audit-and-exception-governance.md` §1.2) | Key in irreversible `REVOKED` state (overrides `not_after` and `AUDIT_UNAVAILABLE`) |
| `ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT` | `DENY` (`threat-model` §3 `key_version` mismatch) | Duplicate write or in-place public-key/algorithm mutation on existing `(key_id, key_version)` |
| `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` | `REJECTED` (`V6` / `AUTHORIZATION_INDETERMINATE`, `#4243`) | `GRACE` key presented for new signing or online `LIVE_CREDENTIAL` verification |
| `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` | `DENY` (`threat-model` §3 `RETIRED` live rejection) | `RETIRED` key presented for new signing or `LIVE_CREDENTIAL` verification |
| `ERR_SEC20_02_LIFECYCLE_VIOLATION` | `DENY` (`audit-and-exception-governance.md` §3) | Illegal transition (e.g., reinstating `RETIRED` to `ACTIVE`/`GRACE`) |
| `DENY_AUDIT_CONTINUITY_VIOLATION` | Inherited verbatim (`audit-and-exception-governance.md` §1.1) | Historical-audit sequence/checkpoint cutoff violation, backdating, non-monotonic Witness update, or equivocation |
1. **`GATE-SEC20-02-01`**: Illegal algorithms (`alg: none`, SHA-1, `HS256` confusion) 100% rejected before entering verification core with `ERR_SEC20_02_ALGORITHM_FORBIDDEN` (`DENY_INVALID_ALGORITHM`; maps `ADV-05`).
2. **`GATE-SEC20-02-02`**: Emergency direct `ACTIVE -> REVOKED`, `GRACE -> REVOKED`, and `RETIRED -> REVOKED` transitions persist monotonic tombstones even under `AUDIT_UNAVAILABLE` and 100% reject subsequent `LIVE_CREDENTIAL` and `HISTORICAL_AUDIT` verification with `ERR_SEC20_02_KEY_REVOKED` (`DENY_KEY_REVOKED`), even when `now < not_after` (maps `ADV-06`).
3. **`GATE-SEC20-02-03`**: `GRACE` keys rejected on `LIVE_CREDENTIAL` (`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`, `#4243`) and permitted solely on offline historical archive/recovery replay under all four `V7` conditions (including independent Witness pre-GRACE existence proof per `audit-and-exception-governance.md` §1.1); `RETIRED` keys rejected on `LIVE_CREDENTIAL` (`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`), succeed on `HISTORICAL_AUDIT` solely for pre-retirement Witness-anchored records (`sequence_number <= retired_at_ledger_sequence`, `[not_before, retired_at)`) and checkpoints (`checkpoint_seq <= retired_at_checkpoint_seq` AND `covered_ledger_sequence <= retired_at_ledger_sequence`, `[not_before, retired_at)`), and reject checkpoints with `covered_ledger_sequence > retired_at_ledger_sequence`, backdated post-cutover records/checkpoints, non-monotonic Witness updates, `covered_ledger_sequence` regression, same-`checkpoint_seq` conflicting-root equivocation, `REVOKED`/unknown signers, and checkpoint replay (`DENY_AUDIT_CONTINUITY_VIOLATION`).
4. **`GATE-SEC20-02-04`**: Unknown `key_id`, malformed signature, or unreachable metadata strictly outputs `DENY_VERIFIER_UNKNOWN` (maps `ADV-07`).
5. **`GATE-SEC20-02-05`**: Duplicate writes or public-key tampering on same `(key_id, key_version)` flagged as illegal conflicts (`ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT`).
6. **`GATE-SEC20-02-06`**: Root, EN, and zh-CN fields, state transition tables, error-code compatibility tables, RFC 2119 verbs, and `[TO_VALIDATE]` markers achieve 100% parity (`I-23`/`I-24`).
## 5. External Authoritative References
- [RFC 8725: JSON Web Token Best Current Practices](https://www.rfc-editor.org/info/rfc8725/) | [RFC 8032: Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/) | [NIST SP 800-57 Part 1 Rev. 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final) | [The Update Framework (TUF) Specification](https://theupdateframework.github.io/specification/latest/) | [NVD CVE-2022-21449: Java ECDSA Psychic Signatures](https://nvd.nist.gov/vuln/detail/cve-2022-21449) | [GHSA-c7hr-j4mj-j2w6: PyJWT Algorithm Confusion](https://github.com/advisories/GHSA-c7hr-j4mj-j2w6)
