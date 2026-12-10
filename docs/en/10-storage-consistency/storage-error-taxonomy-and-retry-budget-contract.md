---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3227"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "English mirror of Draft / Candidate pure-architecture split 1/1 from PR #3258 (#3227)."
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
    canonical_scope: "Cross-domain StorageError five-class semantic taxonomy, two-tier bounded retry budget, and unsuppressible audit decision contract"
    canonical_scope_id: "consistency-recovery/storage-error-taxonomy-and-retry-budget"
    canonical_scope_keywords:
      - storage-error-taxonomy
      - retry-budget
      - fail-closed
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md"
---

# Cross-Domain StorageError Taxonomy, Retry Budget, and Audit Decision Contract

- Status: **Draft / Candidate** (v1.0.0-draft; unapproved proposed normative target, not final approved SSOT until merged and Owner-approved; GOV-DOC-002 tuple: `decision_status: Draft`, `canonical_status: Candidate`, `normative_status: Normative`)
- Source: [Normative source specification](../../../10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md)
- Source revision: ba502c50504ab5c2ca40969fb43807f6708d3f29
- Scope: Pure-architecture contract for Issue `#3227` (superseding `#3135`; atomic split 1/1 from PR `#3258`), anchored to `origin/release/2026-12-10`; aligns Fail-Closed semantics with A1 (`#3220`), A2 (`#3221`), A3 (`#3223`), and `#3226`. Concrete storage-engine implementations remain in external implementation repositories.

## 1. Error-Folding Boundaries and Pure-Architecture Scope
1. **Logical error-folding boundaries**: Storage adapters across domains `D1`–`D5` expose logical error surfaces (`StorageError`), persisted payload/schema decode boundaries, and background maintenance/forget retry policies (`ForgetT2RetryPolicy`). Lossy flattening across these boundaries is prohibited; unverified aggregate error counts are excluded.
2. **Pure-architecture boundary**: This repository freezes only normative taxonomy, mathematical retry bounds, audit mandates, and machine-checkable gates; concrete storage-engine implementations remain strictly outside this architecture repository.

## 2. Five-Class Mutually Exclusive Semantic Taxonomy
Every storage fault across domains `D1`–`D5` MUST be classified into exactly one of five mutually exclusive semantic classes:
1. **`Transient`**: Cause-proven ephemeral lock/busy contention (`WriteLockBusy`, `CheckpointBusy`, transient `TransactionUnavailable`), cause-proven ephemeral I/O backpressure (strictly distinct from non-busy disk-full/durability I/O faults, which MUST map to `Integrity`), or cause-proven ephemeral read/checkpoint/backend unavailability (transient backend `HistoryUnavailable`). Retry admission for all `Transient` subclasses is governed by the single authoritative rule in Section 3 (Online Tier vs. Background Tier) and Section 3.5 (write-path replay-safety preconditions); any erased, unknown, or indistinguishable cause MUST NOT be classified as `Transient` and MUST Fail-Closed as `Integrity` (`retry_budget = 0`).
2. **`Integrity`**: Structural or data corruption, checksum or digest mismatch, persisted payload decode failure, incomplete/corrupted provenance or history chain, or non-busy storage/I/O write failure jeopardizing durability (`ContentDigestMismatch`, persisted `InvalidSchema`, `ProvenanceIncomplete`, corrupted/truncated `HistoryUnavailable`, storage/I/O or unattributed Fail-Closed `WriteTransactionFailed`).
3. **`Conflict`**: Concurrency, version, idempotency, or publication-state collision (`StaleVersion`, `IdempotencyConflict`, `PublicationStateConflict`, `VersionImmutable`).
4. **`Security`**: Authentication, signature, `PermissionEpoch`, scope boundary, or forget/revocation denial (`PermissionDenied`, `ScopeMismatch`, `Forgotten`, policy-gated `NotFoundOrNotVisible`, policy/forget-redacted `HistoryUnavailable`).
5. **`Invariant`**: Architectural invariant breach, lock-order violation, invalid reference, or invariant-violating write failure (`InvalidReference`, invariant-violating `WriteTransactionFailed`, epoch/witness regression).
- **`HistoryUnavailable`**: MUST be classified by authoritative root cause (`Integrity` for missing/corrupted/truncated lineage or unknown/erased cause, `Security` for policy/forget redaction, `Transient` strictly for cause-proven ephemeral backend/read unavailability admitted under Section 3) and MUST NOT be blindly folded into `Transient`.
- **`WriteTransactionFailed`**: MUST be classified by authoritative root cause rather than folded wholesale into `Invariant`: true architectural invariant or state-machine breaches map to `Invariant`, non-busy storage/I/O, disk-full, or corruption write failures map to `Integrity`, policy/read-only denials map to `Security`, and concurrency/uniqueness collisions map to `Conflict`. When the underlying storage error cause is erased or indistinguishable, adapters MUST NOT downgrade to retryable `Transient` and MUST Fail-Closed as `Integrity` with `retry_budget = 0` (`attempts = 1`) and an unsuppressible `CRITICAL` audit event.
- **`TransactionUnavailable`**: MUST be classified as `Transient` only when the authoritative cause proves ephemeral lock/busy contention. Deterministic initialization failures—including store open, durability-journal setup, engine parameter initialization, and a disabled or unverifiable secure-erasure policy—MUST NOT be treated as transient: secure-erasure policy failure maps to `Security`; other deterministic open/journal/parameter initialization failures map to `Integrity`. If the cause has been erased, is unknown, or cannot be distinguished from deterministic failure, adapters MUST Fail-Closed as `Integrity` with `retry_budget = 0` (`attempts = 1`) and emit an unsuppressible `CRITICAL` audit event; no retry is permitted.
- **`InvalidSchema`**: MUST be disambiguated by provenance. Caller-supplied invalid `ScopeRef` values or parameters map to caller-input `Invariant` with `retry_budget = 0`; persisted JSON decode or stored-scope validation failures map to `Integrity` with `retry_budget = 0` and integrity/audit handling. If provenance is erased, unknown, or indistinguishable, adapters MUST Fail-Closed as `Integrity` with zero retries and unsuppressible `CRITICAL` audit; they MUST NOT guess caller input.

