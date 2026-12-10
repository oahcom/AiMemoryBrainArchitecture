---
document_metadata:
  steward: "Owner F (Memory Runtime)"
  domain: "memory-runtime"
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
        - "Issue #3121 (Fence-Aware watermark/retrieval, cache read-path, README/bilingual alignment)"
        - "Issue #3201 (COG-20261209-05: 4x3 preflight, Stage-0 transition throttling, ATTENTION-COST-001 §2.6, SufficiencyReport v2)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence on release/2026-12-09; downstream Rust implementation and runtime conformance tests remain unexecuted."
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
    canonical_scope: "Runtime convergence SSOT for Fence-aware retrieval/activation, cache anti-resurrection, Working Set total ordering, 4x3 preflight, Stage-0 transition throttling, runtime attention-cost ledger, and SufficiencyReport v2"
    canonical_scope_id: "memory-runtime/fence-aware-preflight-sufficiency-convergence"
    canonical_scope_keywords:
      - "forget-fence"
      - "watermark"
      - "working-set-cache"
      - "preflight-matrix"
      - "transition-throttling"
      - "attention-cost-ledger"
      - "sufficiency-report-v2"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md"
---

# Fence-Aware Runtime, Preflight, Throttling, and SufficiencyReport v2 Convergence Contract

- Source: [Normative source specification](../../../05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md)
- Source revision: 50bc06f8273d4a1490eea0b79326d27737e4eb1b

> **Pure-Architecture Convergence SSOT (`05-memory-runtime`, Owner F).** Converges `#3121` (aligned with `#3222`, `#3223`, `#3228`) and `#3201` (`COG-20261209-05`) on `release/2026-12-09`. Documentation-only contract: zero changes to `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.

## 1. Authority Boundaries, Invariants, and Cross-Contract Alignment

### 1.1 Owner Authority and Non-Overreach
- **Owner F (`05-memory-runtime`)** owns runtime retrieval orchestration, activation policy execution, Working Set assembly, local cache enforcement, Stage-0 transition throttling, and runtime-side preflight/sufficiency projection.
- **Owner D (`03-memory-brain`)** is the sole authority for `CanonicalCommitCursor`, `ForgetFenceGeneration`, `forgetFenceCurrentnessProof`, and canonical lifecycle state. Owner F **MUST NOT** mint, advance, reconstruct, or independently certify ForgetFence state.
- **Owner I (`09-security-governance`)** is the sole authority for `PermissionEpoch`, scope authorization, and policy revocation.
- **Owner E (`04-memory-compiler`)** owns Event ingress, compile outbox, and gap-free `commit_watermark` handoff (`#3120`).
- **Owner G (`06-memory-context`)** owns `ContextVersion` planning and compaction (`context-budget-and-sufficiency.md`).
- **Owner H (`07-agent-integration` / `08-bmcp-protocol`)** owns Adapter capability tier attestation (`adapter-capability-tiers.md`) and BMCP transport/session binding.
- **Linked Invariants:** `I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`.
- **Metacognitive Non-Overreach Rule:** Metacognitive outputs (`SufficiencyReport` v2, `gap_taxonomy[]`, `parametric_confabulation_risk`, `advisory_epistemic_posture`) are strictly **read-only and advisory**. They **MUST NOT** mutate Claims, promote facts, override D/I source authority, or authorize external actions.

### 1.2 Incremental Pure-Architecture Alignment (`#3222`, `#3223`, `#3228`)
1. **Four-Dimensional Authoritative Watermark vs. Local Derived Generation (`#3222` / A4):**
   - Runtime **MUST** treat `IndexWatermark` as a four-dimensional authoritative monotonic tuple `(applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)` strictly separated from the fifth local derived field `index_generation` and from adapter-local `VectorWatermark.verified_generation`.
   - Runtime **MUST** preserve `01-system-architecture/forget-fence-and-completion-contract.md` (`IndexWatermark is not Forget proof`): advancing any watermark axis or `index_generation` **MUST NOT** be treated as Forget completion proof or D-authoritative currentness proof.
   - Version-level Fence alignment **MUST** verify that every candidate's canonical `MemoryVersion` is eligible under the bound `applied_fence_cursor` and `applied_lifecycle_cursor`; single-axis regression or cross-domain substitution **MUST** fail closed.
   - SSOT boundary: `#3120` governs E-to-F gap-free `commit_watermark` handoff; `#2914` governs physical `Prepare-Hidden` visibility predicates; this contract governs F's runtime read/activation/cache consumption.
2. **H → F → D Linearized Atomic Read Snapshot and `RESTORE_FENCED` Gate (`#3223` / A3):**
   - Every protected read **MUST** bind the cross-domain four-tuple `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` inside a single read-transaction snapshot boundary and assemble candidate responses strictly in memory with **zero plaintext bytes emitted to transport** until the linearization gate confirms `RestoreGatePhase == RestoreActivated` and current D/I proofs.
   - If `RestoreGatePhase != RestoreActivated` (including `RESTORE_FENCED`) or linearization fails, runtime **MUST** fail closed with `RESTORE_FENCED` and emit zero protected payload bytes.
3. **Vector Partition Scan Capacity Ceiling (`#3228` / B4):**
   - Every vector partition scan request **MUST** enforce an explicit request-level scan bound `max_scan_docs` with `default = 4096`, `min = 1`, `hard_max = 16384`.
   - Exceeding `max_scan_docs` **MUST** fail closed with `SCAN_LIMIT_EXCEEDED` (silent truncation is strictly **PROHIBITED**). Vector binary encoding and scan bounds are orthogonal to and **MUST NOT** substitute for `AuthoritySnapshot` or `IndexWatermark`.

