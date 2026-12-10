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
        - "Issue #3771 (SEC20-04): Phase 1 Policy-Domain Permission Epoch Monotonic Ledger & Strict Exact-Match Verifier Contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3771 (SEC20-04); runtime conformance remains OPEN/Unverified."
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
    source: null
    en: "docs/en/09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner D, F, G"
---

# Phase 1 Policy-Domain Permission Epoch Monotonic Ledger & Strict Exact-Match Verifier Contract (SEC20-04)

> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3771` / `SEC20-04`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner D, F, G.
> **Upstream Anchor**: `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-07`, `DG-OPEN-01`, `ADV-10`).

## 1. Purpose & Non-Goals

This contract freezes the monotonic `permission_epoch` ledger per `policy_domain_id`, strict exact-match verification semantics with fail-closed regression/outage handling, and cross-domain isolation boundaries for Phase 1.

- **In Scope**: Monotonic CAS ledger record, exact-match verifier error codes, cross-domain isolation, and `GATE-SEC20-04-01..06`.
- **Out of Scope**: Runtime storage/verifier implementation, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `PolicyDomainEpochLedgerRecordV1`

- **Atomic Unit-Step CAS**: Epoch transitions MUST execute via atomic compare-and-swap `expected -> expected + 1` (strict step size `1`; skipping numbers or decrementing is forbidden).
- **Durability Before Visibility**: A new epoch MUST NOT become externally visible or signable until WAL `fsync` or Quorum commit acknowledgement succeeds.
- **Anti-Regression Hash Chain**: Each ledger record persists `policy_domain_id`, `high_water_mark_epoch`, and `previous_epoch_digest` so crash recovery or stale replica replay immediately detects any epoch rollback.

## 3. `StrictEpochExactMatchVerifierV1`

Verifiers MUST enforce the strict equality `proof_epoch == authoritative_current_epoch`:

- `proof_epoch < authoritative_current_epoch` -> `DENY_STALE_EPOCH`
- `proof_epoch > authoritative_current_epoch` -> `DENY_FUTURE_EPOCH`
- Store returns an epoch below local observed `high_water_mark_epoch` -> `DENY_EPOCH_REGRESSION`
- Authoritative epoch store unreachable or exceeds `epoch_lookup_timeout_ms [TO_VALIDATE]` -> `DENY_EPOCH_STORE_UNAVAILABLE`
- **Zero Positive Caching in Phase 1**: `positive_cache_max_ttl_ms: 0` (eliminating stale-token acceptance windows after revocation).

## 4. `CrossDomainEpochIsolationContractV1`

- Every `policy_domain_id` owns an independent lock stripe and key namespace.
- Incrementing `domain_A`'s `permission_epoch` MUST cause `0%` false denials for valid credentials scoped to `domain_B`.
- Sharing an unpartitioned global counter across unrelated policy domains is strictly prohibited.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-04-01..06`)

Anchored strictly to `I-13`, `I-16`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-04-01` | Concurrent CAS increment stress test | `0` lost updates, `0` non-unit skips, `0` rollbacks. |
| `GATE-SEC20-04-02` | Stale credential after revocation commit (`ADV-10`) | `100%` returns `DENY_STALE_EPOCH`. |
| `GATE-SEC20-04-03` | Forged future epoch (`proof_epoch > current`) | `100%` returns `DENY_FUTURE_EPOCH`. |
| `GATE-SEC20-04-04` | Simulated replica rollback / store outage | `100%` returns `DENY_EPOCH_REGRESSION` / `DENY_EPOCH_STORE_UNAVAILABLE`. |
| `GATE-SEC20-04-05` | High-frequency `domain_A` epoch flips vs `domain_B` traffic | `0%` cross-domain false denial on `domain_B`. |
| `GATE-SEC20-04-06` | Bilingual structural & normative parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-07` / `DG-OPEN-01`, `ADV-10`).
