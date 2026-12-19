---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Canonical
    canonical_scope: "Memory Context: compaction registration, forget back-reference, and monotonic-read CAS contract"
    canonical_scope_id: "memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract"
    canonical_scope_keywords:
      - memory-context
      - compaction
      - forget-fence
      - monotonic-reads
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md"
    zh-CN: "docs/zh-CN/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md"
---

# Context Compaction Boundary, Forget Back-Reference, and MonotonicReads CAS Contract

- Document ID: G-COMPACTION-BACKREF-CAS-001
- Status: `DRAFT / CANDIDATE` (Issue `#3099`; pending independent Owner review)
- Owner: G — Memory Context (coordinated with C, D, I)
- English mirror: [docs/en/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md](../docs/en/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md)
- Chinese mirror: [docs/zh-CN/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md](../docs/zh-CN/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md)

## 1. Scope, Invariants, and Upstream Folding Registry

This companion specification resolves the three Layer-06 (`06-memory-context/`) architectural boundary gaps tracked in Issue `#3099`: (1) Phase 1 truncation/omission vs. Phase 2 semantic `Compaction` D-registration obligations; (2) deterministic handling and `ContextSnapshotCanonicalization-V1` digest semantics when V1 16-field `ContextEntryVersion` back-references hit a `ForgetFence` or `Tombstone`; and (3) bounded retry configuration and explicit exhaustion error semantics for `MonotonicReads` session high-water CAS contention. It aligns strictly with canonical invariants `I-05`, `I-07`, `I-08`, `I-09`, `I-13`, `I-16`, `I-17`, `I-19`, `I-20`, `I-23`, and `I-24`, introduces zero new invariants, and binds zero physical runtime crates.

To preserve zero file collision with concurrent open pull requests (including `#3242` and `#3363`), direct mechanical folding into the following upstream anchors is deferred until those PRs merge:

- `06-memory-context/context-budget-and-sufficiency.md` §9.3 (`Compaction` D-side registration boundary)
- `06-memory-context/context-versioning.md` §14.7 & §14.7.2 (V1 16-field back-reference & `MonotonicReads` CAS budget)
- `06-memory-context/context-reconciliation.md` §9 (reconciliation & controlled `OMITTED` downgrade semantics)

## 2. Phase 1 Truncation/Omission vs. Phase 2 `Compaction` D-Registration Boundary

To eliminate the contradiction between `context-budget-and-sufficiency.md` §9.3 (mandatory D `ProducerWork` registration for `Compaction`) and `context-versioning.md` §14.7 (deferring `Requirement Graph`, `Overflow Planner`, and `Compact fidelity optimizer` to Phase 2), the registration boundary is normatively partitioned by whether new derived semantic text is synthesized:

| Phase / Operation | Semantic Transformation | D `ProducerWork` & Lineage Registration | Mandatory Safeguards |
| --- | --- | --- | --- |
| Phase 1 `TRUNCATED` / `OMITTED` | Mechanical byte/token prefix truncation or entry omission only; zero newly synthesized prose or summary | **Exempt** (no new derived artifact is persisted in D/G) | Must re-check D `ForgetFence` and I authorization epoch; must surface `TRUNCATED`/`OMITTED` in `ContextCompleteness`; must never mutate canonical memory (`I-07`, `I-08`) |
| Phase 2 Semantic `Compaction` | Synthesizes G-owned derived compacted text, merged summaries, or rewrites (`Compact fidelity optimizer`) | **Mandatory** before visibility: register `ProducerWork` + full transitive source lineage with D (`I-05`, `I-19`, `I-20`) | Final visibility gate must re-verify D `ForgetFence` and I revocation epoch; un-registered compacted artifacts are rejected fail-closed |

When Phase 2 semantic `Compaction` is disabled in Phase 1 deployments, D-registration checks MUST NOT idle-fail on Phase 1 `TRUNCATED`/`OMITTED` entries; once semantic `Compaction` is enabled, bypassing D registration is strictly prohibited.

## 3. V1 16-Field `scope_refs` Back-Reference Hit on `ForgetFence` / `Tombstone`

Because `context-versioning.md` §14.7 freezes `ContextEntryVersion` to 16 fields and forbids inlining `scope_refs`, every read and reconciliation pass MUST resolve `memory_version_id` against authoritative `MemoryVersion` records and verify `context.effective_scope <= entry.scope_refs` (`I-13`). When back-reference resolution fails, handling is deterministically partitioned by failure class:

| Back-Reference Failure Class | Deterministic Read Disposition | Response Completeness & Follow-Up |
| --- | --- | --- |
| Authoritative `MemoryVersion` hit by `ForgetFence` or `Tombstone` (normal erasure/retirement) | **Controlled per-entry `OMITTED` downgrade**: suppress the single entry with `reason_code = FORGET_SUPPRESSED` or `TOMBSTONE_SUPPRESSED` (zero content/existence oracle leakage); remaining scope-verified entries stay readable | Mark response `DEGRADED_FORGET_FILTERED`; enqueue asynchronous reconciliation to publish a new successor `ContextVersion` without mutating historical versions (`I-09`, `I-20`) |
| Authoritative store unreachable, `PolicyGate` unavailable, or integrity corruption (abnormal fault) | **Whole-`ContextVersion` fail-closed rejection**: return `DEPENDENCY_UNAVAILABLE` or `INVARIANT_FATAL`; silent downgrade to `OMITTED` is strictly prohibited | Halt delivery; preserve audit record and retry only within caller budget |

### 3.1 Interaction with `ContextSnapshotCanonicalization-V1` Digest Verification

Read-time `OMITTED` filtering MUST NEVER mutate or recompute the immutable historical `snapshot_digest` recorded when the `ContextVersion` was committed. Verification splits cleanly into two layers:

1. **Stored-Snapshot Integrity (`snapshot_digest`)**: Verified over the immutable committed 16-field `ContextEntryVersion` set prior to read-time forget filtering.
2. **Effective-Delivery View Digest (`effective_delivery_digest`)**: Computed over the post-filter delivered entry view (carrying `omitted_entry_count`, `forget_fence_epoch`, and `reason_code` summary) so Adapter acknowledgement (`I-10`, `I-18`) and audit logs distinguish intact historical storage from forget-filtered delivery views.

## 4. `MonotonicReads` High-Water CAS Bounded Retry Budget and Error Semantics

Aligned with `context-versioning.md` §14.7.3 (`LEASE_WAIT_TIMEOUT`), concurrent reads contending on CAS advancement of the session high-water mark (§14.7.2) MUST enforce two explicit finite configuration bounds:

| Config Key | Type & Bounds | Normative Constraint |
| --- | --- | --- |
| `monotonic_read_cas_max_retries` | `u32`, default `8`, valid range `1..=32` | Maximum CAS re-read/retry attempts per read operation; unbounded spin loops are prohibited |
| `monotonic_read_cas_budget_ms` | `u64`, default `250`, hard-clamped to caller `remaining_budget_ms` | Maximum elapsed wall-clock budget for CAS advancement retries |

When either `monotonic_read_cas_max_retries` or `monotonic_read_cas_budget_ms` (or caller `remaining_budget_ms`) is exhausted, the read path MUST abort immediately without weakening `MonotonicReads` guarantees and return the explicit typed error **`MONOTONIC_READ_CAS_BUDGET_EXHAUSTED`** (mapped to `CONFLICT_RETRYABLE`, carrying `observed_high_water`, `attempts`, and `elapsed_ms` diagnostics with zero protected payload disclosure).

## 5. Falsifiable Verification Gates

- **`Gate-3099-A` (Phase 1 vs. Phase 2 Compaction Registration Gate)**: Phase 1 `TRUNCATED`/`OMITTED` fixtures pass with zero D `ProducerWork` registration calls and explicit `ContextCompleteness` tags; Phase 2 semantic `Compaction` fixtures without D `ProducerWork` + transitive lineage registration are rejected at 100%.
- **`Gate-3099-B` (Forget/Tombstone Back-Reference & Dual-Digest Gate)**: Injecting `ForgetFence`/`Tombstone` on 1 of N entries yields `OMITTED` (`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`) for the targeted entry, preserves remaining N-1 entries, leaves historical `snapshot_digest` unchanged, and emits a valid `effective_delivery_digest` + async reconciliation trigger; injecting store/policy outage triggers 100% fail-closed rejection.
- **`Gate-3099-C` (`MonotonicReads` CAS Budget Exhaustion Gate)**: Under synthetic high-water CAS contention, reads terminate deterministically at `monotonic_read_cas_max_retries` or `monotonic_read_cas_budget_ms` and return `MONOTONIC_READ_CAS_BUDGET_EXHAUSTED` with zero unbounded loops and zero monotonic-read regressions.
