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
        - "Issue #3768 (SEC20-01): Phase 1 Stateless Request Authorization Envelope, N9 Pre-Commit Recheck & Phase-2 Clause Isolation Contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3768 (SEC20-01); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Phase 1 stateless request authorization envelope, N9 pre-commit recheck, and Phase-2 clause isolation"
    canonical_scope_id: "security-governance/phase1-stateless-auth-enforcement-conformance"
    canonical_scope_keywords:
      - "phase1-stateless-authorization"
      - "n9-pre-commit-recheck"
      - "phase2-clause-isolation"
      - "fail-closed"
      - "sec20-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner A, B, D, F"
---

# Phase 1 Stateless Request Authorization Envelope, N9 Pre-Commit Recheck & Phase-2 Clause Isolation Contract (SEC20-01)

> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3768` / `SEC20-01`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner A, B, D, F.
> **Upstream Anchors**: `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`, `09-security-governance/scope-and-revocation-policy.md`, `09-security-governance/principal-actor-and-authorization-contract.md`.

## 1. Purpose & Non-Goals

This contract operationalizes the Phase 1 stateless request-level authorization ruling (`N1`–`N9`) without modifying runtime implementation code. It freezes the request-scoped authorization envelope state machine, the `N9` pre-commit disclosure recheck guard, and the isolation boundary prohibiting residual Phase-2 stateful/cached authorization clauses from leaking into Phase 1 implementations.

- **In Scope**: Normative envelopes, fail-closed error semantics, Phase-2 clause isolation rules, and falsifiable conformance gates (`GATE-SEC20-01-01..06`).
- **Out of Scope**: Runtime code changes, CI script edits, or adding any invariant beyond `I-01..I-24`.

## 2. `Phase1StatelessRequestAuthEnvelopeV1`

Every inbound request MUST instantiate a fresh, request-scoped `Phase1StatelessRequestAuthEnvelopeV1` bound strictly to a single request lifecycle.

- **One-Way Finite State Machine**: `UNBOUND -> VALIDATED | REJECTED`. Transitions are strictly irreversible; neither `VALIDATED` nor `REJECTED` may revert to `UNBOUND` or be reused by a subsequent request.
- **Mandatory Non-Persistence Invariants**:
  - `forbid_serialization: true` — serializing, checkpointing, or exporting the envelope across process or request boundaries is a normative violation (`ERR_AUTH_ENVELOPE_SERIALIZATION_FORBIDDEN`).
  - `destroy_on_request_terminal: true` — the envelope MUST be zeroized and discarded upon request completion, cancellation, or error termination.
  - `positive_auth_cache_ttl_ms: 0` — Phase 1 strictly forbids positive authorization caching.
- **Zero Cross-Request Inheritance**: Implementations MUST NOT inherit `principal_id`, `actor_claims`, group memberships, or `scope_grants` from thread-local storage, pooled connections, or in-memory caches (mitigating stale group/session leakage patterns).

## 3. `PreCommitDisclosureRecheckGuardV1` (`N9` Gate)

Before any memory fragment or derived context enters final response assembly or commit output, the `PreCommitDisclosureRecheckGuardV1` MUST execute a live recheck:

- **Consistency Mode**: `consistency_mode: STRONG_AUTHORITATIVE_LIVE` against the authoritative policy and revocation state.
- **Zero Staleness Tolerance**: `epoch_delta_tolerance: 0`. Any permission revocation, scope downgrade, or policy-domain epoch increment occurring between retrieval and disclosure MUST abort disclosure with `FAIL_CLOSED_DENY` (`ERR_N9_PRECOMMIT_RECHECK_DENIED`).
- **Outage & Timeout Semantics**: If the authoritative policy store is unreachable or exceeds the recheck deadline (`recheck_timeout_ms [TO_VALIDATE]`), the guard MUST emit `FAIL_CLOSED_DENY` (`ERR_N9_AUTHORITY_UNAVAILABLE`); partial or unverified fragment emission is strictly forbidden.

## 4. `ResidualPhase2ClauseProhibitionRuleV1`

All stateful session, token-cache, or positive-grant caching clauses remaining in `09-security-governance/scope-and-revocation-policy.md` and `09-security-governance/principal-actor-and-authorization-contract.md` are non-operative in Phase 1:

- **Isolation Tag**: Every residual stateful/cached clause MUST be tagged `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` during Stage 2 back-linking and mapped 1:1 against `N1`–`N9`.
- **Conflict Precedence**: Where a residual clause conflicts with `positive_auth_cache_ttl_ms: 0` or `UNBOUND -> VALIDATED | REJECTED`, this contract and `phase1-stateless-authorization-ruling-and-adr.md` take unconditional precedence for Phase 1.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-01-01..06`)

Anchored strictly to `I-13` (scope/permission isolation), `I-16` (retry idempotency), `I-22` (reproducible metrics; uncalibrated thresholds marked `[TO_VALIDATE]`), and `I-23`/`I-24` (bilingual parity). Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-01-01` | Pooled-connection cross-request isolation (`N1`–`N4`) | `0%` leakage of `principal_id`, `actor_claims`, or `scope_grants` across consecutive requests. |
| `GATE-SEC20-01-02` | Envelope non-serialization (`forbid_serialization: true`) | `100%` of serialization/persistence attempts fail with `ERR_AUTH_ENVELOPE_SERIALIZATION_FORBIDDEN`. |
| `GATE-SEC20-01-03` | `N9` post-retrieval revocation race (`epoch_delta_tolerance: 0`) | `100%` of revoked disclosures return `FAIL_CLOSED_DENY` with `0` leaked fragments. |
| `GATE-SEC20-01-04` | Policy authority outage/timeout during `N9` recheck | `100%` `FAIL_CLOSED_DENY` (`ERR_N9_AUTHORITY_UNAVAILABLE`); zero stale-snapshot fallback. |
| `GATE-SEC20-01-05` | Residual Phase-2 clause isolation & `N1`–`N9` index alignment | `100%` of residual stateful/cache clauses tagged `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` in Stage 2. |
| `GATE-SEC20-01-06` | Bilingual structural & normative parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors for fields, error codes, and `[TO_VALIDATE]`. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Adds only this standalone canonical contract and its 1:1 EN/zh-CN mirrors (zero edits to upstream hotspot files).
- **Stage 2 (Follow-up)**: Back-links `phase1-stateless-authorization-ruling-and-adr.md` and applies `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` annotations to `scope-and-revocation-policy.md` and `principal-actor-and-authorization-contract.md`.
