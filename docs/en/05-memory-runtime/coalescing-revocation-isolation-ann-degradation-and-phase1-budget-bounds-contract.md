---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract"
    canonical_scope_id: "memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md"
---

# Coalescing Revocation Isolation, ANN Degradation, and Phase-1 Budget Bounds Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md](../../../05-memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md)
- Source revision: e6e6305979be9c638b9c0de0fd727c4802568294

## 1. Scope and Normative Authority

This standalone normative contract closes Layer-05 architecture gaps for request coalescing revocation isolation, deterministic cache publication on CAS conflict, non-leaking ANN exact-path degradation, and Phase-1 Local-first (`12-16 GB` RAM/VRAM) finite positive budget bounds. Planned Stage-2 back-link anchors: `05-memory-runtime/runtime-scheduling.md` (§7, §14, §16), `05-memory-runtime/working-set-and-cache.md` (§11, §13, §18), and `05-memory-runtime/retrieval-engine.md` (§6, §9, §14).

## 2. Single-Waiter Local Detachment During Request Coalescing

1. When a coalesced request group contains multiple waiters sharing an in-flight retrieval and one waiter undergoes session closure or permission revocation (`I-13`, `I-20`), the runtime MUST perform **single-waiter local detachment** rather than cancelling the shared upstream execution.
2. The detached waiter MUST immediately fail closed with revocation/cancellation error, MUST receive zero shared result payloads, and MUST NOT trigger or populate any `Working Set` fill.
3. Remaining authorized waiters in the same coalescing group MUST continue receiving the shared execution without cross-session denial of service.
4. Shared in-flight work MUST be cancelled if and only if the count of remaining authorized waiters drops to `0`.

## 3. Cache Fill Publication Gate Deterministic CAS Conflict Discard

1. Under the `Cache Fill Publication Gate` (§18), publishing a computed fill into the cache MUST use a single atomic compare-and-swap (CAS) guarded by the active `PermissionEpoch` and `ForgetFence` generation.
2. On CAS conflict (stale epoch, advanced forget fence, or concurrent invalidation), the fill MUST be **deterministically discarded** (`max_cas_retries = 0`); unbounded or spin-loop CAS retries are strictly prohibited.
3. A discarded fill MUST NOT overwrite newer invalidation tombstones or re-expose deleted/revoked memory objects.

## 4. Non-Leaking ANN Exact-Path Degradation Completeness Truth Table

When ANN index lookup degrades to exact-path scanning under `candidate_budget` or `wall_clock_deadline` exhaustion, `Completeness` reporting MUST NOT reveal whether unauthorized or forgotten records existed beyond the scan boundary (zero side-channel count oracle):

| Scan Outcome | Authorized Hits Returned | Exhaustion Condition (`candidate_budget` or `wall_clock_deadline`) | Normative `Completeness` Value | Forbidden Side-Channel Disclosure |
| :--- | :--- | :--- | :--- | :--- |
| Full authorized scan | `0` | Not exhausted | `empty_complete` | Must not expose filtered unauthorized count |
| Full authorized scan | `>= 1` | Not exhausted | `complete` | Must not expose filtered unauthorized count |
| Truncated scan | `0` | Exhausted | `partial` | Must not distinguish "0 unauthorized" from ">0 unauthorized" |
| Truncated scan | `>= 1` | Exhausted | `partial` | Must not report skipped unauthorized cardinality |

## 5. Phase-1 Local-First Finite Positive Budget Bounds (`12-16 GB` RAM/VRAM)

Zero, negative, or unbounded (`null` / `INF`) defaults for runtime queues, concurrency, TTL, graph traversal, or deadlines are strictly prohibited in Phase-1 Local-first profiles (`I-22`):

| Parameter | Normative Finite Positive Bounds | Invalid Values (Fail-Closed Rejection) |
| :--- | :--- | :--- |
| `max_queue_depth` | `1 <= max_queue_depth <= 256` | `<= 0`, unbounded |
| `max_concurrent_recalls` | `1 <= max_concurrent_recalls <= 16` | `<= 0`, unbounded |
| `max_non_restricted_ttl` | `1s <= max_non_restricted_ttl <= 300s` | `<= 0s`, unbounded (Restricted/Secret remain `0s`) |
| `graph_max_depth` | `1 <= graph_max_depth <= 3` | `<= 0`, `> 3`, unbounded |
| `candidate_budget` | `1 <= candidate_budget <= 1000` | `<= 0`, unbounded |
| `wall_clock_deadline` | `10ms <= wall_clock_deadline <= 5000ms` | `< 10ms`, `<= 0ms`, unbounded |

## 6. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-L05-3098-01` | Coalescing revocation detaches only the revoked waiter (0 payload, 0 `Working Set` fill); remaining authorized waiters succeed; shared work cancels iff authorized waiters == `0`. |
| `GATE-L05-3098-02` | `Cache Fill Publication Gate` enforces `max_cas_retries = 0` and deterministically discards stale fills on CAS conflict. |
| `GATE-L05-3098-03` | ANN exact-path degradation emits `empty_complete` vs `partial` strictly per Section 4 truth table with 0 unauthorized-cardinality leakage. |
| `GATE-L05-3098-04` | Configuration validation rejects `0`, negative, or unbounded values outside Section 5 Phase-1 finite positive bounds before runtime admission. |