### 1.3 Cross-Document Binding Matrix (Zero-Overlap SSOT Coupling)
This convergence executes in two explicitly decoupled phases to preserve strict zero-overlap with in-flight governance/convergence PRs (`#3046`, `#3060`, `#3240`, `#3242`):
- **Phase-A (This PR — Runtime SSOT Convergence, `Part of #3121`, `Part of #3201`):** Establishes this contract and its bilingual mirrors (`docs/en/`, `docs/zh-CN/`) as the normative runtime convergence SSOT and satisfies `phase-3.8.1` §1.3 documentation-only repository-landing conditions in place. Existing runtime/cross-layer specifications (`05-memory-runtime/README.md`, `runtime-overview.md`, `activation-policy-engine.md`, `retrieval-engine.md`, `runtime-scheduling.md`, `working-set-and-cache.md`, `01-system-architecture/data-flows.md`, `component-interactions.md`, `system-overview.md`, `ATTENTION-COST-001`, `06-memory-context/context-budget-and-sufficiency.md`, `07-agent-integration/adapter-capability-tiers.md` and their bilingual mirrors) are intentionally left untouched in Phase-A; **Phase-A does NOT close `#3121` or `#3201`.**
- **Phase-B (Paired Post-Merge Cross-Domain Sync & Downstream Acceptance):** Once `#3046`, `#3060`, `#3240`, and `#3242` land, paired follow-up PR(s) MUST (a) reconcile `05-memory-runtime/README.md` (+ bilingual mirrors) metadata and 10/15 exemption register (`#3121`), (b) propagate identical vocabulary/schema pointers into `data-flows.md`, `component-interactions.md`, `system-overview.md`, `ATTENTION-COST-001` (EN/ZH-CN §2.6), `activation-policy-engine.md`, `context-budget-and-sufficiency.md`, and `adapter-capability-tiers.md` (+ bilingual mirrors, `GATE-AC-02`), and (c) execute downstream verification test suites (`GATE-PF-01`, `GATE-PF-02`, `GATE-AC-01`, `GATE-MC-01`) before full closure of `#3121` and `#3201`.

---

## 2. Fence-Aware Retrieval and Activation State Machine (`#3121`)

### 2.1 Six-State Lifecycle and Bounded-Retry Invariants
Runtime retrieval and activation **MUST** execute strictly through six ordered states:
`REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`.

- **Bounded Retry Cap:** `max_retries` defaults to `3` (valid range `0..=5`). Every retry **MUST** re-enter at `FENCE_RESOLVED` with strictly non-regressing monotonic bounds: `next.fence_epoch >= prev.fence_epoch` and component-wise `next.watermark >= prev.watermark` across all four authoritative axes.
- **Anti-Silent-Swallow Rule:** Returning an empty Working Set `[]` on missing/unavailable watermark, stale or unverified Forget Fence, `RESTORE_FENCED`, `SCAN_LIMIT_EXCEEDED`, or retry-budget exhaustion is strictly **PROHIBITED** (`MUST NOT`). All failure paths **MUST** fail closed with a deterministic `SCREAMING_SNAKE_CASE` error code.

### 2.2 Complete State Transition Table (Zero Undefined Cells)

| Current State | Success Event | Watermark Missing / Lagging | Fence Advance / Mismatch / `UNKNOWN` | `RESTORE_FENCED` | `SCAN_LIMIT_EXCEEDED` | Retry Budget Exhausted | Deadline Exceeded |
|---|---|---|---|---|---|---|---|
| `REQUEST_ACCEPTED` | Valid scope, auth, preflight pass -> `FENCE_RESOLVED` | Fail-closed `INVALID_WATERMARK_HINT` (pre-bind: reject malformed/regressing caller watermark hint) | Fail-closed `INVALID_FENCE_HINT` (pre-bind: reject malformed/regressing caller fence hint) | Fail-closed `RESTORE_FENCED` | Fail-closed `INVALID_SCAN_BOUND` (if `max_scan_docs` outside `1..=16384`) | Fail-closed `INVALID_RETRY_CONFIG` (if `max_retries` outside `0..=5`) | Fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_RESOLVED` | D returns `VALID` `ForgetFenceGeneration` & I returns `PermissionEpoch` -> `WATERMARK_BOUND` | Fail-closed `WATERMARK_UNAVAILABLE` (cannot proceed without authoritative watermark) | If `retry < max_retries` and non-regressing -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Fail-closed `RESTORE_FENCED` | Fail-closed `SCAN_LIMIT_EXCEEDED` (pre-check rejection) | Fail-closed `STALE_FENCE` | Fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `WATERMARK_BOUND` | Four-axis `IndexWatermark` bound to `SnapshotId` without gap -> `CANDIDATES_FETCHED` | Fail-closed `WATERMARK_UNAVAILABLE` (never substitute `[]` or local `index_generation`) | If `retry < max_retries` and non-regressing -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Fail-closed `RESTORE_FENCED` | Fail-closed `SCAN_LIMIT_EXCEEDED` | Fail-closed `STALE_FENCE` | Fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `CANDIDATES_FETCHED` | All partitions fetched within `max_scan_docs` & `SnapshotId` -> `FENCE_VERIFIED` | Fail-closed `WATERMARK_UNAVAILABLE` (partial/missing partition watermark) | Mid-read/multi-page Fence advance: discard partial batch; if `retry < max_retries` -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Discard partial batch; fail-closed `RESTORE_FENCED` | Discard partial batch; fail-closed `SCAN_LIMIT_EXCEEDED` | Discard partial batch; fail-closed `STALE_FENCE` | Discard partial batch; fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_VERIFIED` | D re-verification `VALID`, zero fenced/revoked items, deterministic sort complete -> `WORKING_SET_RETURNED` | Fail-closed `WATERMARK_UNAVAILABLE` (watermark regressed or lost) | Fence advanced or proof `INVALID`/`UNKNOWN`: discard candidates; if `retry < max_retries` -> `FENCE_RESOLVED` (`retry+1`); else `STALE_FENCE` | Discard candidates; fail-closed `RESTORE_FENCED` | Fail-closed `SCAN_LIMIT_EXCEEDED` | Discard candidates; fail-closed `STALE_FENCE` | Discard candidates; fail-closed `RUNTIME_DEADLINE_EXCEEDED` |
| `WORKING_SET_RETURNED` | Terminal immutable handoff to Owner G / caller | Terminal (immutable; no post-return mutation) | Terminal (late Fence change invalidates cache/future reads, never mutates emitted response) | Terminal (subsequent reads gated by `RESTORE_FENCED`) | Terminal | Terminal | Terminal |

