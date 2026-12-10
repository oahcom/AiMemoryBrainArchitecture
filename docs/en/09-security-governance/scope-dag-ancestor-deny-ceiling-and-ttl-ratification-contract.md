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
        - "Issue #3770 (SEC20-03): English mirror of Scope DAG ancestor-deny ceiling and joint D/I TTL ratification contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3770 (SEC20-03); runtime verification remains OPEN/Unverified."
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
    source: "09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner B, D, F"
---

# Scope DAG Exhaustive Ancestor-Deny Ceiling, Pre-Emission Filter & Joint D/I TTL Ratification Contract (SEC20-03)

> Mirror of `09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md` — Source revision: `4c92eac3ed73a3bbdfa7c1405cb69cda2eec537a`
> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3770` / `SEC20-03`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner B, D, F.

## 1. Purpose & Non-Goals

This English mirror reflects the canonical contract formalizing exhaustive ancestor-`Deny` evaluation across multi-parent Scope DAGs, zero-side-channel pre-emission filtering, and joint D/I Tombstone-vs-Backup TTL ratification.

- **In Scope**: DAG evaluator semantics, cycle/depth bounds, pre-emission non-leakage rules, joint D/I TTL ratification receipt, and `GATE-SEC20-03-01..06`.
- **Out of Scope**: Runtime code changes, CI script edits, or invariants beyond `I-01..I-24`.

## 2. `ScopeDagAncestorDenyEvaluatorContractV1`

- **Exhaustive Ancestor Closure**: Enforces `EXHAUSTIVE_ANCESTOR_CLOSURE` and `short_circuit_on_allow: false`; any ancestor `Deny` overrides any sibling/branch `Allow` (`DAG-TT-07`).
- **Cycle Detection & Bounded Traversal**: Tri-color cycle check bounded by `max_dag_depth [TO_VALIDATE]` and `max_ancestor_nodes [TO_VALIDATE]`; violations fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.

## 3. `PreEmissionGraphAuthFilterContractV1`

- **Filter Placement**: Executes at `PRE_EXPANSION_AND_PRE_RANKING` before adjacency expansion, ranking, or context assembly.
- **Zero Side-Channel Exposure**: Never exposes `filtered_count`, denied node IDs, or distinguishable `NOT_FOUND` vs `PERMISSION_DENIED` error codes.

## 4. `JointDITtlRatificationAndRestoreBoundaryV1`

- **Anti-Resurrection Safety Inequality**:
  `tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`
  (`clock_skew_margin_sec [TO_VALIDATE]`, `gc_batch_margin_sec [TO_VALIDATE]`).
- **Dual Ratification**: Requires version-bound joint `Owner D` + `Owner I` signoff.
- **Restore Gate**: Inequality failure returns `ERR_TTL_INEQUALITY_VIOLATION`; missing co-sign returns `ERR_TTL_RATIFICATION_PENDING`.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-03-01..06`)

Anchored strictly to `I-13`, `I-20`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-03-01` | Diamond DAG `Allow` vs ancestor `Deny` (`DAG-TT-07`) | `100%` global `Deny`. |
| `GATE-SEC20-03-02` | Cycle or depth/node overflow | `100%` returns `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `GATE-SEC20-03-03` | Pre-expansion filter & zero `filtered_count` leakage | `0` unauthorized expansions; `0` side-channel leakage. |
| `GATE-SEC20-03-04` | Violated Tombstone-vs-Backup TTL inequality | `100%` returns `ERR_TTL_INEQUALITY_VIOLATION`. |
| `GATE-SEC20-03-05` | Missing `Owner D` or `Owner I` ratification | `100%` returns `ERR_TTL_RATIFICATION_PENDING`. |
| `GATE-SEC20-03-06` | Bilingual parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `scope-and-revocation-policy.md` and `forget-anti-rollback-recovery-addendum.md`.
