---
document_metadata:
  domain: ai-development
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: git
        value: "ec3472a6540c1569ca692b5652378966c5aac965"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      revocation: null
      evidence_reference:
        - 'Owner ruling source: D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md'
        - "Source size: 23595 bytes."
        - "Source SHA-256: a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444."
        - "Source acquisition time: 2026-12-02 18:11:44 (operator machine local time)."
        - "Source status: V3_APPROVED_EXECUTION_UNLOCKED."
        - "PR #2251: introduced the Phase 1 baseline approval assertion into the four protocol-index files."
        - "PR #2260: commit 5b848fd591 withdrew the unaudited 1.2.17 approval and DECIDED claim because the approval assertion lacked citable in-repository evidence."
        - "This ADR's landing in the repository is itself the auditable in-repository evidence missing from the #2260 objection."
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-02"
      last_verification_note: "Verified the source file's stated size of 23595 bytes, its SHA-256 fingerprint a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444, and its byte-for-byte insertion into this record. Nothing else about the V3 content was independently audited."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: "This record does not supersede another document."
      effective_date: "2026-12-02"
  authority:
    canonical_status: Canonical
    canonical_scope: "Owner decision record establishing the Phase 1 BMCP Unified protocol baseline and its ratification evidence; does not establish a canonical current schema version or publish a release."
    canonical_scope_id: ai-development/owner-ruling-2026-12-02-v3-approved
    canonical_scope_keywords:
      - "BMCP"
      - "Unified 1.2.17"
      - "Phase 1 protocol baseline"
      - "Owner ratification"
      - "Architecture freeze V3"
    canonical_conflict_status: Resolved
    canonical_conflict_resolution:
      resolution_decision_id: "OWNER-RULING-2026-12-02-V3-APPROVED"
      resolved_date: "2026-12-02"
      selected_document: "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md"
      resolution_evidence:
        - "The Owner ratification question is adjudicated by this in-repository decision record. The canonical current version remains NOT DECLARED. Version-release/publication rules and the 1.2.17 validator gap remain OPEN."
    normative_status: Normative
---

## Provenance

This decision record is based on the Owner-approved V3 architecture freeze specification acquired by the operator.

- Source path: `D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md`
- File size: 23595 bytes.
- SHA-256: `a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444`
- Hash computation command:

  `powershell -NoProfile -Command "(Get-FileHash 'D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md' -Algorithm SHA256).Hash.ToLower()"`

- Acquisition time: 2026-12-02 18:11:44, operator machine local time.

The source status block reads verbatim:

> **Status**: **`V3_APPROVED_EXECUTION_UNLOCKED`** (Owner approved `OD-01..OD-04` at `2026-12-02 18:10` and lifted `ARCHITECTURE_REVIEW_FREEZE` to advance `#2180`–`#2186` execution against `RT-01..RT-20` gates.)

## Owner ruling

The Owner approved the V3 architecture freeze decision and authorized execution to advance against the specified RT-01 through RT-20 gates.

For the BMCP protocol baseline question, the Owner's decision is:

**BMCP Unified 1.2.17 is the DECIDED Phase 1 protocol baseline.**

This is an explicit ratification decision, not merely a candidate recommendation or an inference from artifact ordering.

The decision establishes three distinct states:

1. **Phase 1 protocol baseline:** BMCP Unified 1.2.17 — **DECIDED**.
2. **`canonical current version`:** **NOT DECLARED**.
3. **The 1.2.17 validator gap and version-release/publication rules:** **OPEN**.

These states are independent. Deciding the Phase 1 baseline does not declare a canonical current version, establish implementation completeness, or publish a release.

### Why this in-repository record is necessary

PR #2260 withdrew the previous approval assertion for one stated reason: it was unaudited. The assertion that an Owner had accepted the candidate baseline lacked citable evidence inside the repository.

That objection was evidentiary, not substantive.

Repeating the approval assertion in another index edit, relying on an external local file, or restoring the previous wording without recording its authority would not resolve the missing-evidence problem.

An in-repository decision record is therefore the necessary auditable remedy. It preserves the actual Owner source, identifies its provenance through its exact path, size, acquisition time and SHA-256, and places the verbatim source into the repository.