---

## 3. Cache Read-Path and Backfill Anti-Resurrection Invariants (`#3121`)

1. **Read-Path Admission Invariant:** Every working-set or retrieval cache hit **MUST** satisfy all four conditions simultaneously:
   - `entry.fence_epoch >= resolved_fence_epoch` (with D-authoritative currentness status `VALID`, never inferred from numeric order alone);
   - `entry.permission_epoch == resolved_permission_epoch`;
   - `RestoreGatePhase == RestoreActivated`;
   - `entry.watermark` is component-wise `>=` the request's required four-axis watermark floor.
2. **Stale-Entry Eviction Invariant:** Any cached entry failing `entry.fence_epoch >= resolved_fence_epoch` or any of the conditions above **MUST** be treated as a cache miss, **MUST NOT** be returned to the caller, and **MUST** be immediately evicted/quarantined from the local cache.
3. **Backfill Anti-Resurrection Invariant:** Responses produced under a lower `fence_epoch` (`response.fence_epoch < current_resolved_fence_epoch`), or lacking both `WATERMARK_BOUND` confirmation and `FENCE_VERIFIED` (`VALID`) status, **MUST NEVER** backfill, populate, or refresh the local working-set cache.
4. **Coalescing Isolation Invariant:** In-flight request coalescing **MUST NOT** share results across differing `(resolved_fence_epoch, resolved_permission_epoch, scope_digest, max_scan_docs)` tuples.

---

## 4. Deterministic Working Set Total-Order Tie-Breaker (`#3121`)

When transitioning `FENCE_VERIFIED -> WORKING_SET_RETURNED`, Owner F **MUST** sort all surviving eligible candidates using a deterministic total-order comparator with five lexicographical keys (eliminating floating-point drift and non-deterministic map iteration):

| Priority | Key | Direction | Canonical Representation & Rule |
|---|---|---|---|
| 1 | `admission_tier` | Ascending | Closed enum rank: `P0_HARD (0) < P1_CORE (1) < P2_SUPPORTING (2) < P3_OPTIONAL (3)`. |
| 2 | `quantized_relevance_score_bp` | Descending | Fixed-point integer basis points `0..=10000` (half-to-even quantization before sorting; raw IEEE-754 floats **MUST NOT** be used directly as sort keys). |
| 3 | `canonical_commit_seq` | Descending | Owner D monotonic canonical commit sequence (more recent canonical commit wins ties). |
| 4 | `memory_id` | Ascending | Canonical UTF-8 byte-order lexicographical comparison. |
| 5 | `memory_version_id` | Ascending | Canonical UTF-8 byte-order lexicographical comparison (guarantees strict total order with zero remaining ties). |

---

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

---

## 6. Orthogonal 4×3 Preflight Decision Matrix (`#3201` / `GATE-PF-01`)

Action risk and Adapter capability tier are **strictly orthogonal axes**. No default-allow behavior is permitted when `action_risk_class`, `adapter_tier`, capability evidence, or `enforcement_guarantee` is missing, malformed, or unknown.

### 6.1 Independent Axes
- **`action_risk_class` (4 values):** `Read-Only-Internal`, `Reversible-Local`, `Policy-Sensitive`, `Irreversible-External`.
- **`adapter_tier` (3 values + bypassed sub-state):** `Tier-1` (Full inference boundary), `Tier-2` (`controlled_hook` vs. `bypassed`), `Tier-3` (Events and Active Recall).
- **`enforcement_guarantee` (closed enum):** `FULL_BOUNDARY`, `CONTROLLED_HOOK_ONLY`, `ADVISORY_ONLY`, `NONE`.

### 6.2 Exhaustive 12-Cell + Bypass/Unknown Preflight Matrix

