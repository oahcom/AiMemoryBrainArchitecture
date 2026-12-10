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
        - "Issue #3768 (SEC20-01): English mirror of Phase 1 stateless request authorization enforcement contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3768 (SEC20-01); runtime verification remains OPEN/Unverified."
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
    source: "09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner A, B, D, F"
---

# Phase 1 Stateless Request Authorization Envelope, N9 Pre-Commit Recheck & Phase-2 Clause Isolation Contract (SEC20-01)

> Mirror of `09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md` — Source revision: `708330acdc57350ccfbb16b943475b923f1c281c`
> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3768` / `SEC20-01`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner A, B, D, F.

## 1. Purpose & Non-Goals

This English mirror reflects the canonical contract operationalizing Phase 1 stateless request-level authorization (`N1`–`N9`) without modifying runtime code. It freezes `Phase1StatelessRequestAuthEnvelopeV1`, `PreCommitDisclosureRecheckGuardV1`, and `ResidualPhase2ClauseProhibitionRuleV1`.

- **In Scope**: Normative envelopes, fail-closed error semantics, Phase-2 clause isolation rules, and falsifiable conformance gates (`GATE-SEC20-01-01..06`).
- **Out of Scope**: Runtime code changes, CI script edits, or adding any invariant beyond `I-01..I-24`.

## 2. `Phase1StatelessRequestAuthEnvelopeV1`

Every inbound request MUST instantiate a fresh `Phase1StatelessRequestAuthEnvelopeV1` bound strictly to a single request lifecycle.

- **One-Way Finite State Machine**: `UNBOUND -> VALIDATED | REJECTED` (irreversible; zero cross-request reuse or reset).
- **Mandatory Non-Persistence Invariants**:
  - `forbid_serialization: true` (`ERR_AUTH_ENVELOPE_SERIALIZATION_FORBIDDEN` on any serialization attempt).
  - `destroy_on_request_terminal: true` (zeroize and discard at request terminal state).
  - `positive_auth_cache_ttl_ms: 0` (zero positive authorization caching in Phase 1).
- **Zero Cross-Request Inheritance**: No inheritance of `principal_id`, `actor_claims`, group memberships, or `scope_grants` from thread-local storage, pooled connections, or memory caches.

## 3. `PreCommitDisclosureRecheckGuardV1` (`N9` Gate)

Before any memory fragment or derived context enters response assembly or commit output:

- **Consistency Mode**: `consistency_mode: STRONG_AUTHORITATIVE_LIVE`.
- **Zero Staleness Tolerance**: `epoch_delta_tolerance: 0`; any post-retrieval revocation or epoch bump triggers `FAIL_CLOSED_DENY` (`ERR_N9_PRECOMMIT_RECHECK_DENIED`).
- **Outage & Timeout Semantics**: Exceeding `recheck_timeout_ms [TO_VALIDATE]` or authority unreachability triggers `FAIL_CLOSED_DENY` (`ERR_N9_AUTHORITY_UNAVAILABLE`) with zero partial disclosure.

## 4. `ResidualPhase2ClauseProhibitionRuleV1`

Residual stateful session or cache clauses in `09-security-governance/scope-and-revocation-policy.md` and `09-security-governance/principal-actor-and-authorization-contract.md` are non-operative in Phase 1:

- **Isolation Tag**: MUST be annotated `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` in Stage 2 and mapped 1:1 to `N1`–`N9`.
- **Conflict Precedence**: This contract and `phase1-stateless-authorization-ruling-and-adr.md` take unconditional precedence for Phase 1.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-01-01..06`)

Anchored strictly to `I-13`, `I-16`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-01-01` | Pooled-connection cross-request isolation (`N1`–`N4`) | `0%` state leakage across consecutive requests. |
| `GATE-SEC20-01-02` | Envelope non-serialization (`forbid_serialization: true`) | `100%` rejected with `ERR_AUTH_ENVELOPE_SERIALIZATION_FORBIDDEN`. |
| `GATE-SEC20-01-03` | `N9` post-retrieval revocation race (`epoch_delta_tolerance: 0`) | `100%` `FAIL_CLOSED_DENY` with `0` leaked fragments. |
| `GATE-SEC20-01-04` | Policy authority outage/timeout during `N9` recheck | `100%` `FAIL_CLOSED_DENY` (`ERR_N9_AUTHORITY_UNAVAILABLE`). |
| `GATE-SEC20-01-05` | Residual Phase-2 clause isolation & `N1`–`N9` alignment | `100%` tagged `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` in Stage 2. |
| `GATE-SEC20-01-06` | Bilingual parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `phase1-stateless-authorization-ruling-and-adr.md` and annotate residual Phase-2 clauses in `scope-and-revocation-policy.md` and `principal-actor-and-authorization-contract.md`.
