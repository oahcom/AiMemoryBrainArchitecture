
# Memory Operating System — Architecture Research

- Revision: M21 Round 1
- Status: CANDIDATE / TO_VALIDATE
- Audit baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Governing architecture: V3 architecture freeze

## 1. Thesis

No evidence establishes a need for a full Memory OS kernel. Research should focus on a shared resource-control mechanism for bounded compute, retrieval, cache and context capacity across concurrent tasks. It is non-authoritative for Memory identity, lifecycle, Permission, Forget, Context membership, verified reads and Adapter application.

## 2. Findings

### 2.1 Retrieval and Activation

Retrieval finds eligible candidates and reports their evidence and completeness. Activation decides which candidates to recommend, defer, exclude or explicitly recall. Neither transfers canonical authority or final Context membership to the allocator.

### 2.2 Context Budget and Cache Eviction

They may share accounting primitives, not semantics: Context Budget limits semantic coverage; cache eviction reclaims disposable projections. Context reduction follows authorized Context operations. Canonical Memory is never an ordinary cache-reclaim target. A shared ResourceVector is a candidate; a shared eviction state machine is unjustified.

### 2.3 Working Memory and Residency

Working Memory remains a runtime view, not a canonical store. Keep distinct: canonical lifecycle, index generation, cache presence, Working Set membership, Context membership and Adapter application. Evidence does not justify durable global Residency state.

### 2.4 Fairness and Resource Allocation

Research per-principal/task reservations, weighted fair scheduling, minimum floors, bounded borrowing, aging, deadlines, cancellation and safe-stage reclaim. No task may exhaust shared capacity; borrowed capacity must be reclaimable without violating active domain operations.

### 2.5 Authority Precedence

Forget, Permission, Security, Scope and Authority are hard gates independent of resource priority. An allocator grant is not authorization. Stale or unknown authority cannot become usable because resources were reserved.

### 2.6 Resource Classes

Scheduling may distinguish interactive Recall, explicit Recall, Context planning, background refresh, cache reclaim, compaction and maintenance. These are scheduling inputs, not domain permissions.

Before submitting a MemoryResourceRequest, scheduling inputs must be normalized to the RM resource_class enum as follows:

- Interactive Recall and explicit Recall -> interactive_recall.
- Context planning -> context_plan.
- Background refresh -> background_refresh.
- Cache reclaim, compaction and maintenance -> maintenance.

The RM contract accepts only these four resource_class values. Unknown or unmapped resource classes must be rejected; they must not be silently coerced into another class. This mapping does not grant domain permission or change the independent Forget, Permission, Security, Scope or Authority gates.

## 3. Three Alternatives

| Alternative | Description | Assessment |
|---|---|---|
| A | Retain separate F/G resource mechanisms | Current architecture; lowest migration risk |
| B | Shared Runtime Resource Manager; preserve F/G authority | CANDIDATE for shadow evaluation |
| C | Full Memory OS kernel | REJECTED; complexity is unsupported |

### 3.1 Alternative A — Preserve Existing Ownership

Keep policies in existing modules. This minimizes change and preserves authority boundaries, but similar accounting or scheduling may drift.

### 3.2 Alternative B — Shared Resource Manager

Shadow-evaluate an in-process, non-authoritative mechanism for resource ledger, hierarchical budgets, reservations, admission/scheduling, fairness, cancellation and reclaim of disposable projections.

### 3.3 Alternative C — Full Kernel

A kernel adds shared state, coordination and a larger failure domain. No evidence establishes this complexity as necessary; reject it as the current adoption direction.

## 4. Candidate Resource Contract

A narrow prototype may evaluate two conceptual structures.

### 4.1 MemoryResourceRequest

Potential fields: request identity; Principal and Scope references; task class; deadline; freshness requirement; resource-budget vector; minimum reservation; maximum cap; cancellation reference; and references to independently validated Permission and Forget state. None establishes authorization.

### 4.2 ResourceDecision

Outcomes: Grant, Reduce, Defer or Reject. An explanation may include reservation reference, granted resource vector, fairness rationale, and expiry/cancellation conditions. It is not a reusable authorization credential.

## 5. Safety, Failure and Quantitative Evidence

### 5.1 Safety Rules

1. Allocation never overrides Forget or Permission.
2. Context reduction follows Context ownership.
3. Canonical Memory is never an ordinary reclaim target.
4. Reservations do not survive invalidating authority changes.
5. Unknown protected state fails closed.
6. Manager failure cannot silently grant unrestricted capacity.

### 5.2 Failure Behavior

If unavailable, defer or reject protected work unless an explicitly approved bounded fallback exists. F/G independently revalidate applicable authority at protected reads, Context commit and delivery boundaries. Canonical Memory and Context remain recoverable independently of allocator state.

### 5.3 Historical Synthetic Experiment

A fixed-seed synthetic experiment reported 30 tasks, 720 candidates and a 9,000-token budget:

| Strategy | Recall | Precision | Jain fairness | Starvation |
|---|---:|---:|---:|---|
| Direct Top-K | 0.5333 | 0.4741 | 0.8325 | 1 task |
| Rerank+Budget | 0.5417 | 0.2863 | 0.8141 | None |
| Unified RM | 0.5083 | 0.2699 | 0.8554 | None |

Historical median selection latency is TO_VALIDATE. The reported values of 0.324 ms for Unified RM and 0.099 ms for Direct Top-K do not match the corresponding 0.306 ms and 0.095 ms values in prototype-and-benchmarks.md. No shared experiment ID establishes that these figures belong to the same experiment or identifies which values should be authoritative. The latency comparison must therefore remain unvalidated. These are historical synthetic results, not production measurements or grounds to replace the architecture.

## 6. Open Questions

**OQ-01 — Accounting Reuse**

Which F/G accounting responsibilities actually overlap, rather than merely sharing terminology?

**OQ-02 — Failure Isolation**

Can a shared allocator fail independently without weakening authorization, Forget, Context or recovery guarantees?

**OQ-03 — Measurable Benefit**

What minimum fairness or resource-efficiency gain justifies added coordination and maintenance without unacceptable retrieval-quality regression?

## 7. Final Recommendation

| Decision | Status |
|---|---|
| Preserve existing F/G authority | DECIDED |
| Canonical Memory is non-evictable | DECIDED |
| Shared resource accounting | CANDIDATE |
| Shadow-mode evaluation | RECOMMENDED |
| Production Resource Manager | NOT APPROVED |
| Full Memory OS kernel | REJECTED |

Keep the existing architecture. Evaluate a shared mechanism only in shadow mode against measurable quality, fairness, latency and failure-isolation criteria.