## 3. Two-Tier Bounded Retry Budget and Unsuppressible Audit Contract
1. **Zero-retry & unsuppressible audit classes**: `Integrity`, `Security`, and `Invariant` MUST enforce `retry_budget = 0` and MUST emit an unsuppressible audit event (`unsuppressible_audit = true`) prior to returning Fail-Closed.
2. **Conflict reconciliation**: `Conflict` MUST NOT undergo blind in-place retry; callers MUST perform a fresh `re-read` and `reconcile` against the latest authoritative state.
3. **Transient Online Tier (foreground path) & explicit baseline tightening**: Foreground retries MUST freeze `max_attempts = 3` (1 initial attempt plus at most 2 retries), `initial_delay = 50ms`, `2x` exponential backoff, `max_delay = 250ms` with `±20%` jitter, and end-to-end `total_budget = 1000ms` (inclusive of per-attempt lock wait). Per-attempt lock-wait timeout MUST be clamped to `min(250ms, remaining_budget)` as a per-attempt retry slice so a single `5000ms` wait never breaches the `1000ms` cap. Relative to the `5s baseline` in `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` (§3.3), this `1000ms` total budget is an explicit, declared foreground tightening scoped strictly to online interactive paths (pending Owner approval as a `Draft / Candidate` target, not a silent replacement). Upon budget exhaustion, storage MUST return a non-self-healing error with structured diagnostics, and critical paths MUST abort Fail-Closed. Write and state-transition operations MUST additionally satisfy Section 3.5 before any retry.
4. **Transient Background Tier (local maintenance retry cap only)**: Offline/recovery durability-journal checkpoint/truncation (`#3226`) and `ForgetT2RetryPolicy` MUST share one isolated local maintenance retry baseline: `max_attempts = 5`, `initial_delay = 100ms`, `2x` exponential backoff, `max_delay = 1000ms`, `±20%` jitter, and hard wall-clock ceiling `total_wall_clock_cap = 5000ms` (inclusive of backoff waits and storage execution time), and per-attempt lock-wait timeout `<= min(250ms, remaining_budget)` where `remaining_budget` is the remaining Background Tier `5000ms` budget. This `5000ms` / `max_attempts = 5` budget is exclusively a local maintenance retry cap; it MUST NOT be reused, extended, or interpreted as a B3 convergence budget or B5 recovery-readiness budget. Background Tier budgets MUST remain isolated from the Online Tier `1000ms` budget. On retry exhaustion, or if checkpoint/truncation remains incomplete or reports residual un-truncated journal frames, the engine MUST record structured diagnostics, enter a blocked state, and enter or retain `RestoreFenced`. Neither exhaustion, blocked state, nor `RestoreFenced` establishes recovery readiness. Mutating background operations MUST additionally satisfy Section 3.5 before retry.
5. **Write-path idempotency and replay-safety preconditions**: Before retrying any write or state-transition operation (including `commit_version`, `prepare`, `publish`, `forget`, or any mutating transaction) after a `Transient` fault, the caller or storage layer MUST satisfy at least one of three preconditions: (a) **proven rollback / uncommitted state**—the engine authoritatively confirms the failed attempt rolled back or never entered commit/persistence; (b) **operation-level idempotency key with matching request digest**—the write carries an operation-level idempotency key bound to the canonical request digest and enforces idempotent deduplication (digest mismatch MUST map to `Conflict` / `IdempotencyConflict` with zero blind retries); or (c) **authoritative read-before-replay reconciliation**—the caller reads authoritative committed state prior to replay and skips replay if already committed. Whenever a write's commit outcome is unknown or ambiguous and none of (a)–(c) is satisfied, blind write replay is forbidden (`MUST NOT`); the operation MUST perform authoritative reconciliation first or abort Fail-Closed with structured diagnostics (and enter or retain `RestoreFenced` on fenced background paths).
- **B3 — Owner F derived-index catch-up:** Owner F's catch-up MUST be bounded solely by explicitly configured, finite, positive `max_watermark_lag`. The Storage retry budget and `Transient` retries MUST NOT be reused to satisfy, mask, or extend this bound. F MUST remain a read-only consumer of immutable, one-way `IndexWatermark`-advancement events and MUST NOT callback into, gate, or delay upstream publication.
- **B5 — Owner A offline/restart recovery readiness:** Owner A coordinates recovery readiness only. Readiness MUST require 100% completeness of all applicable recovery evidence within explicitly configured, finite, positive `max_recovery_convergence_duration`. Retry exhaustion, blocked state, and `RestoreFenced` MUST NOT be reported, inferred, or accepted as recovery readiness.

