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
- Source revision: e23b3af933a0c82aea6da8cce699ad0eb7964aef

# Anti-Replay Nonce Window, Clock-Skew Envelope & N9 Pre-Commit/Pre-Disclosure Linearization Recheck Contract (`SEC16-02`)

- **Tracking Issue**: `#3485` (`SEC16-02`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing the N7 anti-replay and N9 pre-commit/pre-disclosure recheck gaps in `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (§2 L58, §3 L89–92, §4 L104, §5 N7 & N9 L119/L121), and serving as the upstream N9 linearization base for `SEC16-06` pre-export disclosure recheck (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-owners `Owner D`, `Owner G`, `Owner H`.

## 1. `AntiReplayWindowContract` (N7 Closure)

- **Retention Lower-Bound Inequality**:
  `nonce_retention_ttl_sec >= max_token_lifetime_sec + 2 * max_clock_skew_sec + gc_safety_margin_sec`
  (default baseline `420s >= 300s + 2*30s + 60s`; numeric defaults marked `[TO_VALIDATE]` per `I-22`). The local verifier-configured (never caller-controlled) `uint64` bound `max_clock_skew_sec` MUST satisfy the hard ceiling `0 < max_clock_skew_sec <= 300` seconds (`300s` hard cap; provisional default baseline `30s` `[TO_VALIDATE]`), and the retention bound MUST be evaluated with checked `uint64` arithmetic; `max_clock_skew_sec == 0`, `> 300`, or `uint64` overflow MUST fail closed as `AUTHORIZATION_INDETERMINATE`.
- **Composite Primary Key**: `(issuer_id, tenant_id, principal_id, nonce_or_jti)`.
- **Atomic First-Consumption**: First-use recording MUST execute as a single atomic operation (`INSERT ... ON CONFLICT DO NOTHING` or distributed CAS requiring `rows_affected == 1`). Non-atomic check-then-set (`SELECT` then `INSERT`) MUST NOT be used. Duplicate or replayed nonces MUST be rejected with `ERR_ANTIREPLAY_NONCE_REPLAY -> AUTHORIZATION_INDETERMINATE`.
- **Saturation Fail-Closed**: When the anti-replay store reaches capacity or becomes unreachable, LRU eviction of unexpired nonces MUST NOT occur (mitigating boundary-bypass replays such as `CVE-2026-65905`). The PEP MUST fail closed with `ERR_ANTIREPLAY_STORE_SATURATED -> AUTHORIZATION_INDETERMINATE`.

## 2. `ClockSkewAndExpiryEnvelope` & Idempotency Orthogonality (`I-16`)

- **Temporal Bounds**: The PEP MUST enforce `0 < max_clock_skew_sec <= 300` seconds (`300s` hard cap; provisional default baseline `30s` `[TO_VALIDATE]`), `iat <= nbf < exp`, `exp - iat <= max_token_lifetime_sec`, and checked `uint64` temporal bounds `iat <= now.checked_add(max_clock_skew_sec)`, `nbf <= now.checked_add(max_clock_skew_sec)`, and `now < exp.checked_add(max_clock_skew_sec)`; `max_clock_skew_sec == 0`, `> 300`, `uint64` overflow, untrusted clock rollback, or any bound violation MUST be rejected fail-closed as `AUTHORIZATION_INDETERMINATE`. In-flight execution budgets MUST use `CLOCK_MONOTONIC`.
- **Strict Orthogonality (`auth_request_nonce != bmcp_idempotency_key`)**:
  - Equal values MUST be rejected with `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY -> AUTHORIZATION_INDETERMINATE`.
  - Valid `I-16` retries reuse the same `bmcp_idempotency_key` and MUST mint a fresh `auth_request_nonce` and `iat`.

## 3. `N9LinearizationRecheckProtocol` (N9 Closure)

- **Phase 1 (Single-Store SQLite Atomic Transaction & Fenced Disclosure)**: Within the same `BEGIN IMMEDIATE` `SqliteUnitOfWork` transaction prior to `COMMIT`, the PEP MUST atomically re-verify `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)`. Read and export paths MUST buffer protected response bytes and execute `N9_POST_READ_EPOCH_CHECK` under a single-node serialized disclosure barrier (holding the SQLite epoch/fence read-barrier mutex serialized against concurrent principal revocation, `PermissionEpoch` advance, and `ForgetFence` advance) atomically coupled to the first-byte disclosure linearization point; any concurrent advance or authority unavailability MUST abort emission with zero disclosed bytes.
- **Phase 2+ (Distributed / Sharded Commit & Disclosure Linearization)**:
  - **Fenced Atomic Commit**: Write paths MUST bind the final `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)` verification to the protected commit as an indivisible fenced compare-and-commit (fencing-token / OCC conditional write) at the storage linearization point; any concurrent revocation or epoch/fence advance racing before commit MUST cause the storage coordinator to abort atomically with zero persisted writes.
  - **Fenced Pre-Disclosure Barrier**: Read and export paths MUST buffer protected response bytes until a linearizable `ReadIndex` / fenced authority barrier confirms the pinned `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)` tuple holds at the disclosure linearization point immediately prior to emitting the first response byte; any concurrent advance or authority unavailability MUST abort emission with zero disclosed bytes.
- **Fail-Closed State Transition**: Any revocation, epoch/fence drift, or authority unavailability MUST transition the per-request state machine from `VALIDATED` to `REJECTED` (`PERMISSION_EPOCH_STALE` on revocation or `PermissionEpoch` advance, `AUTHORIZATION_INDETERMINATE` on `ForgetFence` advance or unverifiable fence, or `POLICY_UNAVAILABLE` on authority unavailability) with zero persisted writes and zero disclosed bytes.

## 4. Falsifiable Red-Team Verification Gates (`GATE-SEC16-02-01..06`)

- `GATE-SEC16-02-01`: 64-way concurrent replay of the same `(issuer_id, tenant_id, principal_id, nonce_or_jti)` admits strictly 1 request and rejects 63.
- `GATE-SEC16-02-02`: Filling anti-replay storage to capacity and replaying an unexpired nonce returns `ERR_ANTIREPLAY_STORE_SATURATED` with 0 LRU-eviction bypasses.
- `GATE-SEC16-02-03`: Tokens with `exp - iat > max_token_lifetime_sec`, clock skew outside `max_clock_skew_sec`, or upper-bound window replay (`CVE-2026-65905` class) are 100% rejected.
- `GATE-SEC16-02-04`: `auth_request_nonce == bmcp_idempotency_key` triggers `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY` at 100%; retrying with same `bmcp_idempotency_key` and fresh `auth_request_nonce` returns the idempotent result (`I-16`).
- `GATE-SEC16-02-05`: Deterministic injection of all four N9 failure modes — (a) principal revocation (`PERMISSION_EPOCH_STALE`), (b) `PermissionEpoch` advance (`PERMISSION_EPOCH_STALE`), (c) `ForgetFence` advance (`AUTHORIZATION_INDETERMINATE`), and (d) authority unavailability (`POLICY_UNAVAILABLE`) — is verified across two non-contradictory linearization scenarios without weakening the atomic commit or pre-disclosure barriers: (1) injection between initial authorization and final recheck, OR a competing update forced to linearize before the protected atomic commit / pre-disclosure barrier, transitions 100% of requests from `VALIDATED` to `REJECTED` with the exact expected error code, zero persisted writes, and zero disclosed bytes; and (2) under the opposite serialization order where the protected atomic commit or pre-disclosure barrier wins the linearization race before a concurrent revocation or epoch/fence advance, the protected operation linearizes strictly before the later update and completes without violating barrier atomicity.
- `GATE-SEC16-02-06`: 100% EN/zh-CN mirror parity across formulas, error codes, RFC 2119 normative tokens, and state transitions (`I-23`/`I-24`).

## 5. Primary Normative References

- [IETF RFC 9449 — OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [IETF RFC 7519 — JSON Web Token (JWT)](https://www.rfc-editor.org/info/rfc7519/)
- [NIST SP 800-63B-4 — Digital Identity Guidelines](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf)
- [OWASP — Webhook Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Webhook_Security_Cheat_Sheet.html)
- [NVD — CVE-2026-65905](https://nvd.nist.gov/vuln/detail/cve-2026-65905)