| `action_risk_class` | `adapter_tier` | Required Preflight Checks | Permitted Execution | `enforcement_guarantee` | Fail-Closed Result on Failure / Prohibition |
|---|---|---|---|---|---|
| `Read-Only-Internal` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` | Allow with full boundary attestation | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-2` (`controlled_hook`) | Scope + `PermissionEpoch` + `ForgetFence` + hook attestation | Allow on controlled hook | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | Allow as data-only Active Recall response | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` + rollback handle | Allow with full boundary attestation | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2` (`controlled_hook`) | Scope + `PermissionEpoch` + `ForgetFence` + hook attestation + rollback handle | Allow on controlled hook only | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED` (if hook unverified) / `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | Allow advisory proposal only (no proactive mutation) | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-1` | Scope + I explicit policy grant + `PermissionEpoch` + `ForgetFence` + boundary attestation | Allow strictly inside attested Tier-1 boundary | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-2` (`controlled_hook`) | Scope + I explicit policy grant + `PermissionEpoch` + `ForgetFence` + verified non-bypassed hook proof | Allow strictly when non-bypassed hook proof is verified | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED` (if bypassed or proof missing) / `FAIL_CLOSED_POLICY_DENIED` (Scope, I grant, or `PermissionEpoch` failure) / `STALE_FENCE` (`ForgetFence` stale or unverifiable) |
| `Policy-Sensitive` | `Tier-3` | Reject unconditionally at preflight | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Irreversible-External` | `Tier-1` | Scope + I explicit authorization + `PermissionEpoch` + `ForgetFence` + idempotency key + full boundary attestation | Allow strictly inside attested Tier-1 boundary | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Irreversible-External` | `Tier-2` (`controlled_hook`) | Scope + I explicit authorization + `PermissionEpoch` + `ForgetFence` + idempotency key + verified non-bypassed hook proof | Allow strictly when non-bypassed hook proof is verified | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED` (if bypassed or proof missing) / `FAIL_CLOSED_POLICY_DENIED` (Scope, I authorization, `PermissionEpoch`, or idempotency key failure) / `STALE_FENCE` (`ForgetFence` stale or unverifiable) |
| `Irreversible-External` | `Tier-3` | Reject unconditionally at preflight | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Read-Only-Internal` | `Tier-2` (`bypassed`) | Scope + `PermissionEpoch` + `ForgetFence` + bypass detection | Allow as advisory/data-only read (no hook-enforced boundary) | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2` (`bypassed`) | Detect bypass or missing hook coverage proof | **PROHIBITED** (no unverified local mutation on bypassed hook) | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Policy-Sensitive` or `Irreversible-External` | `Tier-2` (`bypassed`) | Detect bypass or missing hook coverage proof | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| Any (or `Unknown`) | `Unknown` / missing capability or guarantee | Fail-closed capability verification | **PROHIBITED** (zero default-allow) | `NONE` | `FAIL_CLOSED_UNKNOWN_CAPABILITY` |

---

## 7. Stage-0 Zero-LLM Five-Class Transition Gate and Backoff Ledger (`#3201` / `GATE-PF-02`)

Before invoking any LLM or expensive retrieval/planning work, every runtime state transition **MUST** pass through the deterministic **Stage-0 Zero-LLM Transition Gate** (`0` LLM calls permitted in Stage 0).

### 7.1 Five Deterministic State-Transition Classes

| Class | Deterministic Eligibility Rule | LLM Invocation | Required Action |
|---|---|---|---|
| `NO_OP_EQUIVALENT` | `requested_state_digest == prior_state_digest` under identical `(fence_epoch, permission_epoch)` | `0` (Forbidden) | Drop idempotently; record `DECISION_DROPPED_NOOP`. |
| `FAST_PATH_DETERMINISTIC` | Mechanical/metadata transition (e.g., cache eviction, heartbeat, watermark cursor update) with all hard gates satisfied | `0` (Forbidden) | Execute deterministically without slow-path budget. |
| `BOUNDED_THROTTLED` | Transition is valid in principle but key is currently inside an active `rejection_backoff` or `slow_path_band` cooldown window | `0` (Forbidden) | Defer/reject with deterministic `next_eligible_utc`; return `TRANSITION_THROTTLED`. |
| `SLOW_PATH_ELIGIBLE` | Material state delta passing hard gates, not retired, not in rejection backoff, and `slow_path_band` token available | Permitted downstream only | Admit to bounded slow path; charge `ATTENTION-COST-001` §2.6 ledger. |
| `HARD_REJECT_TERMINAL` | Violates `one_shot_retirement`, 4×3 preflight, Fence/Permission invariant, or malformed state | `0` (Forbidden) | Reject fail-closed; update ledger; return `TRANSITION_HARD_REJECTED`. |

### 7.2 Three Explicit Backoff Layers
1. **`one_shot_retirement`:** Permanently retires a non-repeatable transition key `(tenant_id, session_id, transition_key)` after a terminal policy/fence/retirement event until an explicit higher `retired_until_epoch` (new `PermissionEpoch` or `ForgetFenceGeneration`) or operator reset occurs. Any repeated attempt prior to epoch advance **MUST** classify as `HARD_REJECT_TERMINAL`.
2. **`rejection_backoff`:** Applies deterministic exponential cooldown on consecutive rejections: `backoff_ms = min(max_backoff_ms, base_backoff_ms * 2^(consecutive_rejections - 1))` (default `base_backoff_ms = 500`, `max_backoff_ms = 60000`). Attempts before `next_eligible_utc` **MUST** classify as `BOUNDED_THROTTLED` with zero LLM calls.
3. **`slow_path_band`:** Enforces a sliding-window admission cap (`max_slow_path_per_window` and `max_concurrent_slow_path`) per `(session_id, task_id, window_duration_ms)`. Overflow attempts **MUST** classify as `BOUNDED_THROTTLED` (or fail closed with `ATTENTION_BUDGET_EXCEEDED` when budget ceiling is reached).