Once this ADR lands, reviewers can independently inspect the recorded decision and its source evidence through repository history. The approval assertion becomes supported by an identifiable repository artifact rather than an unsupported statement in an index.

### Relationship to PR #2251

PR #2251 introduced the Phase 1 baseline approval assertion into the four protocol-index files.

Its substantive claim was right: the Owner accepted BMCP Unified 1.2.17 as the Phase 1 protocol baseline.

Its evidentiary basis was absent from the repository at that time.

This ADR supplies that missing evidence. It does not retroactively claim that the original PR already contained an adequate decision record.

### Relationship to PR #2260

PR #2260, commit `5b848fd591`, was titled:

`docs(bmcp): withdraw the unaudited 1.2.17 approval and DECIDED claim (#2260)`

Its withdrawal was correct at the time because the repository did not contain citable in-repository evidence for the approval assertion.

The present ADR supersedes that evidentiary situation by recording the Owner's decision and embedding its source.

The withdrawal is superseded by the landing of this record, not by rewriting history or pretending the original objection never existed.

This change is append-only with respect to #2260:

- No content of #2260 is deleted.
- No commit belonging to #2260 is rewritten.
- No historical withdrawal is erased or retroactively altered.
- The new decision record is added as subsequent evidence.

### Relationship to PR #2334

PR #2334, commit `c7779b2a82`, already realigned the deviations-table row in the four protocol-index mirrors.

That row states that Unified 1.2.17 is the DECIDED Phase 1 protocol baseline, while canonical current version remains NOT DECLARED and the I-branch and version-release implementation obligations remain tracked on the implementation side.

This ADR provides the auditable Owner decision supporting that existing alignment.

It does not revert, rewrite or otherwise modify the deviations-table row established by #2334.

### Explicit exclusions

This decision record does not:

- Declare `canonical current version`.
- Change `canonical current version` from **NOT DECLARED**.
- Close the 1.2.17 validator gap.
- Establish that the 1.2.17 validator is implementation-complete.
- Define or close version-release and publication rules.
- Publish a BMCP release.
- Claim production conformance or implementation completion.
- Replace outstanding implementation-side work with a documentation-only approval.

The Phase 1 baseline decision is final as recorded here. The independent version-currentness and implementation obligations remain OPEN.

## Verbatim Owner source

# Architecture Freeze Spec V3 (`#2180`–`#2186` Final Sign-Off Candidate)

> **Status**: **`V3_APPROVED_EXECUTION_UNLOCKED`** (Owner approved `OD-01..OD-04` at `2026-12-02 18:10` and lifted `ARCHITECTURE_REVIEW_FREEZE` to advance `#2180`–`#2186` execution against `RT-01..RT-20` gates.)  
> **Codebase Baseline**: `oahcom/AiMemoryBrainArchitecture` (converged at `origin/main @ 5df3a0daba`; tracked latest `origin/main @ 44b05c15dc` incl. `#2206 SqliteVectorIndex` addendum below)  
> **Negotiation & Audit Chain**:
> 1. **Codebase Verification**: Line-by-line inspection of `Cargo.toml`, `orthogonal/*.rs` (`c896ad7822`), `memory-runtime` (`#2108`), `memory-storage-sqlite`, `memory-event-store-sqlite`, `memory-compiler/src/admission.rs`, `bmcp-server`, `brain-cli` on `origin/main @ 5df3a0daba`.
> 2. **Authoring Negotiation (Round 1 → Round 2)**: `acct2` (`6b0fb002`, `reply-6b0fb002-134555.md` & `reply-6b0fb002-135147.md`) resolved initial gaps into V2 Draft.
> 3. **Independent Blind 3rd-Party Red-Team (`acct3 --new`, `6b0fb240`)**: `reply-6b0fb240-135751.md` issued `MAJOR-REVISION` with 7 Blocking Findings (`BR-01`..`BR-07`), 10 Non-Blocking Tightenings (`NT-01`..`NT-10`), 14-Crate Workspace Audit, and 20 Acceptance Gates (`RT-01`..`RT-20`).
> 4. **Final Convergence (Round 3 + Round 3b)**: `acct2` (`6b0fb002`, `reply-6b0fb002-140009.md` & `reply-6b0fb002-140131.md`) explicitly adopted all `BR-01`..`BR-07`, `NT-01`..`NT-10`, and `BR-07` 7-Port split with zero unresolved blockers.