## 4. Anti-Degradation Folding Prohibition
Cross-layer error adapters MUST NOT downgrade or fold `Integrity`, `Security`, or `Invariant` into retryable `Transient` or opaque generic errors. Specifically, mapping persisted JSON/schema decode failures to `TransactionUnavailable` is a Fail-Closed contract violation and MUST be rejected.

## 5. Machine-Checkable Classification and Falsifiable Gate Matrix

| Error Class | Typical Trigger Source | Max Retries | Audit Level | Forbidden Cross-Layer Folding | Required Fail-Closed Decision |
| --- | --- | --- | --- | --- | --- |
| `Transient` | Cause-proven ephemeral lock/busy contention (`WriteLockBusy`, `CheckpointBusy`, transient `TransactionUnavailable`), cause-proven ephemeral I/O backpressure (non-durability), and cause-proven transient backend/read `HistoryUnavailable` | Online `<=2` (`max_attempts=3`, `1000ms`); Bg `<=4` (`max_attempts=5`, `5000ms`); writes require Section 3.5 replay-safety (`0` blind retries on unknown commit outcome) | Structured diagnostic on exhaustion | Unbounded retry; Online/Bg budget commingling; blind write replay on unknown commit outcome | Return non-self-healing error; critical path aborts; Bg checkpoint enters `RestoreFenced` |
| `Integrity` | Digest mismatch, persisted `InvalidSchema`, unknown/erased-cause `TransactionUnavailable` or `InvalidSchema`, deterministic open/journal/parameter initialization failure, persisted decode/schema corruption, non-busy storage/I/O | `0` | Unsuppressible audit (`CRITICAL`) | Folding to `Transient` / `TransactionUnavailable` | Abort Fail-Closed; quarantine/fence affected store |
| `Conflict` | `StaleVersion`, `IdempotencyConflict`, `PublicationStateConflict` | `0` blind retries | Standard conflict telemetry | Blind in-place retry without re-read | Reject write; require `re-read` + authoritative `reconcile` |
| `Security` | `PermissionDenied`, `ScopeMismatch`, disabled/unverifiable secure-erasure policy, `Forgotten`, epoch denial | `0` | Unsuppressible audit (`SECURITY`) | Folding to `Transient` or generic not-found | Deny immediately Fail-Closed; preserve scope/forget fence |
| `Invariant` | Caller-input invalid `ScopeRef`/parameters (`InvalidSchema` provenance), lock-order breach, invariant-violating `WriteTransactionFailed`, epoch regression | `0` | Unsuppressible audit (`CRITICAL`) | Folding to `Transient` or silent swallow | Abort Fail-Closed immediately; block unsafe progression |

### Falsifiable Negative-Boundary Assertions