### 7.3 Transition Throttling Ledger Schema and Deterministic Expiry/Reset
Every Stage-0 evaluation **MUST** record or update a `TransitionThrottlingLedger` entry with required fields:
- `ledger_key`: canonical tuple `(tenant_id, session_id, task_id, transition_key)`
- `prior_state` / `requested_state`: typed state enums + canonical digests
- `transition_class`: one of the 5 classes in §7.1
- `reason_code`: deterministic `SCREAMING_SNAKE_CASE` code
- `attempt_count` (uint64) and `consecutive_rejections` (uint32)
- `window_start_utc` (RFC-3339), `window_duration_ms` (uint64), `next_eligible_utc` (RFC-3339 or `null`)
- `decision`: `ADMIT_FAST` | `ADMIT_SLOW` | `DROP_NOOP` | `THROTTLE_DEFER` | `REJECT_TERMINAL`
- `backoff_layer`: `NONE` | `ONE_SHOT_RETIREMENT` | `REJECTION_BACKOFF` | `SLOW_PATH_BAND`
- `retired_until_epoch`: `(permission_epoch, fence_epoch)` tuple or `null`
- `audit_provenance_ref`: immutable request/trace correlation ID

**Deterministic Expiry & Reset Rules:**
- `rejection_backoff` resets `consecutive_rejections = 0` only upon a verified `ADMIT_FAST`/`ADMIT_SLOW` success or after `window_start_utc + expiry_ttl_ms` elapses without rejection.
- `slow_path_band` counters roll over deterministically at `window_start_utc + window_duration_ms`.
- `one_shot_retirement` **MUST NOT** expire by wall-clock TTL alone; it clears only on explicit authoritative epoch advance exceeding `retired_until_epoch` or audited operator reset.

---

## 8. Runtime Attention-Cost Ledger — `ATTENTION-COST-001` §2.6 Binding (`#3201` / `GATE-AC-01`, `GATE-AC-02`)

This section defines the normative runtime-ledger extension bound to `01-system-architecture/ATTENTION-COST-001.en.md` §2.6 (preserving EN/ZH semantic parity):

### 8.1 Mandatory Per-Transition / Per-Action Accounting Fields
Every admitted or rejected runtime transition/action **MUST** emit a structured §2.6 ledger record containing:
- `entry_id`, `timestamp_utc`, `session_id`, `task_id`, `transition_key`;
- `action_risk_class` (§6.1) and `adapter_tier` (§6.1);
- `gate_class` (§7.1) and `backoff_layer` (§7.2) for explicit attribution;
- `budget_unit`: literal `"attention_budget_units"` (canonical integer unit for all window-budget accounting);
- `compute_units` (uint64), `token_budget_spent` (uint64), `latency_ms` (uint64) (raw telemetry dimensions);
- `estimated_cost` (uint64, in `attention_budget_units`): server-authoritative pre-admission upper-bound cost computed exclusively by Owner F runtime from the active `ATTENTION-COST-001` §2.6 policy weight triple `(w_compute_bp, w_token_bp, w_latency_bp)` (all `uint64` integer basis points, `10000 bp = 1.0`) using exact wide-integer (`uint128`) intermediate arithmetic with **zero intermediate saturation**: `raw_u128 = u128(compute_units_est) * u128(w_compute_bp) + u128(tokens_est) * u128(w_token_bp) + u128(latency_ms_est) * u128(w_latency_bp)` and `estimated_cost = ceil_div_u128(raw_u128, 10000)` (rounding strictly upward so cost is never underestimated; if `raw_u128` overflows `uint128` or `estimated_cost > uint64::MAX`, runtime **MUST** reject fail-closed with `UNACCOUNTED_TRANSITION_REJECTED`; client-supplied cost values **MUST** be ignored);
- `window_budget_ceiling` (uint64), `window_budget_spent` (uint64, cumulative committed actual cost within reservations plus active-reserved `attention_budget_units` in the current window), `window_overrun_debt` (`uint128`, strictly monotonic, non-decreasing, non-releasable exact overrun debt in `attention_budget_units` accrued via `checked_add_u128` whenever a non-preemptible step finishes with `actual_cost > reserved_total`; preserved immutably in closed historical windows after rollover while each new window starts at `0`), and `window_budget_remaining` (`uint64`, computed from exact `uint128` total `total_used_u128 = u128(window_budget_spent) + window_overrun_debt` as `0` whenever `total_used_u128 >= u128(window_budget_ceiling)`, else `u64(u128(window_budget_ceiling) - total_used_u128)`), satisfying `window_budget_spent <= window_budget_ceiling`;
- `accounting_status`: `ACCOUNTED` | `REJECTED_OVER_BUDGET` | `REJECTED_UNACCOUNTED`.