---

## 0. Owner Remaining Sign-Off Decisions (Before Lifting Freeze)

All architectural contradictions have converged. Only **4 Owner product/risk sign-offs** remain before lifting `ARCHITECTURE_REVIEW_FREEZE`:

| # | Decision Point | V3 Recommendation | Pending Choice / Governance Boundary |
|---|---|---|---|
| **OD-01** | SQLite 物理文件布局 (`#2180`, `#2181`) | **Single `brain.sqlite`** | Approve co-locating canonical data, D Fence, accepted events, `compile_outbox`, and admission ledger in one physical SQLite file (`brain.sqlite`) under one `SqliteUnitOfWork`. Multi-file is explicitly rejected for Phase 1 due to SQLite WAL lacking cross-file atomic commit guarantees. Also confirm fixing `memory-event-store-sqlite -> memory-storage-sqlite` as a normal dependency solely for shared `SqliteUnitOfWork`, and finalize `benchmarks/brain-bench` governance. |
| **OD-02** | Forget 物理保证级别 & T1/T2 SLA (`#2182`) | **Dual SLA (T1 ms + T2 async) / Claim max L3 until encrypted** | T1 (online atomic suppression/invalidation) and T2 (`VACUUM` / WAL checkpoint `TRUNCATE` / backup purge / Canary zero-hit) are decoupled. **Owner must decide**: (a) whether **L4 Media-Level Irrecoverability** (encryption + key destruction) is a mandatory long-term target (currently plaintext SQLite may claim at most **L3 SQLite Artifact Purge**), and (b) T2 backup/snapshot scope. T1/T2 SLA ms/window values remain `[待实测校准]`. |
| **OD-03** | 上下文策略与可调参数 (`#2183`, `#2184`) | **Confirm `Balanced` default; defer `Ephemeral vs K-turn` to Calibration Suite** | Confirm `CachePolicy::Balanced` as default. Leave `Ephemeral` vs `K-turn`, `ThinkingWindow.k`, `ProjectionThresholds`, `ModelProfile` / Provider cache thresholds, statistical significance bounds, and concurrency/P95 caps as **`[待实测校准]`** until executed in `brain-bench` / `#2184` Calibration Suite. |
| **OD-04** | Phase 2 Bitemporal & BMCP Transport (`#2185`, `#2186`) | **Phase 1 minimal time + Phase 1 read-only BMCP** | Confirm keeping full bitemporal (`valid-time`/`system-time`) in Phase 2, clarify `Event Time` timezone/uncertainty rules, confirm trusted BMCP transport list (HTTP / mTLS / controlled stdio) & credential lifecycle, and keep BMCP writes/multi-agent registry gated to Phase 2. |

> **Important Honesty Statement**: `RT-01`..`RT-20` are **pending verification gates**. Zero repo integration tests, crash-recovery fault injections, SQLite artifact purges, or KV-cache benchmarks have been claimed passed under V3 yet.

---

## 1. Per-Issue Frozen Decisions, Constraints & Gates (`#2180`–`#2186`)

