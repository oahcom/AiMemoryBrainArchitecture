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
        - "Issue #3770 (SEC20-03): Scope DAG Exhaustive Ancestor-Deny Ceiling, Pre-Emission Filter & Joint D/I TTL Ratification Contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3770 (SEC20-03); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Scope DAG exhaustive ancestor-deny ceiling, pre-emission filter, and joint D/I TTL ratification contract"
    canonical_scope_id: "security-governance/scope-dag-ancestor-deny-ceiling-ttl-ratification"
    canonical_scope_keywords:
      - "scope-dag-ancestor-deny"
      - "pre-emission-filter"
      - "tombstone-backup-ttl"
      - "joint-d-i-ratification"
      - "sec20-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner B, D, F"
---

# Scope DAG Exhaustive Ancestor-Deny Ceiling, Pre-Emission Filter & Joint D/I TTL Ratification Contract (SEC20-03)

> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3770` / `SEC20-03`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner B, D, F.
> **Upstream Anchors**: `09-security-governance/scope-and-revocation-policy.md` (§2.1/§2.2, `DAG-TT-07`), `09-security-governance/forget-anti-rollback-recovery-addendum.md`.

## 1. Purpose & Non-Goals

This contract formalizes exhaustive ancestor-`Deny` evaluation across multi-parent Scope DAGs, zero-side-channel pre-emission filtering, and the anti-resurrection Tombstone-vs-Backup TTL inequality with mandatory dual Owner D/I ratification.

- **In Scope**: DAG evaluator semantics, cycle/depth bounds, pre-emission non-leakage rules, joint D/I TTL ratification receipt, and `GATE-SEC20-03-01..06`.
- **Out of Scope**: Runtime graph/storage code, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `ScopeDagAncestorDenyEvaluatorContractV1`

- **Exhaustive Ancestor Closure**: Evaluators MUST enforce `EXHAUSTIVE_ANCESTOR_CLOSURE` with `short_circuit_on_allow: false`. In any diamond or multi-parent DAG (`DAG-TT-07`), an `Allow` along one ancestor branch MUST NOT short-circuit evaluation; any ancestor resolving to `Deny` mandates a global `Deny` ceiling (forbid-overrides semantics).
- **Cycle Detection & Bounded Traversal**: Evaluators MUST run tri-color cycle detection bounded by `max_dag_depth [TO_VALIDATE]` and `max_ancestor_nodes [TO_VALIDATE]`. Encountering any cycle or bound exceedance MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.

## 3. `PreEmissionGraphAuthFilterContractV1`

- **Filter Placement**: Scope authorization MUST execute at `PRE_EXPANSION_AND_PRE_RANKING`—strictly prior to graph adjacency expansion, relevance scoring, ranking, or context assembly.
- **Zero Existence-Oracle Side Channel**: Responses and caller-visible telemetry MUST NOT expose `filtered_count`, denied node IDs, or distinguishable error codes separating `NOT_FOUND` from `PERMISSION_DENIED`.

## 4. `JointDITtlRatificationAndRestoreBoundaryV1`

- **Anti-Resurrection Safety Inequality**:
  `tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`
  (where default `clock_skew_margin_sec [TO_VALIDATE]` and `gc_batch_margin_sec [TO_VALIDATE]` require empirical calibration).
- **Mandatory Dual Ratification Receipt**: Effective TTL configurations MUST carry a version-bound joint ratification receipt co-signed by both `Owner D` and `Owner I`.
- **Restore & Snapshot Import Gate**: Any restore or snapshot import MUST fail closed with `ERR_TTL_INEQUALITY_VIOLATION` if the safety inequality is broken, or `ERR_TTL_RATIFICATION_PENDING` if either Owner D or Owner I signature is absent.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-03-01..06`)

Anchored strictly to `I-13`, `I-20`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-03-01` | Diamond DAG with one `Allow` parent and one `Deny` ancestor (`DAG-TT-07`) | `100%` global `Deny` (`short_circuit_on_allow: false`). |
| `GATE-SEC20-03-02` | Cycle injection or depth/node-cap overflow | `100%` terminates fail-closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `GATE-SEC20-03-03` | Pre-expansion filtering & zero existence-oracle leakage | `0` unauthorized nodes expanded/ranked; `0` `filtered_count` exposure. |
| `GATE-SEC20-03-04` | Restore/import under violated Tombstone-vs-Backup TTL inequality | `100%` blocked with `ERR_TTL_INEQUALITY_VIOLATION`. |
| `GATE-SEC20-03-05` | TTL config missing `Owner D` or `Owner I` co-signature | `100%` blocked with `ERR_TTL_RATIFICATION_PENDING`. |
| `GATE-SEC20-03-06` | Bilingual structural & normative parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `scope-and-revocation-policy.md` (§2.1/§2.2) and `forget-anti-rollback-recovery-addendum.md` joint ratification table.