### 8.2 Fail-Closed Budget and Attribution Rules
1. **Zero Unaccounted Transitions & Missing Cost Fail-Closed:** Any transition lacking a valid §2.6 ledger entry, missing attribution to `(gate_class, backoff_layer)`, or lacking valid server-authoritative cost inputs / policy weights (including missing, negative, non-finite, or overflowing operands) **MUST** be rejected fail-closed with `UNACCOUNTED_TRANSITION_REJECTED`.
2. **Bounded Budget Enforcement, Atomic Reservation & Monotonic Overrun Debt:** Every reservation has an immutable `(reservation_id, origin_window_id)` (`window_id = (window_start_utc, window_seq)`), maintains an immutable per-window slice ledger `reserved_slices: OrderedMap<window_id, uint64>` (`reserved_current = reserved_slices.get(current_window_id).unwrap_or(0)`, `reserved_prior_u128 = sum_{w < current_window_id} u128(reserved_slices[w])`), aggregates total reservation in exact `uint128` (`reserved_total_u128 = reserved_prior_u128 + u128(reserved_current)`, with **zero silent wrap/saturation**; if any admission or top-up would cause `reserved_total_u128 > uint64::MAX` or `checked_add` overflow on `reserved_current`/`window_budget_spent`, runtime **MUST** reject fail-closed with `UNACCOUNTED_TRANSITION_REJECTED` with zero partial slice mutation; otherwise `reserved_total: uint64 = u64(reserved_total_u128)`), and is settled at most once (duplicate terminal settlement is a strict idempotent no-op leaving every window's ledger unchanged). Admission **MUST** atomically check `checked_add_u128(checked_add_u128(u128(window_budget_spent), window_overrun_debt), u128(estimated_cost)) <= u128(window_budget_ceiling)` (via CAS or serialized window lock; any `uint128` overflow or excess **MUST** reject fail-closed with `ATTENTION_BUDGET_EXCEEDED` before slow-path retrieval/model execution; exact boundary `== window_budget_ceiling` is admitted), initializing `reserved_slices = {current_window_id: estimated_cost}` and `window_budget_spent' = window_budget_spent + estimated_cost`. Execution **MUST NOT** unconditionally exceed `reserved_total`: before any step requiring `needed_cost > reserved_total`, runtime **MUST** atomically reserve `delta = needed_cost - reserved_total` against `current_window_id` under both the `reserved_total_u128 <= uint64::MAX` aggregation check (`UNACCOUNTED_TRANSITION_REJECTED` on overflow) and the overflow-checked ceiling rule (`ATTENTION_BUDGET_EXCEEDED` if headroom is insufficient), updating `window_budget_spent' = window_budget_spent + delta` and `reserved_slices[current_window_id] += delta`. On window rollover (`W_k -> W_{k+1}`), `reserved_slices[W_k]` freezes as an **immutable closed-window slice** (contributing to `reserved_prior_u128`), and `reserved_slices[W_{k+1}]` starts at `0`. **Closed-Window Non-Refundable Finality:** once a window `w < current_window_id` closes, its ledger is immutable (`window_budget_spent(w)` is never retroactively decremented); closed-window slices still cover `actual_cost` within `reserved_total` to prevent double-charging in `current_window_id`, while any unconsumed portion of closed-window slices upon normal completion or pre-execution abort is explicitly classified as non-refundable `forfeited_closed_reservation(w)`. Terminal settlement transitions are strictly deterministic and preserve exact `uint128` per-window conservation across every window `w` (`u128(window_budget_spent(w)) + window_overrun_debt(w) == total_committed_actual_u128(w) + total_forfeited_closed_reservation_u128(w) + total_active_reserved_u128(w)`, where `total_forfeited_closed_reservation_u128(w) == 0` while `w` is open and closed windows retain immutable `window_budget_spent(w)` and `window_overrun_debt(w)`) without saturation loss, double-charging, or underflow: (a) on completion with `actual_cost <= reserved_total`, runtime allocates `actual_cost` deterministically in **ascending `window_id` FIFO order** across `reserved_slices` (`remaining = actual_cost`; for each `w` ascending, `alloc(w) = min(remaining, reserved_slices[w])`, `remaining -= alloc(w)`, adding `alloc(w)` to `total_committed_actual_u128(w)`): each closed window `w < current_window_id` records `forfeited(w) = reserved_slices[w] - alloc(w)` into `total_forfeited_closed_reservation_u128(w)` (without mutating closed-window `window_budget_spent(w)` or `window_overrun_debt(w)`), and `current_window_id` atomically releases strictly `release_current = reserved_current - alloc(current_window_id) == min(reserved_total - actual_cost, reserved_current)` from `current_window.window_budget_spent` (`window_budget_spent' = window_budget_spent - release_current`, leaving `window_overrun_debt` unchanged); (b) on pre-execution abort, runtime atomically releases strictly `reserved_current` from `current_window.window_budget_spent` (`0` if aborted after rollover with no current-window slice), classifies all closed-window slices `reserved_slices[w]` (`w < current_window_id`) as non-refundable `forfeited_closed_reservation` in their respective closed windows, and leaves `window_overrun_debt` unchanged; (c) if a non-preemptible metered step finishes with `actual_cost > reserved_total`, all slices in `reserved_slices` remain committed in their respective windows and **only the uncovered excess** `excess = actual_cost - reserved_total` is atomically charged via `checked_add_u128` to `current_window.window_overrun_debt` (if `checked_add_u128` overflows `uint128`, runtime **MUST** reject fail-closed with `UNACCOUNTED_TRANSITION_REJECTED`, apply zero partial mutation, and halt further window admissions), emitting `OVERRUN_DEBT_RECORDED` carrying `origin_window_id`. Because `window_budget_remaining` is always recomputed from exact `uint128` `u128(window_budget_spent) + window_overrun_debt` against `u128(window_budget_ceiling)`, releasing `release_current` never launders overrun debt and increases `window_budget_remaining` only if total committed + active-reserved + monotonic overrun debt falls strictly below `window_budget_ceiling`.
3. **Cross-Document Consistency (`GATE-AC-02`, Phase-A Definition / Phase-B Sync):** This contract locks the authoritative Phase-A vocabulary (`action_risk_class`, `adapter_tier`, `enforcement_guarantee`, and §2.6 ledger field names). Paired Phase-B pointer sync across `01-system-architecture/data-flows.md`, `component-interactions.md`, `system-overview.md`, `ATTENTION-COST-001` (EN/ZH-CN), `05-memory-runtime/activation-policy-engine.md`, `06-memory-context/context-budget-and-sufficiency.md`, and `07-agent-integration/adapter-capability-tiers.md` (+ maintained bilingual mirrors) **MUST** preserve exact field/enum identity once in-flight PRs (`#3046`, `#3060`, `#3240`, `#3242`) merge (`GATE-AC-02` remains `PENDING_PHASE_B` until that sync lands).

---

## 9. `SufficiencyReport` v2 Read-Only Metacognitive Contract (`#3201` / `GATE-MC-01`)

`SufficiencyReport` v2 (`schema_version: "2.0"`) extends `06-memory-context/context-budget-and-sufficiency.md` §6.1 / §9.4 with a shared read-only `metacognitive_signals` block produced by Runtime/Context collaboration.

### 9.1 Versioned Schema Structure
- `schema_version`: literal `"2.0"`
- `context_version_ref`, `requirement_profile_version`, `watermark_vector[]` (four-axis per-partition watermarks)
- `sufficiency_outcome`: `SUFFICIENT` | `CONDITIONALLY_SUFFICIENT` | `INSUFFICIENT` | `UNKNOWN`
- `metacognitive_signals`:
  - `gap_taxonomy[]`: array of typed gap descriptors (`gap_class`, `severity`, `detection_evidence`, `affected_dimension`, `policy_safe_summary`)
  - `parametric_confabulation_risk`: `{ score_bp: 0..=10000, normalized_score: 0.0..=1.0, band: LOW | MODERATE | HIGH | CRITICAL, uncertainty_state: MEASURED | INDETERMINATE }`
  - `advisory_epistemic_posture`: `GROUNDED_SUFFICIENT` | `GROUNDED_WITH_GAPS` | `CONTESTED_UNCERTAIN` | `INSUFFICIENT_ABSTAIN` | `UNKNOWN_FAIL_CLOSED`
  - `read_only_attestation`: literal `true` (enforces non-mutation / non-authorization invariant)

### 9.2 Seven Named `gap_taxonomy[]` Classes and Detection Evidence

| # | Gap Class | Mandatory Detection Evidence |
|---|---|---|
| 1 | `COVERAGE_OMISSION` | Required task/profile dimension absent from `WORKING_SET_RETURNED`. |
| 2 | `FRESHNESS_LAG` | One or more four-axis watermark components lag the requested freshness floor. |
| 3 | `FENCE_OR_AUTH_SUPPRESSION` | Policy-safe non-leaking indicator that D ForgetFence or I `PermissionEpoch` constrained visibility (MUST NOT disclose suppressed IDs, counts, or scores). |
| 4 | `CONFLICT_UNRESOLVED` | Two or more active Claims in scope carry unresolved contradiction markers. |
| 5 | `PROVENANCE_INCOMPLETE` | Missing, broken, or unverified canonical source/evidence lineage reference. |
| 6 | `CAPACITY_TRUNCATION` | Budget vector limit or `max_scan_docs` boundary prevented exhaustive evaluation. |
| 7 | `ENVIRONMENT_OR_SCOPE_MISMATCH` | Missing, stale, or mismatched `EnvironmentRef` / Scope binding. |

### 9.3 `parametric_confabulation_risk` Bands and Fail-Closed Uncertainty
- **Bands:** `LOW` (`[0.00, 0.25)` / `0..2499 bp`), `MODERATE` (`[0.25, 0.50)` / `2500..4999 bp`), `HIGH` (`[0.50, 0.75)` / `5000..7499 bp`), `CRITICAL` (`[0.75, 1.00]` / `7500..10000 bp`).
- **Fail-Closed Uncertainty:** If required inputs are missing or `uncertainty_state == INDETERMINATE`, runtime **MUST** emit `band = CRITICAL` (never defaulting to `0.0` / `LOW`) and set `advisory_epistemic_posture = UNKNOWN_FAIL_CLOSED`.

### 9.4 Read-Only Non-Overreach Invariant (`I-05, I-07, I-14, I-20, I-23, I-24`)
`SufficiencyReport` v2 and `advisory_epistemic_posture` **MUST NOT**:
1. mutate, retract, or create any Canonical Claim or MemoryVersion;
2. promote reported/inferred claims into verified facts;
3. override Owner D ForgetFence/lifecycle or Owner I `PermissionEpoch` authority;
4. authorize or execute any external action (action authorization belongs exclusively to preflight + Owner I policy).

---

## 10. Falsifiable Verification Matrix and Negative Fail-Closed Vectors

> **Execution Status (`Phase-A Docs-Only`):** The rows below define normative verification vectors and gate criteria. Executable test suites for `V-3121-01..08`, `GATE-PF-01`, `GATE-PF-02`, `GATE-AC-01`, `GATE-AC-02`, and `GATE-MC-01` are **`NOT RUN`** in this documentation-only PR and remain mandatory Phase-B / downstream implementation acceptance gates before `#3121` or `#3201` can be closed.

| Vector / Gate ID | Scenario / Input | Expected Deterministic Outcome |
|---|---|---|
| `V-3121-01` | Missing or lagging four-axis watermark at `WATERMARK_BOUND` | Fail-closed `WATERMARK_UNAVAILABLE`; **MUST NOT** return `[]`. |
| `V-3121-02` | Mid-read/multi-page ForgetFence advance within `max_retries` | Discard partial batch; retry from `FENCE_RESOLVED` with non-regressing `(fence_epoch, watermark)`. |
| `V-3121-03` | ForgetFence advances repeatedly until `retry == max_retries` | Fail-closed `STALE_FENCE`; **MUST NOT** return `[]` or partial data. |
| `V-3121-04` | Cache entry has `entry.fence_epoch < resolved_fence_epoch` | Treat as cache miss, immediately evict/quarantine entry, never return stale payload. |
| `V-3121-05` | Late/lower-epoch response attempts working-set cache backfill | Reject backfill unconditionally (zero cache poisoning/resurrection). |
| `V-3121-06` | `RestoreGatePhase == RESTORE_FENCED` during read snapshot | Fail-closed `RESTORE_FENCED`; emit 0 plaintext bytes to transport. |
| `V-3121-07` | Vector partition scan exceeds `max_scan_docs` (`default 4096`, `hard_max 16384`) | Fail-closed `SCAN_LIMIT_EXCEEDED`; zero silent truncation. |
| `V-3121-08` | Equal-tier, equal-score candidates in Working Set | Deterministic order via `(admission_tier, quantized_relevance_score_bp, canonical_commit_seq, memory_id, memory_version_id)`. |
| `GATE-PF-01` | All 12 `(action_risk_class x adapter_tier)` cells + bypassed Tier-2 + unknown capability | Exhaustive matrix match; Tier-3 & bypassed Tier-2 return `FAIL_CLOSED_UNSUPPORTED` / `NONE` for `Policy-Sensitive` and `Irreversible-External`; bypassed Tier-2 also returns `FAIL_CLOSED_UNSUPPORTED` / `NONE` for `Reversible-Local` and `ADVISORY_ONLY` for `Read-Only-Internal`; Tier-2 `controlled_hook` `Policy-Sensitive`/`Irreversible-External` distinguish capability/hook failure (`FAIL_CLOSED_UNSUPPORTED`), policy/scope/epoch/idempotency denial (`FAIL_CLOSED_POLICY_DENIED`), and stale/unverifiable fence (`STALE_FENCE`), with all three blocking execution; unknown fails closed with `FAIL_CLOSED_UNKNOWN_CAPABILITY`. |
| `GATE-PF-02` | Repeated transitions across 5 Stage-0 classes and 3 backoff layers | `0` LLM calls in Stage 0; `one_shot_retirement` blocks until epoch advance; `rejection_backoff` enforces exponential cooldown; `slow_path_band` caps window admissions. |
| `GATE-AC-01` | Budget boundary (`== ceiling` vs `+1`), concurrent reservation/top-up race, multi-window rollover (`reserved_slices`) + `reserved_total_u128 > uint64::MAX` overflow + exact/`actual_cost < reserved_prior_u128`/overrun/post-rollover-abort/duplicate settlement, missing/overflowing `uint128`/`uint64` cost input, or unaccounted transition | Exact-ceiling admission succeeds once; `+1`, losing concurrent racer, or insufficient top-up headroom fails closed with `ATTENTION_BUDGET_EXCEEDED`; missing/invalid cost inputs, missing attribution, or `reserved_total_u128 > uint64::MAX` aggregation overflow fail closed with `UNACCOUNTED_TRANSITION_REJECTED` (zero partial mutation); post-rollover abort releases only `reserved_current` and records closed-window slices as non-refundable `forfeited_closed_reservation`; normal settlement across >=2 closed windows (`W1 < W2 < W3`) with `actual_cost < reserved_prior_u128` allocates `actual_cost` in deterministic ascending `window_id` FIFO order (`alloc(w)` -> `total_committed_actual_u128(w)`, `reserved_slices[w] - alloc(w)` -> `total_forfeited_closed_reservation_u128(w)` for closed `w`) and releases `reserved_current`; non-preemptible overrun charges only `actual_cost - reserved_total` to exact `uint128` monotonic `window_overrun_debt` via `checked_add_u128` (preserving exact conservation across `uint64::MAX` boundary and failing closed with `UNACCOUNTED_TRANSITION_REJECTED` + zero partial mutation on `uint128` overflow, while preserving historical closed-window debt immutably); duplicate terminal settlement is a no-op leaving every window's ledger unchanged; exact `uint128` per-window conservation (`u128(window_budget_spent) + window_overrun_debt == total_committed_actual_u128 + total_forfeited_closed_reservation_u128 + total_active_reserved_u128`) holds with zero saturation loss, zero double-charging, and complete §2.6 ledger fields. |
| `GATE-AC-02` | Phase-A vocabulary lock & Phase-B cross-doc sync check (`PENDING_PHASE_B`) | Phase-A locks canonical risk/tier/guarantee/§2.6 ledger vocabulary in this SSOT; Phase-B post-merge sync enforces identical terms across `data-flows.md`, `component-interactions.md`, `system-overview.md`, `ATTENTION-COST-001`, `activation-policy-engine.md`, `context-budget-and-sufficiency.md`, and `adapter-capability-tiers.md` (+ bilingual mirrors). |
| `GATE-MC-01` | `SufficiencyReport` v2 generation with missing evidence / mutation attempt | Validates all 7 `gap_taxonomy[]` classes, `[0.0, 1.0]` confabulation risk (indeterminate -> `CRITICAL`), `read_only_attestation == true`, and rejects any Claim mutation or external action authorization. |