### `#2180` — 14-Crate (+ `brain-bench`) Workspace DAG, Ownership & Single SQLite UoW
**Frozen Decisions**:
1. **Scope**: Architecture governance covers **all 14 workspace crates + `benchmarks/brain-bench`**, not just 9 storage/runtime crates.
2. **Domain Pure Value Objects (`L0: memory-domain`)**: `PermissionEpoch`, `ForgetFenceCursor`, `CanonicalCommitCursor`, `LifecycleEventCursor`, `CanonicalFenceTargetKind` live uniquely in `memory-domain` (eliminating duplicates currently in `memory-authorization` / `memory-runtime` / `memory-event-store-sqlite` / `memory-storage-sqlite`). Per **`NT-01`**, all four cursor/epoch domains are strictly non-interchangeable, non-comparable, and never synthesized via max/default/alias; index `generation` cannot substitute for `CanonicalCommitCursor`.
3. **Full 14-Crate (+ `brain-bench`) Dependency Matrix** (`A -> B` means A depends on B):
   - `memory-domain` (`L0`): none.
   - `memory-storage` (`L1`): `memory-domain` (sole owner of `IndexWatermark`).
   - `memory-event-store` (`L1`): `memory-domain` — **split per `BR-07`** into 7 orthogonal capability Ports: `EventAcceptancePort`, `DAuthorityPort`, `CanonicalCommitPort`, `CompileOutboxPort`, `AdmissionLedgerPort`, `PublicationDecisionPort`, `GidDecisionPort`.
   - `memory-authorization` (`L1`): `memory-domain` (issues `AuthorizationEvidence`; holds zero D Fence persistence authority).
   - `memory-context`: `memory-domain`.
   - `memory-storage-sqlite` (`L2`): `memory-storage`, `memory-domain` (owns `SqliteUnitOfWork` infrastructure, canonical tables, FTS5 tables, read-only Fence projections).
   - `memory-event-store-sqlite` (`L3`): `memory-event-store`, `memory-storage-sqlite`, `memory-domain` (sole physical adapter for the 7 Ports including `AuthoritativeForgetFence` and migrated `AdmissionStore` tables; uses `memory-storage-sqlite` **strictly** for shared `SqliteUnitOfWork` handle).
   - `memory-store` (`L3`): `memory-storage`, `memory-event-store`, `memory-domain` (Port composition facade + issues `ForgetFenceEvidence` / `CommitEvidence`; exposes NO unguarded raw storage write bypassing D Fence).
   - `memory-runtime` (`L4`): `memory-domain`, `memory-authorization`, `memory-store` (sole `VerifiedReadAuthority` verification boundary; owns `DerivedIndexWatermark`).
   - `memory-compiler` (`L4`): `memory-domain`, `memory-context`, `memory-authorization`, `memory-store`, `memory-event-store` (**removes `rusqlite`, `memory-event-store-sqlite`, and `default = ["sqlite"]`**; transfers `AdmissionStore`'s 8 SQLite tables' DDL to `memory-event-store-sqlite`, retaining business gate `final_publication_gate` via Ports).
   - `agent-integration`: `memory-domain`, `memory-runtime` (and/or validated context boundaries from `memory-context`; NO direct SQLite access).
   - `bmcp-protocol`: pure protocol/schema crate (`serde`, `serde_json`, `sha2` only); zero Memory/Authz/Storage deps.
   - `bmcp-server`: composition root for MCP server (`bmcp-protocol`, `memory-domain`, `memory-authorization`, `memory-storage`, `memory-event-store`, `memory-storage-sqlite`, `memory-event-store-sqlite`, `memory-store`, `memory-runtime`; Phase 2 adds `memory-compiler`).
   - `brain-cli`: composition root invoking `memory-runtime` Application Facade + wiring adapters (MUST NOT call SQLite adapters directly as business APIs or re-implement Forget/VerifiedRead).
   - `benchmarks/brain-bench`: test/benchmark workspace member only (per **`NT-10`**, must include concurrent Forget+Read/Index, multi-tenant scan, oversized scope, long-reader WAL growth, T1/T2 latency, crash recovery, idempotent retry — must NOT justify production safety by bypassing `memory-runtime`).
4. **Single SQLite Write Coordinator (`BR-01` & `NT-06`)**: Distinguish `Same physical file` / `Same Connection` / `Same Transaction` / `Same logical authority`. One coordinator creates `SqliteUnitOfWork` and opens a single `BEGIN IMMEDIATE` producing `&mut ActiveWriteTx`; adapters MUST NEVER open nested transactions, implicit second connections, or commit separately. Lock timeout, busy retry limits, WAL init, migration write locks, and full-table rollback verification are mandatory (`[待实测校准]`).

**Gates**: `RT-01`, `RT-19`, `RT-20` (+ `NT-01`, `NT-06`, `NT-10`).

---

