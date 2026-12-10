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
        - "Issue #3771 (SEC20-04): English mirror of Phase 1 policy-domain permission epoch monotonicity contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3771 (SEC20-04); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Phase 1 policy-domain permission epoch monotonic ledger, strict exact-match verifier, and cross-domain isolation"
    canonical_scope_id: "security-governance/phase1-policy-domain-permission-epoch-monotonicity"
    canonical_scope_keywords:
      - "permission-epoch"
      - "monotonic-cas-ledger"
      - "strict-exact-match"
      - "cross-domain-isolation"
      - "sec20-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner D, F, G"
---

# Phase 1 Policy-Domain Permission Epoch Monotonic Ledger & Strict Exact-Match Verifier Contract (SEC20-04)

> Mirror of `09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md` — Source revision: `11fe2562ede98dd6857bfbaf28e8105a80b7cb6e`
> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3771` / `SEC20-04`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner D, F, G.

## 1. Purpose & Non-Goals

This English mirror reflects the canonical contract freezing per-domain monotonic `permission_epoch` ledgers, strict exact-match verification, and cross-domain epoch isolation for Phase 1.

- **In Scope**: Monotonic CAS ledger record, exact-match verifier error codes, cross-domain isolation, and `GATE-SEC20-04-01..06`.
- **Out of Scope**: Runtime code changes, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `PolicyDomainEpochLedgerRecordV1`

- **Atomic Unit-Step CAS**: Strictly `expected -> expected + 1` (zero skips or rollbacks).
- **Durability Before Visibility**: WAL `fsync` or Quorum confirmation MUST precede external visibility.
- **Anti-Regression Hash Chain**: Persists `high_water_mark_epoch` and `previous_epoch_digest` to detect rollback on crash recovery or replica replay.

## 3. `StrictEpochExactMatchVerifierV1`

Enforces `proof_epoch == authoritative_current_epoch`:

- `proof_epoch < current` -> `DENY_STALE_EPOCH`
- `proof_epoch > current` -> `DENY_FUTURE_EPOCH`
- Observed rollback below `high_water_mark_epoch` -> `DENY_EPOCH_REGRESSION`
- Store unreachable or exceeds `epoch_lookup_timeout_ms [TO_VALIDATE]` -> `DENY_EPOCH_STORE_UNAVAILABLE`
- **Zero Positive Caching**: `positive_cache_max_ttl_ms: 0`.

## 4. `CrossDomainEpochIsolationContractV1`

Each `policy_domain_id` owns an independent lock stripe and key namespace; `domain_A` increments cause `0%` false denials on `domain_B`. Unpartitioned global epoch counters are forbidden.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-04-01..06`)

Anchored strictly to `I-13`, `I-16`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-04-01` | Concurrent CAS increment stress | `0` lost updates, skips, or rollbacks. |
| `GATE-SEC20-04-02` | Stale credential post-revocation (`ADV-10`) | `100%` returns `DENY_STALE_EPOCH`. |
| `GATE-SEC20-04-03` | Forged future epoch | `100%` returns `DENY_FUTURE_EPOCH`. |
| `GATE-SEC20-04-04` | Replica rollback / store outage | `100%` returns `DENY_EPOCH_REGRESSION` / `DENY_EPOCH_STORE_UNAVAILABLE`. |
| `GATE-SEC20-04-05` | `domain_A` flips vs `domain_B` requests | `0%` cross-domain false denial. |
| `GATE-SEC20-04-06` | Bilingual parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-07` / `DG-OPEN-01`, `ADV-10`).