| Gate ID | Input Precondition | Violation Condition | Expected Fail-Closed Outcome |
| --- | --- | --- | --- |
| `SE-01` | Online `Transient` with `remaining_budget = 180ms` | Attempt configures per-attempt lock-wait timeout `> 180ms` (e.g., `5000ms`) or exceeds `1000ms` | Gate fails; MUST reject any un-clamped attempt with lock-wait `> min(250ms, remaining_budget)` and abort Fail-Closed on exhaustion |
| `SE-02` | Persisted row/event JSON decode failure | Adapter maps failure to `Transient` / `TransactionUnavailable` | Gate fails; MUST surface `Integrity` with `retry_budget = 0` and unsuppressible audit |
| `SE-03` | `Security` or `Invariant` fault on any domain | Retry attempted (`attempts > 1`) or audit event suppressed | Gate fails; MUST abort immediately with `retry_budget = 0` and unsuppressible audit |
| `SE-04` | `Conflict` on version or idempotency key | Caller executes blind in-place retry without `re-read` | Gate fails; MUST reject blind retry and enforce `re-read` + `reconcile` |
| `SE-05` | Background durability-journal checkpoint/truncation (`#3226`) | `max_attempts = 5` or `total_wall_clock_cap = 5000ms` exhausted, or busy contention / incomplete checkpoint / residual journal frames remain | MUST emit structured diagnostic, block progress, and enter/retain `RestoreFenced` |
| `SE-06` | Concurrent Online and Background `Transient` faults | Background retry consumes or extends Online `1000ms` budget | Gate fails; tiers MUST remain strictly isolated (`1000ms` vs `5000ms`) |
| `SE-07` | `HistoryUnavailable` from corrupted/truncated lineage or policy/forget redaction | Adapter blindly folds fault to retryable `Transient` | Gate fails; MUST classify as `Integrity` or `Security` by root cause with `retry_budget = 0` and unsuppressible audit |
| `SE-08` | `WriteTransactionFailed` from non-busy disk-full/I/O fault or erased/indistinguishable cause | Adapter classifies ordinary storage/I/O fault as `Invariant` or downgrades to retryable `Transient` | Gate fails; MUST classify by root cause (`Integrity` for storage/I/O or indistinguishable Fail-Closed fallback; `Invariant` only for architectural breaches) with `retry_budget = 0` and unsuppressible `CRITICAL` audit |
| `SE-09` | Secure-erasure policy is disabled/unverifiable, or store open collapses deterministic open/journal/parameter initialization failure into `TransactionUnavailable` | Adapter treats the error as retryable `Transient` or retries after the cause is known to be deterministic | Gate fails; MUST Fail-Closed with zero retries; classify secure-erasure policy failure as `Security`, other deterministic initialization failure as `Integrity`, and emit unsuppressible audit |
| `SE-10` | `TransactionUnavailable` or `InvalidSchema` has erased, unknown, or indistinguishable root-cause provenance | Adapter guesses `Transient` or caller-input `Invariant`, or performs any retry | Gate fails; MUST use the conservative `Integrity` fallback, `retry_budget = 0`, Fail-Closed, and unsuppressible `CRITICAL` audit |
| `SE-11` | Caller supplies an empty or invalid `ScopeRef`/scope parameter and validation returns `InvalidSchema` | Adapter classifies caller-input validation as persisted-data corruption or retries it | Gate fails; MUST classify as caller-input `Invariant` with zero retries and immediate rejection |
| `SE-12` | Persisted scope JSON decode/validation fails and returns `InvalidSchema` | Adapter classifies persisted-data failure as caller-input `Invariant` or retries it | Gate fails; MUST classify as `Integrity`, apply integrity/audit handling, and enforce zero retries; this remains distinct from `SE-11` |
| `SE-13` | Write or state-transition operation (`commit_version`, `prepare`, `publish`, `forget`) hits a `Transient` fault with unknown commit outcome and no proven rollback, no idempotency key, and no authoritative read/reconciliation | Caller or adapter executes a blind write retry | Gate fails; MUST reject blind write replay and MUST require authoritative read/reconciliation or abort Fail-Closed with structured diagnostics |
| `SE-14` | Write or state-transition operation retries with an operation-level idempotency key after a `Transient` fault, but with a mismatched request digest | Storage silently overwrites, duplicates the mutation, or continues retrying as `Transient` | Gate fails; MUST reject replay as `Conflict` (`IdempotencyConflict`) with `0` blind retries and enforce `re-read` + `reconcile` |
| `SE-15` | Owner F consumes immutable `IndexWatermark`-advancement events with finite positive `max_watermark_lag` | Storage `Transient` retries are reused to satisfy or extend the lag bound, or Owner F gates upstream publication | Gate fails; MUST mark over-bound index data stale and deny freshness-sensitive use; MUST NOT block upstream publication |
| `SE-16` | Background maintenance checkpoint/truncation uses `max_attempts = 5` and `5000ms` | The maintenance cap is reused or extended as B3 convergence or B5 readiness budget, or exhaustion/blocked/`RestoreFenced` is reported as readiness | Gate fails; MUST retain blocked/`RestoreFenced` disposition as applicable; the maintenance cap MUST NOT establish convergence or readiness |
| `SE-17` | Owner A recovery starts with finite positive `max_recovery_convergence_duration` | Readiness is reported before 100% applicable evidence completeness or after the deadline, including on retry exhaustion, blocked state, or `RestoreFenced` | Gate fails; MUST remain not-ready, deny normal traffic, and emit incomplete-evidence/timeout diagnostics until 100% completeness is achieved within the deadline |