### `#2181` — Single D Authority, Atomic Projections, Anti-Forgery Evidence & Watermarks
**Frozen Decisions**:
1. **D Authority Single Source of Truth**: `memory-event-store-sqlite` (`AuthoritativeForgetFence` via `DAuthorityPort`) is the **sole persistent authority** for D Fence/Cursor. `memory-storage-sqlite::{authoritative_canonical_fences, canonical_forget_fences, canonical_authority_watermarks}` are **strictly read-only/derived projections** satisfying `StorageFenceProjection <= AuthorityFence`. `memory-authorization::ForgetFence` is pure policy evaluation.
2. **Eliminate Split-Brain (`BR-01`)**: Every Forget/Canonical/Index write executes in ONE `&mut ActiveWriteTx` in fixed sequence:
   `1. Validate caller/Scope/Epoch/D Authority -> 2. Write/Advance D Fence -> 3. Sync Storage Fence Projection -> 4. Apply fenced Canonical mutation -> 5. Record Index invalidation/rebuild-required -> 6. COMMIT`.
   - **FORBIDDEN**: Re-querying potentially stale local Storage Fence projection to override/decide D Authority inside a write tx; `fts5.rs` (`Self::is_fenced()` + self-started `transaction_with_behavior`) loses independent D authority & nested tx creation.
3. **Anti-Forgery Evidence (`BR-02`)**:
   - Delete external `AuthorityProvider: Sealed` trait trap.
   - `AuthorizationEvidence` (`memory-authorization`), `ForgetFenceEvidence` & `CommitEvidence` (`memory-store`) have private fields, **FORBID `#[derive(Deserialize)]`** (and default-forbid `Serialize`), forbid `new_unchecked()` / `From<u64>`.
   - `VerifiedReadAuthority::verify(&AuthorizationEvidence, &ForgetFenceEvidence, &CommitEvidence)` (`memory-runtime`) validates cross-evidence binding across **all 7 dimensions**: `Principal`, `Tenant`, `Scope`, `Operation`, `PermissionEpoch`, `ForgetFence`, `CanonicalCommit`. Any mismatch, staleness, or unknown field fails closed.
4. **Watermark Convergence (`BR-02b`)**: Keep `memory-storage::IndexWatermark` (persisted state) distinct from `memory-runtime::DerivedIndexWatermark` (verified runtime state) linked by **one explicit, auditable pure conversion function** that NEVER fabricates `verified_generation` or defaults `has_gap = false`.

**Gates**: `RT-01`, `RT-02`, `RT-03`, `RT-04`, `RT-05`, `RT-06`, `RT-07` (+ `NT-01`, `NT-05`, `NT-06`).

---

### `#2182` — Two-Stage Forget (`T1`/`T2`), `L1`–`L4` Assurance & Mandatory Lexical Fallback
**Frozen Decisions**:
1. **Strict T1 / T2 Lifecycle Separation (`BR-04`)**:
   - **T1 (Online Forget Completion — ms target)**: Atomic single-tx update of D Fence + Storage Fence Projection + Index invalidation + durable cleanup task enqueue -> `COMMIT`. After `COMMIT`, ALL subsequent reads/writes fail-closed immediately. T1 **MUST NOT wait for `VACUUM`, WAL checkpoint `TRUNCATE`, or global connection close**.
   - **T2 (Offline Maintenance-Window Purge — async SLA)**: Independent durable worker executes external-content FTS5 `'delete'` (exact original rowid + indexed column values) / `rebuild` (ONLY after canonical Forget state committed) / `PRAGMA secure_delete=ON` + FTS5 `'secure-delete'=1` verification (`SQLite >= 3.42.0` runtime check) / WAL checkpoint / `VACUUM` (never inside active tx) / pool & handle maintenance / backup & snapshot purge / Canary byte-scan zero-hit proof. Long-reader blocking triggers retry/alert without rolling back T1.
2. **`L1`–`L4` Assurance Levels**:
   - `L1 Logical Suppression`, `L2 Index Erasure`, `L3 SQLite Artifact Purge` (controlled SQLite DB + WAL/SHM/Journal artifacts; excludes OS snapshots/SSD wear-leveling/unmanaged backups unless included), `L4 Media-Level Irrecoverability` (requires validated encryption + key destruction; **plaintext SQLite MUST NEVER claim L4**).
3. **Unified Production Retrieval Default**: Until FTS5 clears `SC-04..18`, `TAB-G1..G5`, and erasure gates, **ALL production search paths MUST use `Lexical Fallback`** (FTS5 allowed ONLY for offline/shadow eval, NEVER returning results or participating in admission via feature/flag/env).
4. **Bounded Lexical Fallback (`NT-05`)**: Must bound max scan bytes, max versions, max tokens, max candidates, timeout (`[待实测校准]`), enforce Scope/Lifecycle/D Fence/Epoch filtering, deterministic ordering & tie-breaker, and **re-verify authority snapshot before returning results** (abort/fail-closed if Epoch/Fence moved mid-scan).

