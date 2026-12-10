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
    source: "09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md"
---

- Source: [09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md](../../../09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md)
- Source revision: 322f9ff691deb90ecf095fee6a05deb51cc108d0

# Anti-Replay Nonce Window, Clock-Skew Envelope & N9 Pre-Commit/Pre-Disclosure Linearization Recheck Contract (`SEC16-02`)

- **Tracking Issue**: `#3485` (`SEC16-02`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing N7 anti-replay and N9 pre-commit/pre-disclosure recheck gaps in `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-owners `Owner D`, `Owner G`, `Owner H`.

## 1. `AntiReplayWindowContract` (N7 Closure)

- **Retention Lower-Bound Inequality**:
  `nonce_retention_ttl_sec >= max_token_lifetime_sec + 2 * max_clock_skew_sec + gc_safety_margin_sec`
  (default baseline `420s >= 300s + 2*30s + 60s`; numeric defaults marked `[TO_VALIDATE]` per `I-22`).
- **Composite Primary Key**: `(issuer_id, tenant_id, principal_id, nonce_or_jti)`.
- **Atomic First-Consumption**: MUST execute as a single atomic operation (`INSERT ... ON CONFLICT DO NOTHING` or distributed CAS requiring `rows_affected == 1`). Non-atomic check-then-set (`SELECT` then `INSERT`) is strictly forbidden.
- **Saturation Fail-Closed**: When the anti-replay store reaches capacity or becomes unreachable, LRU eviction of unexpired nonces is strictly prohibited (mitigating boundary-bypass replays such as `CVE-2026-65905`). The PEP MUST fail closed with `ERR_ANTIREPLAY_STORE_SATURATED -> AUTHORIZATION_INDETERMINATE`.

## 2. `ClockSkewAndExpiryEnvelope` & Idempotency Orthogonality (`I-16`)

- **Temporal Bounds**: Enforce `iat <= nbf < exp`, `exp - iat <= max_token_lifetime_sec`, `iat/nbf <= now + max_clock_skew_sec`, and `now < exp + max_clock_skew_sec`. In-flight execution budgets MUST use `CLOCK_MONOTONIC`.
- **Strict Orthogonality (`auth_request_nonce != bmcp_idempotency_key`)**:
  - Equal values MUST be rejected with `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY`.
  - Valid `I-16` retries reuse the same `bmcp_idempotency_key` while minting a fresh `auth_request_nonce` and `iat`.

## 3. `N9LinearizationRecheckProtocol` (N9 Closure)

- **Phase 1 (Single-Store Atomic Transaction)**: Within the same atomic write-transaction unit of work prior to commit, atomically re-verify `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)`. Read paths MUST execute `N9_POST_READ_EPOCH_CHECK` before emitting response bytes.
- **Phase 2+ (Distributed / Sharded)**: Execute fenced linearizable OCC / ReadIndex recheck prior to commit and byte disclosure. Any drift transitions the request state machine from `VALIDATED` to `REJECTED` with zero persisted writes and zero disclosed bytes.

## 4. Falsifiable Red-Team Verification Gates (`GATE-SEC16-02-01..06`)

- `GATE-SEC16-02-01`: 64-way concurrent replay of the same `(issuer_id, tenant_id, principal_id, nonce_or_jti)` admits strictly 1 request and rejects 63.
- `GATE-SEC16-02-02`: Filling anti-replay storage to capacity and replaying an unexpired nonce returns `ERR_ANTIREPLAY_STORE_SATURATED` with 0 LRU-eviction bypasses.
- `GATE-SEC16-02-03`: Tokens with `exp - iat > max_token_lifetime_sec`, clock skew outside `max_clock_skew_sec`, or upper-bound window replay (`CVE-2026-65905` class) are 100% rejected.
- `GATE-SEC16-02-04`: `auth_request_nonce == bmcp_idempotency_key` triggers `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY` at 100%; retrying with same `bmcp_idempotency_key` and fresh `auth_request_nonce` returns the idempotent result (`I-16`).
- `GATE-SEC16-02-05`: Injecting principal revocation or `ForgetFence` advance between authorization and `COMMIT`/disclosure transitions 100% to `REJECTED` with zero writes and zero leaked bytes.
- `GATE-SEC16-02-06`: 100% EN/zh-CN mirror parity across formulas, error codes, and state transitions (`I-23`/`I-24`).

## 5. Primary Normative References

- [IETF RFC 9449 — OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [IETF RFC 7519 — JSON Web Token (JWT)](https://www.rfc-editor.org/info/rfc7519/)
- [NIST SP 800-63B-4 — Digital Identity Guidelines](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf)
- [NVD — CVE-2026-65905](https://nvd.nist.gov/vuln/detail/cve-2026-65905)
