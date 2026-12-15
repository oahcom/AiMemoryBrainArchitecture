---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3121 (Fence-Aware retrieval/activation, cache anti-resurrection, Working Set total-order, 10/15 bilingual exemption register)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence for #3121 on release/2026-12-10; downstream Rust implementation and conformance tests remain unexecuted."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Runtime convergence SSOT for Fence-aware retrieval/activation, cache anti-resurrection, Working Set total ordering, and 10/15 Phase 1 bilingual exemption register (#3121)"
    canonical_scope_id: "memory-runtime/fence-aware-retrieval-cache-convergence"
    canonical_scope_keywords:
      - "forget-fence"
      - "watermark"
      - "working-set-cache"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md"
---
# Fence-Aware Retrieval, Activation, and Cache Convergence Contract
- Source: [Normative source specification](../../../05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md)
- Source revision: c48aa8d9d03e851f6105586fc622896d699f99ca
> **Pure-Architecture Convergence SSOT (`05-memory-runtime`, Owner F).** Converges `#3121` (aligned with `#3222`, `#3223`, `#3228`) on `release/2026-12-10`. Docs-only contract: zero changes to `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
## 1. Authority Boundaries and Cross-Contract Alignment (`#3121`)
- **Owner F (`05-memory-runtime`)** owns runtime retrieval orchestration, activation policy execution, Working Set assembly, and local cache enforcement; **Owner D (`03-memory-brain`)** is the sole authority for `CanonicalCommitCursor`, `ForgetFenceGeneration`, `forgetFenceCurrentnessProof`, and canonical lifecycle state; **Owner I (`09-security-governance`)** owns `PermissionEpoch` and revocation; **Owner E (`04-memory-compiler`)** owns gap-free `commit_watermark` handoff (`#3120`); **Owner G (`06-memory-context`)** owns `ContextVersion`; **Owner H (`08-bmcp-protocol`)** owns transport/session binding. Linked invariants: `I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`.
- **Four-Axis Watermark (`#3222`):** `IndexWatermark` is the four-axis authoritative monotonic tuple `(applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)` strictly separated from local `index_generation` / `VectorWatermark.verified_generation`; advancing any watermark axis **MUST NOT** be treated as Forget proof. Candidate `MemoryVersion` eligibility **MUST** verify against bound `applied_fence_cursor` and `applied_lifecycle_cursor`; single-axis regression fails closed.
- **Linearized Snapshot & `RESTORE_FENCED` (`#3223`):** Protected reads **MUST** bind `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` in one read-transaction snapshot and emit **0 plaintext bytes** unless `RestoreGatePhase == RestoreActivated` with current D/I proofs; otherwise fail closed with `RESTORE_FENCED`.
- **Vector Scan Ceiling (`#3228`):** Every vector partition scan **MUST** enforce `max_scan_docs` (`default = 4096`, `min = 1`, `hard_max = 16384`); exceeding it **MUST** fail closed with `SCAN_LIMIT_EXCEEDED` (silent truncation prohibited).
- **Phase-A / Phase-B Decoupling:** This PR delivers Phase-A Runtime SSOT Convergence (`Part of #3121`) and `phase-3.8.1` §1.3 doc-only landing closure without touching `05-memory-runtime/README.md` (`PENDING_PHASE_B` post-`#3046`). Full closure of `#3121` requires Phase-B README sync and downstream executable acceptance (`NOT RUN`).
## 2. Fence-Aware Retrieval and Activation State Machine (`#3121`)
### 2.1 Six-State Lifecycle and Bounded-Retry Invariants
Runtime retrieval and activation **MUST** execute strictly through six ordered states: `REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`.
- **Unified Bounded Replan Cap & Fresh Snapshot Re-Acquisition (SSOT-5 / `#4246`):** Aligned with `SR20-03` (`CP-1..CP-6`) and `SEC17-03` (orthogonal 4-state channel FSM) and bound to `SR23-05` (`CanonicalReadSnapshotHandleV1`, `30s` non-renewable cap), the single unified retry/replan ceiling is **`max_replan_attempts = 2`** (valid range `0..=2`, retiring prior `max_retries = 3` / `0..=5`). An aborted or expired `CanonicalReadSnapshotHandleV1` MUST NEVER be reused: every `SUPPRESS_AND_REPLAN` retry **MUST** discard the prior handle, re-enter at `FENCE_RESOLVED` with strictly non-regressing monotonic bounds (`next.fence_epoch >= prev.fence_epoch` and component-wise `next.watermark >= prev.watermark` across all four authoritative axes), and acquire a fresh valid `CanonicalReadSnapshotHandleV1`; exhaustion MUST terminate with disposition `FAIL_CLOSED_CANCEL` and canonical error code `STALE_FENCE` (carrying `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` or `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED` when applicable).
- **Anti-Silent-Swallow Rule:** Returning an empty Working Set `[]` on missing/unavailable watermark, stale or unverified Forget Fence, `RESTORE_FENCED`, `SCAN_LIMIT_EXCEEDED`, or retry-budget exhaustion is strictly **PROHIBITED** (`MUST NOT`). All failure paths **MUST** fail closed with a deterministic `SCREAMING_SNAKE_CASE` error code.
### 2.2 Complete State Transition Table (Zero Undefined Cells)
| Current State | Success Event | Watermark Missing / Lagging | Fence Advance / Mismatch / `UNKNOWN` | `RESTORE_FENCED` | `SCAN_LIMIT_EXCEEDED` | Retry Budget Exhausted | Deadline Exceeded |
|---|---|---|---|---|---|---|---|
| `REQUEST_ACCEPTED` | Valid scope, auth, preflight pass -> `FENCE_RESOLVED` | Fail-closed `INVALID_WATERMARK_HINT` (pre-bind: reject malformed/regressing caller watermark hint) | Fail-closed `INVALID_FENCE_HINT` (pre-bind: reject malformed/regressing caller fence hint) | Fail-closed `RESTORE_FENCED` | Fail-closed `INVALID_SCAN_BOUND` (if `max_scan_docs` outside `1..=16384`) | Fail-closed `INVALID_RETRY_CONFIG` (if `max_replan_attempts` outside `0..=2`) | Fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_RESOLVED` | D returns `VALID` `ForgetFenceGeneration` & I returns `PermissionEpoch` -> `WATERMARK_BOUND` | Fail-closed `WATERMARK_UNAVAILABLE` (cannot proceed without authoritative watermark) | If `retry < max_replan_attempts` and non-regressing -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Fail-closed `RESTORE_FENCED` | Fail-closed `SCAN_LIMIT_EXCEEDED` (pre-check rejection) | Fail-closed `STALE_FENCE` | Fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `WATERMARK_BOUND` | Four-axis `IndexWatermark` bound to `SnapshotId` without gap -> `CANDIDATES_FETCHED` | Fail-closed `WATERMARK_UNAVAILABLE` (never substitute `[]` or local `index_generation`) | If `retry < max_replan_attempts` and non-regressing -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Fail-closed `RESTORE_FENCED` | Fail-closed `SCAN_LIMIT_EXCEEDED` | Fail-closed `STALE_FENCE` | Fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `CANDIDATES_FETCHED` | All partitions fetched within `max_scan_docs` & `SnapshotId` -> `FENCE_VERIFIED` | Fail-closed `WATERMARK_UNAVAILABLE` (partial/missing partition watermark) | Mid-read/multi-page Fence advance: discard partial batch; if `retry < max_replan_attempts` -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Discard partial batch; fail-closed `RESTORE_FENCED` | Discard partial batch; fail-closed `SCAN_LIMIT_EXCEEDED` | Discard partial batch; fail-closed `STALE_FENCE` | Discard partial batch; fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_VERIFIED` | D re-verification `VALID`, zero fenced/revoked items, deterministic sort complete -> `WORKING_SET_RETURNED` | Fail-closed `WATERMARK_UNAVAILABLE` (watermark regressed or lost) | Fence advanced or proof `INVALID`/`UNKNOWN`: discard candidates; if `retry < max_replan_attempts` -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Discard candidates; fail-closed `RESTORE_FENCED` | Fail-closed `SCAN_LIMIT_EXCEEDED` | Discard candidates; fail-closed `STALE_FENCE` | Discard candidates; fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `WORKING_SET_RETURNED` | Terminal immutable handoff to Owner G / caller | Terminal (immutable; no post-return mutation) | Terminal (late Fence change invalidates cache/future reads, never mutates emitted response) | Terminal (subsequent reads gated by `RESTORE_FENCED`) | Terminal | Terminal | Terminal |
## 3. Cache Read-Path and Backfill Anti-Resurrection Invariants (`#3121`)
1. **Read-Path Admission Invariant:** Every working-set or retrieval cache hit **MUST** satisfy all four conditions simultaneously: (a) `entry.fence_epoch >= resolved_fence_epoch` (with D-authoritative currentness status `VALID`, never inferred from numeric order alone); (b) `entry.permission_epoch == resolved_permission_epoch`; (c) `RestoreGatePhase == RestoreActivated`; (d) `entry.watermark` is component-wise `>=` the request's required four-axis watermark floor.
2. **Stale-Entry Eviction Invariant:** Any cached entry failing `entry.fence_epoch >= resolved_fence_epoch` or any of the conditions above **MUST** be treated as a cache miss, **MUST NOT** be returned to the caller, and **MUST** be immediately evicted/quarantined from the local cache.
3. **Backfill Anti-Resurrection Invariant:** Responses produced under a lower `fence_epoch` (`response.fence_epoch < current_resolved_fence_epoch`), or lacking both `WATERMARK_BOUND` confirmation and `FENCE_VERIFIED` (`VALID`) status, **MUST NOT** backfill, populate, or refresh the local working-set cache.
4. **Coalescing Isolation Invariant:** In-flight request coalescing **MUST NOT** share results across differing `(resolved_fence_epoch, resolved_permission_epoch, scope_digest, max_scan_docs)` tuples.
## 4. Deterministic Working Set Total-Order Tie-Breaker (`#3121`)
When transitioning `FENCE_VERIFIED -> WORKING_SET_RETURNED`, Owner F **MUST** sort all surviving eligible candidates using a deterministic total-order comparator with five lexicographical keys (eliminating floating-point drift and non-deterministic map iteration):
| Priority | Key | Direction | Canonical Representation & Rule |
|---|---|---|---|
| 1 | `admission_tier` | Ascending | Closed enum rank: `P0_HARD (0) < P1_CORE (1) < P2_SUPPORTING (2) < P3_OPTIONAL (3)`. |
| 2 | `quantized_relevance_score_bp` | Descending | Fixed-point integer basis points `0..=10000` (half-to-even quantization before sorting; raw IEEE-754 floats **MUST NOT** be used directly as sort keys). |
| 3 | `canonical_commit_seq` | Descending | Owner D monotonic canonical commit sequence (more recent canonical commit wins ties). |
| 4 | `memory_id` | Ascending | Canonical UTF-8 byte-order lexicographical comparison. |
| 5 | `memory_version_id` | Ascending | Canonical UTF-8 byte-order lexicographical comparison (guarantees strict total order with zero remaining ties). |
## 5. Honest Metadata Alignment, `phase-3.8.1` §1.3 Closure, and 10/15 Bilingual Exemption Register (`#3121`)
### 5.1 Metadata Contradiction Reconciliation (`#3116` Closed-Enum Alignment)
`05-memory-runtime/README.md` currently records `decision_status: "Approved"` + `normative_status: "Normative"` alongside `verification_status: "Unverified"` + `canonical_status: "Candidate"` + `AUTHORED_INDEX`. Under `#3116`'s closed-enum governance rules:
- Directory navigation indexes **MUST** be classified as `role: "index"`, `normative_status: "Informative"`, `canonical_status: "Non-Canonical"`, and **MUST NOT** carry machine-stamped `decision_status: "Approved"` without verified current-version approval provenance.
- Because `05-memory-runtime/README.md` is currently locked by in-flight PR `#3046`, **this PR does NOT modify `05-memory-runtime/README.md`**; it records the authoritative Phase-B reconciliation target here while explicitly keeping `#3121`'s README metadata and 10/15 exemption acceptance item **OPEN (`PENDING_PHASE_B` post-`#3046`)**, and records `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` (and `.zh-CN.md`) §1.3 documentation-only repository-landing closure in place.
### 5.2 Per-File Audit Table for the 10/15 Unimported Historical Candidates (Phase 1 Bilingual Exemptions)
`05-memory-runtime/README.md:88` records `5/15 source-backed root candidates` (the 5 restored bilingual core docs: `activation-policy-engine.md`, `retrieval-engine.md`, `runtime-overview.md`, `runtime-scheduling.md`, `working-set-and-cache.md`). Per `14-ai-development/work-items/AID-2026-107/evidence.md` (source branch `session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`), the exact 10 remaining historical files were never imported into `05-memory-runtime/` on `release/2026-12-09`. Each file is audited below as having **0 residual normative clauses** in the active tree and is registered as a `Non-Normative` Phase 1 bilingual exemption:
| Exemption ID | Historical File (`session-f-memory-runtime@1908ce4d...`) | Source Blob SHA | `AID-2026-107` Classification | Active Tree (`release/2026-12-09`) & Residual Clauses | Phase 1 Disposition |
|---|---|---|---|---|---|
| `MR-EX-01` | `05-memory-runtime/module-baseline-and-redlines.md` | `d4756cabda3151999cbe1ddde0adb554458004a1` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-02` | `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` | `99f950f9fabe97969b5ad580c9c80e52930a1423` | `UNDECIDED` (`U-OWNER-DECISION`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-03` | `05-memory-runtime/phase-3.5-reprocessing-change-log.md` | `69df00d94cd66789c84ad91d4948a26666965922` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-04` | `05-memory-runtime/phase-3.6-anti-resurrection-reference-model-evidence.md` | `15049d448ace5ad24a6c02eba3fc906fcac149f6` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-05` | `05-memory-runtime/phase-3.6-runtime-forget-suppression-and-invalidation.md` | `ce59252dbbdc5d10d016704797e9ba12d5a941bd` | `UNDECIDED` (`U-OWNER-DECISION`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-06` | `05-memory-runtime/phase-3.6.4-f-prepared-participant-gid-index-boundary-acceptance.md` | `67e77f783a275727eb444cefca280a27a0f095ef` | `UNDECIDED` (`U-OWNER-DECISION`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-07` | `05-memory-runtime/phase-3.6.5-f-restore-reconciliation-consumer-acceptance.md` | `d630933a2aa70b9bc182fdeab47856dd8bbec386` | `UNDECIDED` (`U-OWNER-DECISION`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-08` | `05-memory-runtime/phase-3.7-f-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `29e9504c75d737c2dd200ebc3306eda555f0b0ac` | `UNDECIDED` (`U-OWNER-DECISION`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-09` | `05-memory-runtime/phase-3.8.5-f-storage-logical-serialization-topology-impact-review.md` | `9dae404993d3006e59d2dae88a0a97a3c0998d58` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
| `MR-EX-10` | `05-memory-runtime/phase-3.8.6-f-review-storage-serialization-anchor.md` | `122238146830db6188f00a9788e018a82bfb3f90` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | Absent (`0` residual clauses) | `Non-Normative` Phase 1 bilingual exemption |
## 6. Falsifiable Verification Matrix (`#3121`)
> **Execution Status (`Phase-A Docs-Only`):** Executable tests for `V-3121-01..08` are **`NOT RUN`** here and remain mandatory downstream acceptance gates before closing `#3121`.
| Vector / Gate ID | Scenario / Input | Expected Deterministic Outcome |
|---|---|---|
| `V-3121-01` | Missing or lagging four-axis watermark at `WATERMARK_BOUND` | Fail-closed `WATERMARK_UNAVAILABLE`; **MUST NOT** return `[]`. |
| `V-3121-02` | Mid-read/multi-page ForgetFence advance within `max_replan_attempts` | Discard partial batch; retry from `FENCE_RESOLVED` with non-regressing `(fence_epoch, watermark)`. |
| `V-3121-03` | ForgetFence advances repeatedly until `retry == max_replan_attempts` | Fail-closed `STALE_FENCE`; **MUST NOT** return `[]` or partial data. |
| `V-3121-04` | Cache entry has `entry.fence_epoch < resolved_fence_epoch` | Treat as cache miss, immediately evict/quarantine entry, never return stale payload. |
| `V-3121-05` | Late/lower-epoch response attempts working-set cache backfill | Reject backfill unconditionally (zero cache poisoning/resurrection). |
| `V-3121-06` | `RestoreGatePhase == RESTORE_FENCED` during read snapshot | Fail-closed `RESTORE_FENCED`; emit 0 plaintext bytes to transport. |
| `V-3121-07` | Vector partition scan exceeds `max_scan_docs` (`default 4096`, `hard_max 16384`) | Fail-closed `SCAN_LIMIT_EXCEEDED`; zero silent truncation. |
| `V-3121-08` | Equal-tier, equal-score candidates in Working Set | Deterministic order via `(admission_tier, quantized_relevance_score_bp, canonical_commit_seq, memory_id, memory_version_id)`. |