**Gates**: `RT-01`, `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` (+ `NT-04`, `NT-05`, `NT-06`, `NT-10`).

---

### `#2183` — Orthogonal 4-Object Context, `S0`/`S3` Fix & Two-Layer Prompt/Wire Contract
**Frozen Decisions**:
1. **Fix `memory_projection.rs` Inversion (`NT-02`)**: Canonical ordering fixed as `Stage0Full` (Full) → `Stage1Compressed` → `Stage2Pointer` → `Stage3Offloaded` (Offloaded). `promote` moves `Stage3 -> Stage0`; `demote` moves `Stage0 -> Stage3`. Synchronously fix enum docs, `promote()`, `demote()`, `classify()`, Region-granular state, `RegionDigest`, tests, AND provide explicit legacy serde decode mapping: `old S0 -> Stage3Offloaded`, `old S1 -> Stage2Pointer`, `old S2 -> Stage1Compressed`, `old S3 -> Stage0Full`.
2. **Localized `new_entity_or_symbol_jump`**: Upgrades **only affected Region** toward `Stage0Full`; MUST NOT globally reset unrelated Regions (prevents KV-cache busting).
3. **Minimal `ThinkingView` Extension (`NT-04`)**: Preserve `RecoverableRef`, `ThinkingWindow`, `RetentionPolicy`; add `ViewId`/`ViewRef` + `ViewLifecycle (Active/Expired/Archived)` PLUS orthogonal resolvability/authority states (`ReferenceResolvable`, `BodyRecoverable`, `BodyAuthoritative`, `BodyForgotten`). `HostMessageAnchor` is locator/audit only (NEVER authoritative body); `BodyAlias` is authoritative recovery path and MUST re-verify D Fence + Permission Epoch on read. Separate `ThinkingWindow.k` (prompt window) from `RetentionPolicy` (storage TTL).
4. **Two-Layer Prompt / Wire Model (`BR-03`)**:
   - **Layer 1 (Brain Semantic Regions)**: `00 SYSTEM_DEVELOPER` → `01 STABLE_MEMORY_ANCHORS` → `02 CACHE_BREAKPOINT` → `03 MEMORY_PROJECTION` → `04 ZONE_B_RECALL` → `05 THINKING_WINDOW` → `06 HOST_STATE_READBACK` (turn-bound) → `07 CONVERSATION_HISTORY` → `08 CURRENT_USER_REQUEST` → `09 FINAL_RESPONSE_CONSTRAINTS`.
   - **Layer 2 (Provider Wire Adapter)**: Maps semantic regions into valid Provider messages preserving alternating `User/Assistant` roles, intact `ToolCall`/`ToolResult` pairing, turn-bound `Host State Read-Back` (`Visible`/`Redacted`/`Hidden` — never masquerading as historical `Assistant` output), and structural **`CacheBreakpoint` metadata** (containing `provider`, `model`, `prefix_digest`, `schema_digest`, `cache_policy` per **`NT-03`**, never emitted as a fake chat message).
   - **Cache Policy Semantic Equivalence (`NT-09`)**: `High-Cache`, `Balanced` (recommended default), `Low-Cache` MUST yield identical Authorization, Forget Visibility, Canonical Data, Conversation Ordering, and Trust/Taint. `High-Cache` tail rotation operates ONLY on whole `ConversationTurn` units (never splitting `ToolCall`/`ToolResult`). Provider cache thresholds reside in Adapter Capability tables (`[待实测校准]`), not global constants.
   - **No Silent Truncation**: Over-budget triggers Brain replanning or Fail-Closed rejection; Host Adapters NEVER silently drop protected entries. Forget/Epoch invalidation runs 10-step cleanup before regenerating `RegionDigest`.

**Gates**: `RT-08`, `RT-09`, `RT-10`, `RT-11` (+ `NT-02`, `NT-03`, `NT-04`, `NT-09`).

---

