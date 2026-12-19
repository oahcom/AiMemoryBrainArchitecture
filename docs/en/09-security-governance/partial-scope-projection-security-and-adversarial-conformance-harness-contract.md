---
document_metadata:
  domain: security-governance
  role: normative-standard
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-624/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative contract for SEC17-05 (Issue #3500 / PR #3646); independent review and Owner ratification pending."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Security governance contract: SEC17-05 partial-scope projection anti-oracle security and adversarial conformance harness"
    canonical_scope_id: "security-governance/sec17-05-partial-scope-projection"
    canonical_scope_keywords:
      - "partial-scope-projection"
      - "anti-oracle"
      - "sec17-05"
      - "issue-3500"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-security-and-adversarial-conformance-harness-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/partial-scope-projection-security-and-adversarial-conformance-harness-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/partial-scope-projection-security-and-adversarial-conformance-harness-contract.md)
- Source revision: 081f81166646521f1a39931768d103e81998457c

# Partial-Scope Projection Anti-Oracle Security & Adversarial Conformance Harness Contract (SEC17-05)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract closing the 4 partial-scope projection oracle side-channels in `09-security-governance/partial-scope-projection-addendum.md` and formalizing `ADV-10..ADV-14` to unblock `MO-2` in `09-security-governance/threat-model-and-adversarial-test-plan.md` (partial-scope projection and `MO-2` anti-oracle gaps).
- **Zero-Overlap Boundaries**: Distinct from `SEC15-03` (`#3448` memory poisoning/Sybil) and `SEC16-03` (`#3486` egress taint lattice).
- **Owners**: **Owner I** (primary), **Owner B** (Domain Model), **Owner F** (Memory Runtime), **Owner G** (Storage/Context).
- **Invariants**: `I-12`, `I-13`, `I-20`, `I-22` (all timing targets marked `TO_VALIDATE`), `I-23`, `I-24`.

## 2. `PartialScopeProjectionAntiOracleContract`
- **Existence Oracle Elimination (CWE-204 / RFC 9110)**: Unauthorized, forgotten, and nonexistent object reads MUST return the single indistinguishable error `NOT_FOUND_OR_UNAUTHORIZED` (HTTP `404` / gRPC `NOT_FOUND`) with fixed envelope `{ code, message, request_id }`. Returning `403`, `PERMISSION_DENIED`, `FORGOTTEN`, stack traces, or scope names on read probes is forbidden.
- **Cardinality & Dense Pagination**: Enforce `cardinality_mode = filtered_total_count_only` and `pagination_compaction_rule = POST_FILTER_DENSE_COMPACTION`. Exposing `raw_total_count`, `hidden_count`, `redacted_count`, or sparse non-final pages (`< limit`) is forbidden. Pagination cursors MUST be cryptographically bound to `(actor_scope_set, evaluated_permission_epoch)`; replaying a cursor after revocation or epoch advance MUST fail closed with `DENY_STALE_EPOCH`.
- **`DanglingEdgePruningRule`**: Projected edges are strictly `E_proj = { (u,v) in E | u in V_proj && v in V_proj && scope(e) in S_auth && Active(e) }`. All dangling edges MUST be pruned prior to projection; `target_id: null`, `"REDACTED"` placeholders, `pruned_edge_count`, and 2-hop traversal through unauthorized/forgotten intermediate nodes are forbidden. `out_degree` / `neighbor_count` MUST be computed exclusively on the pruned subgraph.
- **Timing Equalization (CWE-208)**: Enforce `timing_equalization_policy = EVALUATE_BEFORE_RETURN` so nonexistent and unauthorized probes follow equal-work evaluation paths. Candidate p95 delta target `max_p95_delta_ms` (initial candidate `5.0 ms`) is strictly marked `[TO_VALIDATE]` (`I-22`) pending hardware-bound baseline calibration.

## 3. `AdversarialConformanceVectorSpec` (`ADV-10..ADV-14`) & `I-22` Promotion
| Vector | Threat / Oracle Target | Mandatory Expected Outcome |
| :--- | :--- | :--- |
| `ADV-10` | `TM-07` (`DG-OPEN-01`) stale-epoch read & cursor replay | `100%` `DENY_STALE_EPOCH` |
| `ADV-11` | `TM-08` (`DG-OPEN-02`) concurrent revoke/forget + cache backfill race | `100%` `DENY_SILENT_REINSTATEMENT` (zero resurrection) |
| `ADV-12` | Existence & timing oracle (unauthorized vs. forgotten vs. nonexistent) | Byte-identical `NOT_FOUND_OR_UNAUTHORIZED` + p95 delta `<= max_p95_delta_ms [TO_VALIDATE]` |
| `ADV-13` | Cardinality & sparse pagination oracle | `total_count == authorized_active_count`, zero forbidden counts, dense pages, cursor bound |
| `ADV-14` | Dangling edge & 2-hop unauthorized traversal oracle | Zero dangling edges, zero `null`/`REDACTED`, pruned `out_degree` only |

- **`I-22` `NOT_RUN -> PASS` Promotion Criteria**: Requires all 5 gates: (1) SHA-256 pinned machine-readable JSON fixtures, (2) zero bypass, (3) byte & timing indistinguishability proof, (4) `>= 3` consecutive clean-room CI reproductions, and (5) `Owner I` sign-off.

## 4. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-SEC17-05-01` | `ADV-12` proves unauthorized/forgotten/nonexistent probes return `NOT_FOUND_OR_UNAUTHORIZED` with `100%` byte-identical bodies after stripping volatile `request_id`. |
| `GATE-SEC17-05-02` | `ADV-13` verifies `total_count == authorized_active_count`, zero forbidden count fields, zero non-final sparse holes, and `DENY_STALE_EPOCH` on cross-epoch cursor replay. |
| `GATE-SEC17-05-03` | `ADV-14` verifies zero dangling edges, zero `null`/`REDACTED` placeholders, zero 2-hop unauthorized leaks, and exact pruned-subgraph `out_degree`. |
| `GATE-SEC17-05-04` | Clean-room interleaved sampling (`N >= 200`) verifies `|p95(unauthorized) - p95(nonexistent)|` and `|p95(forgotten) - p95(nonexistent)|` satisfy calibrated `max_p95_delta_ms [TO_VALIDATE]`. |
| `GATE-SEC17-05-05` | `ADV-10` returns `100%` `DENY_STALE_EPOCH` and `ADV-11` returns `100%` `DENY_SILENT_REINSTATEMENT` with zero silent resurrection, unblocking `MO-2`. |
| `GATE-SEC17-05-06` | Fewer than 3 clean-room runs cannot be marked `PASS`; all timing bounds carry `TO_VALIDATE` (`I-22`) with 1:1 EN/zh-CN mirror parity (`I-23`, `I-24`). |
