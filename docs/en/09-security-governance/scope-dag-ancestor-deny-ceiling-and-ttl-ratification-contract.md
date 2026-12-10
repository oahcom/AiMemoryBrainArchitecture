---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner B/D/F (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-467/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3770 pinned to root blob 4712eac345126ca7f9cab36bbacd95319800c070; Owner adjudication and runtime verification pending."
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
    canonical_scope: "scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_id: "security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_keywords:
      - "sec20-03"
      - "scope-dag"
      - "ancestor-deny"
      - "ttl-ratification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
---

# Scope DAG Exhaustive Ancestor-Deny Ceiling, Pre-Emission Filter, and Joint D/I TTL Ratification Contract

- Source: [Normative source specification](../../../09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md)
- Source revision: 4712eac345126ca7f9cab36bbacd95319800c070
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner B/D/F (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3770` (`SEC20-03`); invariants `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/scope-and-revocation-policy.md`, `09-security-governance/forget-anti-rollback-recovery-addendum.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `SEC20-03` normative gaps for Issue `#3770` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-13`, `I-20`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate SEC12-02 (Global Forget derived inventory & GlobalCompletionEnvelope_v2). Focuses exclusively on exhaustive Scope DAG ancestor-deny closure evaluation, pre-emission/pre-ranking graph authorization filtering without existence side-channels, and formal D/I joint ratification of the tombstone vs backup TTL anti-resurrection inequality.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/scope-and-revocation-policy.md` (L91–103): establishes §2.1 pre-emission filter and §2.2 `DAG-TT-07` ancestor `Deny` ceiling (single-path and multi-parent diamond DAGs), but lacks full evaluation algorithm semantics, cycle/depth error codes, and anti-existence side-channel constraints.
- `09-security-governance/forget-anti-rollback-recovery-addendum.md` (L155–177): `tombstone_retention_ttl > max_backup_retention_ttl` remains `Pending Joint D/I Ratification`, lacking formal ratification receipt schema and recovery-time violation blocking semantics.

## 2. Production Failure Modes Prevented

1. **FM-01 (Diamond DAG short-circuit on `Allow`)**: Evaluator returns `Allow` as soon as one parent path permits access, bypassing an explicit `Deny` on another ancestor path (violates `DAG-TT-07`/`I-13`).
2. **FM-02 (Cycle or unbounded DAG traversal DoS)**: Cyclic scope inheritance causes infinite recursion or unbounded stack/CPU exhaustion without fail-closed termination.
3. **FM-03 (Post-ranking filtering or `filtered_count` existence side-channel)**: Unauthorized nodes influence ranking scores or leak existence via `filtered_count` / distinct error codes (violates `I-13`).
4. **FM-04 (Backup restore resurrecting expired tombstones)**: Restoring a backup older than `tombstone_retention_ttl` without joint D/I TTL ratification resurrects forgotten data (violates `I-20`).

## 3. Normative Field-Level Contracts

### 3.1 `ScopeDagAncestorDenyEvaluatorContractV1`

Evaluation MUST enforce `EXHAUSTIVE_ANCESTOR_CLOSURE` and `short_circuit_on_allow: false`: even if one ancestor path in a diamond or multi-parent DAG returns `Allow`, all ancestor closures MUST be traversed, and any ancestor `Deny` MUST yield global `Deny` (aligned with AWS SCP / Cedar forbid-overrides).

Three-color cycle detection and bounded traversal MUST be enforced (`max_dag_depth [TO_VALIDATE]`, `max_ancestor_nodes [TO_VALIDATE]` per `I-22`); any cycle or bound exceedance MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.

### 3.2 `PreEmissionGraphAuthFilterContractV1`

Filtering MUST enforce `PRE_EXPANSION_AND_PRE_RANKING`: scope filtering MUST execute prior to graph adjacency expansion, scoring/ranking, and context assembly.

Exposing `filtered_count`, denied node IDs, or distinct error codes distinguishing `not found` vs `unauthorized` to callers MUST NOT occur, preventing existence-inference side-channels (`I-13`).

### 3.3 `JointDITtlRatificationAndRestoreBoundaryV1`

Anti-resurrection inequality MUST hold: `tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec` (default margin values marked `[TO_VALIDATE]` per `I-22`).

Dual-signature ratification (`Owner D` and `Owner I` co-signed and bound to active version) MUST be present; prior to restore or snapshot import, inequality violation MUST return `ERR_TTL_INEQUALITY_VIOLATION`, and missing joint ratification receipt MUST return `ERR_TTL_RATIFICATION_PENDING` (`I-20`).

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`, `ERR_TTL_INEQUALITY_VIOLATION`, `ERR_TTL_RATIFICATION_PENDING`, `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES`

1. **`GATE-SEC20-03-01`**: In a diamond DAG with one Allow parent path and one Deny ancestor path, evaluator 100% rules Deny (verifies short_circuit_on_allow: false and DAG-TT-07).
2. **`GATE-SEC20-03-02`**: Injecting cyclic or over-depth DAGs 100% terminates and returns ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED.
3. **`GATE-SEC20-03-03`**: Unauthorized nodes are stripped before graph expansion and ranking, with zero filtered_count leakage in responses or caller-facing logs.
4. **`GATE-SEC20-03-04`**: When tombstone_retention_ttl_sec violates the anti-resurrection inequality, restore entrypoint 100% returns ERR_TTL_INEQUALITY_VIOLATION.
5. **`GATE-SEC20-03-05`**: TTL configuration missing either Owner D or Owner I signature is blocked and returns ERR_TTL_RATIFICATION_PENDING.
6. **`GATE-SEC20-03-06`**: EN/ZH-CN spec, error codes, and [TO_VALIDATE] markers achieve 100% parity (I-23/I-24).

## 5. External Authoritative References

- [AWS Organizations: SCP Evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)
- [AWS IAM: Policy Evaluation Logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cedar Policy Syntax & Forbid-Overrides Semantics](https://docs.cedarpolicy.com/policies/syntax-policy.html)
- [Cedar (arXiv:2403.04651v2)](https://arxiv.org/html/2403.04651v2)
- [OASIS XACML 3.0 Core Specification](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)
- [NIST SP 800-162: ABAC Guide](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-162.pdf)
- [Apache Cassandra: Tombstones & Compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html)