### `#2184` — Offline Calibration Suite (`[待实测校准]` Governance)
**Frozen Decisions**:
1. Structure, metrics, and hard safety invariants are frozen; runtime numeric parameters remain **`[待实测校准]`**: `Ephemeral vs K-turn` default, `ThinkingWindow.k`, `ProjectionThresholds`, search/context/token budgets, candidate caps, timeouts, P95 latency, T1/T2 SLAs, Provider cache thresholds, significance/sample bounds.
2. `Ephemeral vs K-turn` selected via Calibration Suite tradeoffs on recovery fidelity, Forget latency/completeness, token/storage cost, and P95 latency. **Security gates NEVER trade off for recall or cache hit rate.**
3. Concurrent stress scenarios (`NT-10`) in `brain-bench` are mandatory calibration inputs.

**Gates**: `RT-08`, `RT-10`, `RT-11`, `RT-12`, `RT-17`, `RT-20` (+ `NT-03`, `NT-04`, `NT-05`, `NT-09`, `NT-10`).

---

### `#2185` — Temporal Semantics, `Fact -> Claim` & CAS/Lease Linearizability
**Frozen Decisions**:
1. Phase 1 strictly separates 3 non-interchangeable time/order fields: **`Event Time`** (world event), **`Recorded Time`** (system ingestion), **`Logical Commit Order`** (canonical `CanonicalCommitCursor`). Client timestamps NEVER dictate commit order.
2. Keep `FactRevision -> ClaimRevision` 1:N multiplicity, gated by Canonical Commit + Authz boundaries, preserving Provenance/Trust/Taint across revisions.
3. CAS/Lease writes MUST **re-validate current `PermissionEpoch` + `ForgetFenceCursor` + `ExpectedAggregateRevision` inside the commit boundary** (`ActiveWriteTx`), not solely at prepare/read time.
4. Full `valid-time`/`system-time` bitemporal queries remain Phase 2 unless explicitly prioritized by Owner.

**Gates**: `RT-03`, `RT-05`, `RT-06`, `RT-07` (+ `NT-01`, `NT-10`).

---

### `#2186` — BMCP `1.2.17` Caller Auth, Continuous Taint & Declarative Parity
**Frozen Decisions**:
1. **Phase 1 Read-Only Surface**: `bmcp-protocol` (`1.2.17`) branch count != Server Tool Catalog. Phase 1 exposes ONLY `ProtocolDiagnostics` + authorized `MemoryRead` (`memory.search_candidates`, `memory.read_verified`). All writes/publish/principal-switch/admin ops are forbidden in Phase 1. Phase 2 adds Compiler writes, Agent Principal Registry, Provenance Admission, Outbox/ACK, Recompile Orchestration behind Port boundaries.
2. **Zero-Trust Caller Auth (`BR-05`)**: `CallerAuthenticator` MUST derive `AuthenticatedCaller` (private fields) from trusted `TransportContext` (HTTP / mTLS / controlled stdio process identity). `JSON-RPC params.principal_id` and client namespace fields are untrusted inputs and MUST NEVER establish identity or override `AuthenticatedCaller`.
3. **Verified Read != Trusted Content (`BR-05b`)**: Both `memory.search_candidates` and `memory.read_verified` MUST attach `ProvenanceRecord`, `ContentTrust`, and `TaintSet` (`untrusted_source`, `derived_from_untrusted`). Taint propagates irreversibly through search, read, compression, summary, projection, caching, and agent hops.
4. **Single-Source Tool Catalog & 8+ Parity CI (`NT-07`, `NT-08`)**: Single `tool_catalog.rs` (`ToolDescriptor` separating `ToolIdentity`, `InputSchema`, `OutputSchema`, `RequiredCapability`, `RequiredPrincipalClass`, `RequiredScope`, `AllowedPhase`, `ExecutionHandler`, `OutputTaintPolicy`) generates `tools/list`, `tools/call` dispatch, and Authz rules. `tools/list` visibility never substitutes for `tools/call` runtime re-authorization. Parity CI checks `Schema<->Dispatch`, `Catalog<->Authz`, `OutputSchema<->ActualReturn`, `InputParity`, `PhaseParity`, `IdentityParity`, `EffectParity`, and fail-closed defaults on unknown/unauthorized tools.

**Gates**: `RT-15`, `RT-16`, `RT-17`, `RT-18`, `RT-20` (+ `NT-07`, `NT-08`).

---

## 2. Red-Team Acceptance Gate Registry (`RT-01`..`RT-20`)

