---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3742; Owner acceptance and executable verification remain pending."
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
    canonical_scope: "Normative design contract for retrieval freshness-wait deadline, stale-channel lag disclosure, and end-to-end synchronization class guarantees (Issue #3742 / Wave SR24-06)"
    canonical_scope_id: "memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee"
    canonical_scope_keywords:
      - freshness-wait
      - stale-channel-lag
      - sync-class-matrix
      - anti-false-complete
      - forget-fence-linearizable
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
---

# Retrieval Freshness-Wait Deadline, Stale-Channel Lag Disclosure & End-to-End Synchronization Class Guarantee Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners F, D, E, G, A, and I)
- Source: [Normative source specification](../../../05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md)
- Source revision: 8c31abcd51abfa21e25bc7d4d0eff1c58b0c8fd5
- Tracking issue: `#3742` (`Wave SR24-06`, Owner F; co-signers D / E / G / A / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `01-system-architecture/data-flows.md` (`§6 L218-231`, `§12 L304-309`), `05-memory-runtime/runtime-scheduling.md` (`§13 L113-114`), and `05-memory-runtime/runtime-overview.md` (`§18 L145-146`, `L153/168/215`) are deferred to a follow-up PR. Orthogonal to `SR18-02` (`#3440`), `SR21-06` (`#3519`), and `SR23-05` (`#3604`); aligned with `SR24-03` (`#3739`) on `completeness_verdict` and dual-dimension lag fields. Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and External Standards

This specification formalizes bounded freshness-wait negotiation, per-channel/per-partition lag disclosure with anti-false-`COMPLETE` enforcement, and the 4-class End-to-End Synchronization Class Matrix with non-negotiable security-fence exceptions.

- **Invariants enforced:**
  - `I-05`: Retrieval responses MUST NOT suppress or mask stale-partition lag behind aggregate or max watermarks.
  - `I-13`: Owner I `PermissionEpoch` verification MUST remain `SYNC_STRONG_LINEARIZABLE` across all retrieval paths.
  - `I-15`: `estimated_lag_ms` MUST derive exclusively from `recorded_at` timestamps and MUST NOT conflate `occurred_at`.
  - `I-17`: `completeness_verdict` MUST align with `SR24-03` and downgrade to `PARTIAL_STALE_WATERMARK` whenever any required channel lags.
  - `I-20`: Owner D `ForgetFenceGeneration` MUST remain `SYNC_STRONG_LINEARIZABLE` at admission and pre-response checks.
  - `I-22`: All default wait budgets, execution reserves, and staleness thresholds MUST carry `[TO_VALIDATE]`.
  - `I-23` / `I-24`: Bilingual mirrors and normative identifiers MUST remain 1:1:1 synchronized.

- **External authoritative references:**
  - Google Cloud Spanner: [Timestamp Bounds](https://docs.cloud.google.com/spanner/docs/timestamp-bounds); CockroachDB: [Follower Reads](https://docs.cockroachlabs.com/docs/stable/follower-reads) and [`AS OF SYSTEM TIME`](https://docs.cockroachlabs.com/docs/stable/as-of-system-time).
  - Terry et al.: [Session Guarantees (PDIS 1994)](https://classes.cs.uchicago.edu/archive/2026/spring/23380-1/papers/terry_sessionguarantees.pdf), [Bayou (SOSP 1995)](https://www.cs.utexas.edu/~lorenzo/corsi/cs380d/papers/p172-terry.pdf), [Pileus (SOSP 2013)](https://www.cs.yale.edu/homes/mahesh/papers/pileus-sosp2013.pdf); Bailis et al. (VLDB 2012): [PBS](http://www.vldb.org/pvldb/vol5/p776_peterbailis_vldb2012.pdf).

## 2. `FreshnessWaitNegotiationContract`

1. **Dual-capped wait budget**: The effective wait budget MUST be bounded by `effective_wait_budget_ms <= min(wait_for_fence_budget_ms, max_freshness_wait_ms, remaining_request_deadline_ms - min_execution_reserve_ms)` (all defaults tagged `[TO_VALIDATE]`, `I-22`). Unbounded blocking that causes head-of-line queue exhaustion MUST NOT be permitted.
2. **Wait outcomes**: Freshness wait MUST terminate in one of four states: `SATISFIED_IMMEDIATE`, `SATISFIED_AFTER_WAIT`, `TIMED_OUT_PARTIAL_LAG`, or `FENCE_UNREACHABLE_FAIL_CLOSED`.
3. **Strict-class restriction**: `SYNC_STRONG_LINEARIZABLE` requests MUST NOT be configured with `RETURN_PARTIAL_WITH_EXACT_LAG`; timeout MUST fail closed with `ERR_FRESHNESS_WAIT_TIMEOUT_STRICT`.

## 3. `PerChannelFreshnessAndCompletenessDisclosure`

1. **Per-channel / per-partition disclosure**: Every retrieval response MUST disclose per required channel and partition: `channel_applied_cursor`, `required_cursor`, `cursor_lag_commits`, `estimated_lag_ms` (derived from `recorded_at`, `I-15`), `watermark_lag_basis` (`CONTIGUOUS_PREFIX_EXACT` or `UNVERIFIED_NON_CONTIGUOUS`), `channel_status`, and `freshness_satisfied`.
2. **Anti-false-`COMPLETE` rule (aligned with `SR24-03`)**: `completeness_verdict` MUST use `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`. Whenever any required channel/partition has `cursor_lag_commits > 0` or `watermark_lag_basis != CONTIGUOUS_PREFIX_EXACT`, the runtime MUST NOT emit `COMPLETE` even if `top-k` is full and MUST emit `PARTIAL_STALE_WATERMARK` without masking lagging partitions behind max or average watermarks.

## 4. End-to-End Synchronization Class Matrix & Security Exceptions

1. **Four typed synchronization classes**: The 10 flows in `data-flows.md` §6 MUST map to `SYNC_STRONG_LINEARIZABLE`, `SYNC_SESSION_RYW`, `SYNC_BOUNDED_STALENESS`, or `SYNC_EVENTUAL_DERIVED`.
2. **Non-negotiable security exceptions**: Regardless of outer retrieval sync class, `ForgetFenceGeneration` (Owner D / `I-20`) and `PermissionEpoch` (Owner I / `I-13`) MUST remain permanently locked to `SYNC_STRONG_LINEARIZABLE` at all admission and pre-response checkpoints and MUST NOT downgrade to eventual consistency. The Forget flow (`data-flows.md` L231) MUST split into `Fence Activation` (`SYNC_STRONG_LINEARIZABLE`) and `Physical Cleanup` (`SYNC_EVENTUAL_DERIVED`).

## 5. Fail-Closed Error Codes & Falsifiable Acceptance Gates

| Error Code | Trigger Condition | Mandatory Disposition |
| --- | --- | --- |
| `ERR_FRESHNESS_WAIT_TIMEOUT_STRICT` | `SYNC_STRONG_LINEARIZABLE` or `FAIL_CLOSED_REJECT` wait expires | Fail-closed reject; disclose cursors and wait duration |
| `ERR_FRESHNESS_WAIT_BUDGET_INVALID` | Wait budget invalid or remaining deadline below `min_execution_reserve_ms` | Reject request immediately |
| `ERR_WATERMARK_NON_CONTIGUOUS_OR_UNVERIFIABLE` | Channel watermark has cursor hole or is incomparable | Fail-closed block |
| `ERR_SYNC_CLASS_POLICY_VIOLATION` | Attempt to downgrade security fence or P0 strong flow to eventual | Permanent reject |
| `ERR_FORGET_FENCE_UNREACHABLE_FAIL_CLOSED` | Cannot verify `ForgetFenceGeneration` with D before enqueue/response | Fail-closed intercept; zero memory leak |
| `ERR_PERMISSION_EPOCH_UNREACHABLE_FAIL_CLOSED` | Cannot verify `PermissionEpoch` with I or revoked during wait | Fail-closed intercept; zero count leak |

- `GATE-SR24-06-01`: Bounded wait cap & non-HOL-blocking load test MUST clip oversized wait hints and leave parallel `SYNC_EVENTUAL_DERIVED` probes unblocked.
- `GATE-SR24-06-02`: Anti-false-`COMPLETE` chaos gate MUST emit `PARTIAL_STALE_WATERMARK` when vector projection lags by 1 commit despite full `top_k`.
- `GATE-SR24-06-03`: Multi-partition lag masking gate MUST disclose Partition-2 lag (`5` commits) when Partitions 0 and 1 are caught up.
- `GATE-SR24-06-04`: Wait-catchup vs timeout fork state-machine test MUST guarantee zero timed-out candidates leak into Working Set or cache.
- `GATE-SR24-06-05`: Non-downgradeable security exception gate MUST suppress 100% of mid-flight forgotten/revoked items or fail closed if D/I is unreachable.
- `GATE-SR24-06-06`: Bilingual EN/ZH-CN mirror parity, `SR24-03` enum alignment, and `[TO_VALIDATE]` conformance (`I-22`/`I-23`/`I-24`).
