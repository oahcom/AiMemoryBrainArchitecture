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
      last_verification_note: "English mirror for Issue #3770 pinned to root blob 7390250bb2f4c606456c451591c2fd115994d422; Owner adjudication and runtime verification pending."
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
- Source revision: 7390250bb2f4c606456c451591c2fd115994d422
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner B/D/F (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3770` (`SEC20-03`); invariants `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/scope-and-revocation-policy.md`, `09-security-governance/forget-anti-rollback-recovery-addendum.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `SEC20-03` normative gaps for Issue `#3770` on baseline `origin/release/2026-12-11 @ 88ec0983d` (originating from `origin/release/2026-12-10 @ acf223d17`, including `3f63f546a` / `#3463`; invariants `I-13`, `I-20`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`, zero `I-25`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs (Stage 2 backlinks to `scope-and-revocation-policy.md` and `forget-anti-rollback-recovery-addendum.md` are deferred until concurrent open PRs settle).

- **Non-overlap boundary**: Does not duplicate SEC12-02 (Global Forget derived inventory & `GlobalCompletionEnvelope_v2`). Focuses exclusively on exhaustive Scope DAG ancestor-deny closure evaluation, pre-emission/pre-ranking graph authorization filtering without existence side-channels, and formal D/I joint ratification of the tombstone vs backup TTL anti-resurrection inequality.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/scope-and-revocation-policy.md` (L90–96): establishes §2.1 pre-emission filter and §2.2 `DAG-TT-07` ancestor `Deny` ceiling (`SCOPE_DENIED` across single-path and multi-parent diamond DAGs), but lacks full evaluation algorithm semantics, cycle/depth error codes, and anti-existence side-channel constraints.
- `09-security-governance/forget-anti-rollback-recovery-addendum.md` (L158–175): `tombstone_retention_ttl > max_backup_retention_ttl` remains `Pending Joint D/I Ratification`, lacking formal dual-signature ratification receipt schema and recovery-time violation blocking semantics.

## 2. Production Failure Modes Prevented

1. **FM-01 (Diamond DAG short-circuit on `Allow`)**: Evaluator returns `Allow` as soon as one parent path permits access, bypassing an explicit `Deny` on another ancestor path (violates `DAG-TT-07`/`I-13`).
2. **FM-02 (Cycle or unbounded DAG traversal DoS)**: Cyclic scope inheritance causes infinite recursion or unbounded stack/CPU exhaustion without fail-closed termination.
3. **FM-03 (Post-ranking filtering or `filtered_count` existence side-channel)**: Unauthorized nodes influence ranking scores or leak existence via `filtered_count` / distinct error codes (violates `I-13`).
4. **FM-04 (Backup restore resurrecting expired tombstones)**: Restoring a backup older than `tombstone_retention_ttl` without joint D/I TTL ratification resurrects forgotten data (violates `I-20`).

## 3. Normative Field-Level Contracts

### 3.1 `ScopeDagAncestorDenyEvaluatorContractV1`

Evaluation MUST enforce `EXHAUSTIVE_ANCESTOR_CLOSURE` and `short_circuit_on_allow: false`: even if one ancestor path in a diamond or multi-parent DAG returns `Allow`, all ancestor closures MUST be traversed, and any ancestor `Deny` MUST yield global `Deny` (aligned with AWS SCP / Cedar forbid-overrides).

Three-color cycle detection (`WHITE`/`GRAY`/`BLACK`) and bounded traversal MUST be enforced (`max_dag_depth [TO_VALIDATE]`, `max_ancestor_nodes [TO_VALIDATE]` per `I-22`); any cycle or bound exceedance MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.

| Field | Type / Value | Normative Requirement |
| --- | --- | --- |
| `evaluation_mode` | `EXHAUSTIVE_ANCESTOR_CLOSURE` | Fixed; evaluator MUST traverse the complete ancestor closure of `target_scope_id`. |
| `short_circuit_on_allow` | `false` | Fixed; evaluator MUST NOT terminate early upon encountering an `Allow` path. |
| `cycle_detection` | `THREE_COLOR_DFS` (`WHITE`/`GRAY`/`BLACK`) | Encountering a `GRAY` ancestor edge MUST immediately abort with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `max_dag_depth` | `u32 [TO_VALIDATE]` | Depth strictly exceeding bound MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `max_ancestor_nodes` | `u32 [TO_VALIDATE]` | Visited ancestor count strictly exceeding bound MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `internal_reason_code` | `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` / `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | Internal audit reason only; direct point operations map ancestor deny to `SCOPE_DENIED` (`DAG-TT-07`), while graph pre-emission suppresses it under §3.2. |

### 3.2 `PreEmissionGraphAuthFilterContractV1`

Filtering MUST enforce `PRE_EXPANSION_AND_PRE_RANKING`: scope filtering MUST execute prior to graph adjacency expansion, scoring/ranking, and context assembly, independently authorizing edges, endpoint objects, expanded evidence/provenance references, and derived aggregates.

Exposing `filtered_count`, denied node IDs, or distinct error codes distinguishing `not found` vs `unauthorized` to callers MUST NOT occur, preventing existence-inference side-channels (`I-13`). Internal diagnostic counters MAY be recorded only in privileged audit telemetry inaccessible to callers.

| Field | Type / Value | Normative Requirement |
| --- | --- | --- |
| `filter_stage` | `PRE_EXPANSION_AND_PRE_RANKING` | Fixed; unauthorized nodes and edges MUST be pruned before expansion, scoring, or context assembly. |
| `expose_filtered_count` | `false` | Fixed; caller responses and caller-visible logs MUST NOT include `filtered_count`. |
| `expose_denied_ids` | `false` | Fixed; caller responses MUST NOT include denied node/edge IDs or ancestor-deny diagnostics. |
| `caller_error_uniformity` | `OPAQUE_NOT_FOUND_OR_EMPTY` | Fixed; nonexistent and unauthorized targets MUST produce indistinguishable caller-facing responses. |

### 3.3 `JointDITtlRatificationAndRestoreBoundaryV1`

Anti-resurrection inequality MUST hold: `tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`, where `clock_skew_margin_sec > 0 [TO_VALIDATE]` and `gc_batch_margin_sec > 0 [TO_VALIDATE]` (per `I-22`), ensuring strict `tombstone_retention_ttl_sec > max_backup_retention_ttl_sec` (`forget-anti-rollback-recovery-addendum.md` L162).

Dual-signature ratification (`Owner D` and `Owner I` co-signed and bound to active `effective_version` and `policy_digest_sha256`) MUST be present; prior to restore or snapshot import, finite-positive bound violations or inequality violations MUST return `ERR_TTL_INEQUALITY_VIOLATION`, and missing, single-party, or version-mismatched joint ratification receipts MUST return `ERR_TTL_RATIFICATION_PENDING` (`I-20`).

| Field | Type / Value | Normative Requirement |
| --- | --- | --- |
| `ratification_id` | `string` (immutable UUID/ID) | Unique identifier for the D/I joint ratification receipt. |
| `effective_version` | `string` | Active policy version bound by both signatures; mismatch MUST return `ERR_TTL_RATIFICATION_PENDING`. |
| `tombstone_retention_ttl_sec` | `u64` (`> 0`) | Finite positive tombstone retention horizon; zero/missing/unbounded MUST return `ERR_TTL_INEQUALITY_VIOLATION`. |
| `max_backup_retention_ttl_sec` | `u64` (`> 0`) | Finite positive backup retention ceiling; zero/missing/unbounded MUST return `ERR_TTL_INEQUALITY_VIOLATION`. |
| `clock_skew_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | Positive clock-skew safety margin (`I-22`). |
| `gc_batch_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | Positive tombstone GC/compaction batch margin (`I-22`). |
| `owner_d_signature` | `string` (non-empty) | Mandatory `Owner D` co-signature; absence MUST return `ERR_TTL_RATIFICATION_PENDING`. |
| `owner_i_signature` | `string` (non-empty) | Mandatory `Owner I` co-signature; absence MUST return `ERR_TTL_RATIFICATION_PENDING`. |
| `policy_digest_sha256` | `hex64` | Digest of canonical TTL policy payload signed by both `Owner D` and `Owner I`. |

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

| Error Code | Boundary | Trigger Condition |
| --- | --- | --- |
| `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | Evaluator / Direct & Graph | Cycle detected (`GRAY` edge) or `max_dag_depth` / `max_ancestor_nodes` exceeded. |
| `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` | Internal Evaluator Audit | Any ancestor path in the Scope DAG carries explicit `Deny`; maps to `SCOPE_DENIED` (`DAG-TT-07`) or opaque filter drop (§3.2). |
| `ERR_TTL_INEQUALITY_VIOLATION` | Restore / Snapshot Import | Non-positive/unbounded TTL or `tombstone_retention_ttl_sec < max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`. |
| `ERR_TTL_RATIFICATION_PENDING` | Restore / Snapshot Import | Missing, single-party, invalid, or version-mismatched `Owner D` / `Owner I` joint ratification receipt. |

1. **`GATE-SEC20-03-01`**: In a diamond DAG with one `Allow` parent path and one `Deny` ancestor path, evaluator 100% rules `Deny` (verifies `short_circuit_on_allow: false` and `DAG-TT-07`).
2. **`GATE-SEC20-03-02`**: Injecting cyclic or over-depth/over-node DAGs 100% terminates fail-closed and returns `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.
3. **`GATE-SEC20-03-03`**: Unauthorized nodes are stripped before graph expansion and ranking, with zero `filtered_count`, denied-ID, or differential error-code leakage in caller responses or caller-facing logs.
4. **`GATE-SEC20-03-04`**: When `tombstone_retention_ttl_sec` violates the anti-resurrection inequality (including equality `<= max_backup_retention_ttl_sec` or non-positive bounds), restore entrypoint 100% returns `ERR_TTL_INEQUALITY_VIOLATION`.
5. **`GATE-SEC20-03-05`**: TTL configuration missing either `Owner D` or `Owner I` signature (or bound to a stale `effective_version`) is blocked and returns `ERR_TTL_RATIFICATION_PENDING`.
6. **`GATE-SEC20-03-06`**: Root, EN, and ZH-CN specs, RFC 2119 verbs, error codes, and `[TO_VALIDATE]` markers achieve 100% parity (`I-23`/`I-24`).

## 5. External Authoritative References

- [AWS Organizations: SCP Evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)
- [AWS IAM: Policy Evaluation Logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cedar Policy Syntax & Forbid-Overrides Semantics](https://docs.cedarpolicy.com/policies/syntax-policy.html)
- [Cedar (arXiv:2403.04651v2)](https://arxiv.org/html/2403.04651v2)
- [OASIS XACML 3.0 Core Specification](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)
- [NIST SP 800-162: ABAC Guide](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-162.pdf)
- [Apache Cassandra: Tombstones & Compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html)