| Gate | Requirement Summary | Primary Issues | Status |
|---|---|---|---|
| `RT-01` | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof | `#2180`, `#2181`, `#2182` | Pending |
| `RT-02` | FTS writes gated by current D Authority; no local projection self-decision | `#2181`, `#2182` | Pending |
| `RT-03` | Concurrent Forget/Read/Index fails closed with zero split-brain | `#2181`, `#2182`, `#2185` | Pending |
| `RT-04` | Evidence structs reject `serde` deserialization & unchecked construction | `#2181` | Pending |
| `RT-05` | Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected | `#2181`, `#2185` | Pending |
| `RT-06` | PermissionEpoch advance invalidates stale Evidence | `#2181`, `#2185` | Pending |
| `RT-07` | `IndexWatermark -> DerivedIndexWatermark` single auditable conversion preserving gaps/unknowns | `#2181` | Pending |
| `RT-08` | Multi-turn User/Assistant history ordering intact across Region Stage changes | `#2183`, `#2184` | Pending |
| `RT-09` | Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound | `#2183` | Pending |
| `RT-10` | `High-Cache` / `Balanced` / `Low-Cache` satisfy 5 semantic-equivalence invariants | `#2183`, `#2184` | Pending |
| `RT-11` | `High-Cache` tail rotation rotates whole `ConversationTurn`s preserving `ToolCall`/`ToolResult` | `#2183`, `#2184` | Pending |
| `RT-12` | T1 online Forget completes without waiting for `VACUUM` or global connection close | `#2182`, `#2184` | Pending |
| `RT-13` | T2 maintenance retries cleanly when blocked by long-running readers | `#2182` | Pending |
| `RT-14` | WAL / SHM / Journal / Backup purge state independently auditable | `#2182` | Pending |
| `RT-15` | BMCP rejects/ignores untrusted `params.principal_id`; uses `TransportContext` identity | `#2186` | Pending |
| `RT-16` | Unauthorized principal blocked from cross-tenant search/read (fail-closed) | `#2186` | Pending |
| `RT-17` | `Untrusted` Taint persists across Search, Read, Compression, Projection | `#2184`, `#2186` | Pending |
| `RT-18` | BMCP `Schema<->Dispatch<->Authz`, `OutputSchema<->Return`, and unknown-tool deny CI parity | `#2186` | Pending |
| `RT-19` | `memory-compiler` removes `rusqlite` & `default = ["sqlite"]` | `#2180` | Pending |
| `RT-20` | Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI | `#2180`, `#2184`, `#2186` | Pending |

---

## 3. Owner Sign-Off & Vector Index Addendum (`2026-12-02 18:10`)

- **Owner Approval (`OD-01..OD-04`)**: Owner approved advancing execution under V3:
  - `OD-01`: Single physical `brain.sqlite` default + `memory-event-store-sqlite -> memory-storage-sqlite` shared `SqliteUnitOfWork`.
  - `OD-02`: T1 (ms atomic suppression) / T2 (async physical purge) split; plaintext SQLite capped at L3 disclosure unless/until encrypted L4 key-destruction exists.
  - `OD-03`: `CachePolicy::Balanced` default; `Ephemeral vs K-turn` and all `[待实测校准]` parameters routed through `#2184` Calibration Suite.
  - `OD-04`: Full bitemporal & BMCP writes/agent registry remain Phase 2.
- **Vector Index Addendum (`#2206` `crates/memory-storage-sqlite/src/vector_index.rs` verified on `origin/main @ 44b05c15dc`)**:
  - `SqliteVectorIndex` stores caller-provided `embedding_json` inside SQLite (`vector_documents`, `vector_watermarks`, `vector_forget_fences`) for brute-force cosine similarity; it is **not** an external ANN/vector database or local embedding model (per `R13`, external vector DB/ANN/embedding runtime remains Phase 2).
  - Under `#2180/#2181/#2182`, `SqliteVectorIndex` MUST adopt the exact same single-authority discipline as `fts5.rs`: eliminate standalone `vector_forget_fences` authority divergence and self-started transactions (`self.connection.transaction_with_behavior(...)`), binding all writes/Forgets to shared `SqliteUnitOfWork` + `DAuthorityPort` (`StorageFenceProjection <= AuthorityFence`).
