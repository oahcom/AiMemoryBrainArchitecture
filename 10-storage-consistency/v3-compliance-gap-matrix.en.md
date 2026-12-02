---
document_metadata:
  domain: storage-index
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "D:\\code\\opencode-supervisor\\research_reports\\ARCH_FREEZE_2180_2186_V3.md"
        - "D:\\code\\opencode-supervisor\\OWNER_RULING_20261201.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static read-only audit against origin/main @ 97f68978b7. No cargo test, no fault injection, no crash-recovery run was executed. Every verdict is a code-reading verdict, not an acceptance-gate verdict."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Candidate
    canonical_scope: "V3 frozen contract (#2180-#2186) compliance gap matrix: clause-level code evidence and RT gate status"
    canonical_scope_id: "storage-index/v3-compliance-gap-matrix"
    canonical_scope_keywords:
      - v3-compliance-gap
      - rt-gate-status
      - storage-consistency
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# V3 Frozen Contract (`#2180`–`#2186`) Compliance Gap Matrix

**Status: CANDIDATE**

- Audited target: `oahcom/AiMemoryBrainArchitecture`, `origin/main @ 97f68978b7` (`docs(m19): entry docs 07-10 ... (#2247)`).
- Authoritative inputs: `ARCH_FREEZE_2180_2186_V3.md` (`OD-01..04`, `BR-01..07`, `NT-01..10`, `RT-01..RT-20`) and `OWNER_RULING_20261201.md`.
- Method: read-only code evidence (`rg` across the repository plus targeted reading), with `file:line` for every clause. **No change was made to `crates/`, `.github/`, scripts, or baselines.**
- Honesty statement: **no test was run in this pass.** `RT-xx` statuses are static code-evidence verdicts and may only be `VIOLATED`, `PARTIAL`, or `NOT-VERIFIED`. No `RT-xx` gate has passed.
- Evidence dimensions kept separate: static code evidence / dynamic acceptance evidence / Owner approval state / CI gate state are four independent dimensions. This document supplies only the first; the other three are absent for this pass.

## 0. Verdict convention and summary

### 0.1 Verdict convention

| Evidence type | Meaning | Used for |
|---|---|---|
| `DIRECT` | Violating code or configuration read directly (for example the literal `default = ["sqlite"]`, `VACUUM` inside one function, a fixed path construction) | most `VIOLATED` rows |
| `NAME-ABSENCE` | A symbol named by the contract has 0 hits, cross-checked against equivalent names | Port / Evidence / Tool / Taint |
| `STRUCTURAL` | A structural fact (duplicate definition, public field, wrong crate) is directly observable | `NT-01` |
| `NEGATIVE` | A mechanism is absent (no `secure_delete`, no canary, no lexical fallback) | `RT-13/14`, `#2182` |

**Convention statement**: `NAME-ABSENCE` and `NEGATIVE` are weak evidence; they prove only that "a thing under that name/mechanism does not exist", not that "the capability does not exist". Every `VIOLATED` resting on them carries an equivalent-name cross-search or a direct code path. Every gate that can only be judged structurally, not behaviourally, is written `NOT-VERIFIED`. **Structure present != capability passed; a local reject branch != consistency passed.**

### 0.2 Summary

| Item | Result |
|---|---|
| Nine required clauses | 8 `VIOLATED`, 1 `PARTIAL` (hardcoding sweep) |
| `RT-19` still violated | **Yes**: the contract text is "`memory-compiler` removes `rusqlite` & `default = ["sqlite"]`"; both remain, and 8 DDL statements remain in compiler source |
| `BR-07` 7 Ports | name hits **0 / 7**; related code structures found **7 / 7**; proven to conform to the Port contract **0 / 7**; 3 of them cannot even be shown to have a capability owner |
| `NT-01` four-domain duplicates | **2 definitions**: `CanonicalFenceTargetKind` once in each of two crates; all four cursor/epoch types in the wrong crate, `memory-domain` holds 0 |
| `SqliteUnitOfWork` | **0 occurrences** repository-wide |
| Suspected hardcoded points | **13** (10 map directly to calibration parameters named by the frozen text, 3 are adjacent findings) |
| Gates | See §9; actual output belongs to CI/PR records |

## 1. Search scope (the boundary of negative evidence)

- Search root: `crates/` (`*.rs`); `10-storage-consistency/` documents and `tests/` are not counted as "production implementation".
- Cross-search: every 0-hit conclusion is paired with an equivalent-name search:
  - `EventAcceptancePort` <- `EventStore` (hit)
  - `DAuthorityPort` <- `AuthoritativeForgetFence` (43 hits, a concrete struct)
  - `CanonicalCommitPort` <- `canonical_commit` / `canonical_commits` (hit data types and table, no commit interface)
  - `CompileOutboxPort` <- `compile_outbox` / `pending_compile_intents` (hit insert and read, no ack/complete)
  - `AdmissionLedgerPort` <- `AdmissionStore` (hit)
  - `PublicationDecisionPort` <- `final_publication_gate` (hit)
  - `GidDecisionPort` <- `gid_ledger` / `replay_gid` (only replay, no decision write)
- Not covered: crate doc comments, `docs/`, `*.md`, non-Rust implementations, generated code.

## 2. Clause -> Current State -> Verdict -> RT Gate

| Clause | Current state (code evidence) | Verdict | RT gate |
|---|---|---|---|
| **`OD-01` single `brain.sqlite`** | Owner approval at `OWNER_RULING_20261201.md:4` and `:48` ("single `brain.sqlite` default + shared `SqliteUnitOfWork`"). Two **independent requirements** both fail:<br>(a) **single physical file**: `crates/brain-cli/src/main.rs:651` `TemporaryDatabase::new("event")`, `:801` `TemporaryDatabase::new("storage")`, `:912` `TemporaryDatabase::new("admission")` build three default databases; `:552-577` `--store` / `--event-store` override only the first two, and the admission database is always its own file.<br>(b) **shared `SqliteUnitOfWork`**: 0 hits; `memory-event-store-sqlite/Cargo.toml:16-18` places `memory-storage-sqlite` only in `[dev-dependencies]`.<br>Two handles on one database: `SqliteEventStore::open(event_database_path)` (`:665`) and `AuthoritativeForgetFence::open(event_database_path)` (`:1561`). | **VIOLATED** | `RT-01`, `RT-19`, `RT-20` |
| **`RT-19` compiler drops SQLite** | Contract text (`ARCH_FREEZE...V3.md:155`): "`memory-compiler` removes `rusqlite` & `default = ["sqlite"]`". `crates/memory-compiler/Cargo.toml:9` still declares `rusqlite = { ..., optional = true }`; `:17` is still `default = ["sqlite"]`; `:18-22` keeps the three-way `sqlite` feature mapping. `crates/memory-compiler/src/admission.rs:427-486` still contains 8 `CREATE TABLE` statements (source declaration count, equal to 8 tables: `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations`); `memory-event-store-sqlite` received none of them (its own 7 tables: `authoritative_fence.rs:121,130`, `forget_fence.rs:64,70`, `lib.rs:203,214,219`). `final_publication_gate` is still at `admission.rs:952`. | **VIOLATED** (only for the "remove rusqlite and the default feature" clause) | `RT-19`, `RT-20` |
| **`BR-01` / `NT-06` single write coordinator** | `SqliteUnitOfWork` / `ActiveWriteTx`: **0** (`DIRECT` structural absence). 35 `transaction_with_behavior(Immediate)` calls across 10 `src` files (proves scattered entry points, **not** multiple write authorities); key sites: `fts5.rs:116,216,300,402`, `vector_index.rs:229,333,564,628`, `storage-sqlite/src/lib.rs:479,656,862,1072,1146,1546,1996,2048,2158`, 8 in `admission.rs`, `event-store-sqlite/authoritative_fence.rs:277,452,563`. 40 `Connection::open` calls (16 files), 8 production: `admission.rs:405,415`, `authoritative_fence.rs:116,168,753`, `forget_fence.rs:95`, `event-store-sqlite/lib.rs:165,184`. Per-class authority matrix in §3.1. | **VIOLATED** | `RT-01`, `RT-02`, `RT-03` |
| **`BR-07` 7 Ports** | See §3. `memory-event-store/src/lib.rs:67` exposes one monolithic trait `EventStore { accept / status / replay }`; all seven Port names have 0 hits. | **VIOLATED** | `RT-01` |
| **`NT-01` four non-interchangeable domains** | **Definition sites**: `PermissionEpoch` at `memory-authorization/src/lib.rs:176`; `CanonicalCommitCursor` / `LifecycleEventCursor` / `ForgetFenceCursor` at `memory-runtime/src/lib.rs:21,25,27`; `CanonicalFenceTargetKind` **duplicated twice** (`memory-storage-sqlite/src/authoritative_fence.rs:6`, `memory-event-store-sqlite/src/authoritative_fence.rs:77`); `memory-domain` holds **0**.<br>**Construction authority**: the 3 cursors are `pub u64` bare fields, externally constructible; `PermissionEpoch` has a private field and no `From<u64>`/`Default`.<br>**Semantic invariants**: each cursor derives `Ord`/`PartialOrd` and compares within its own type, but carries no version/epoch binding, so regression cannot be rejected; `fts5.rs:10` `IndexWatermark` additionally carries `generation`.<br>**Cross-domain conversion**: no `impl From<u64>` and no `fn max(` on these types, yet bare-field construction bypasses the "sole issuer" boundary.<br>`IndexWatermark` is also defined twice: `memory-runtime/src/lib.rs:30` and `fts5.rs:10`, plus `DerivedIndexWatermark` (`verified_read.rs:62`). | **VIOLATED** | `RT-05`, `RT-06`, `RT-07` |
| **`BR-02` unforgeable evidence** | `AuthorizationEvidence` / `ForgetFenceEvidence` / `CommitEvidence` have 0 hits; equivalent names (`Evidence` case-insensitive, `verify`, `verified_read`) found no type carrying the same duty, so all 10 evidence-lifecycle checks (issuer, binding to Principal/Tenant/Scope/Operation/Epoch/Fence/CanonicalCommit, consumer re-verification) have **no code to inspect**. The seal trap V3 orders deleted remains: `memory-runtime/src/verified_read.rs:194` `pub trait AuthorityProvider: private::Sealed` (`verified_read.rs:203-212` docs call it the only construction entry). | **VIOLATED** | `RT-04` |
| **`#2182` production retrieval default** | Contract text (`ARCH_FREEZE...V3.md:79`): "**ALL production search paths MUST use `Lexical Fallback`** (FTS5 allowed ONLY for offline/shadow eval ... via feature/flag/env)". `crates/brain-cli/src/main.rs:1419-1429` `collect_production_candidates` calls `search_fts5(Fts5SearchRequest { consistency: Strict })` directly; FTS5 has no feature/flag/env gate (`memory-storage-sqlite/Cargo.toml` declares no fts5 feature; `rg 'cfg(feature'` has 0 hits; only `MEMORY_SQLITE_*` test hooks at `lib.rs:1540,2848-2851`). `Lexical Fallback` has 0 implementations. **Limited**: this row judges only "production retrieval does not go through Lexical Fallback and FTS5 is not isolated"; it does not judge other FTS5 quality attributes. Owner ruling 4 keeps FTS5 at `TO_VALIDATE`; `SC-04..18`, `TAB-G1..G5`, and the erasure gates are incomplete, so the retrieval architecture itself is not accepted. | **VIOLATED** (limited to production-path isolation) | `RT-02`, `RT-12`, `RT-13`, `RT-14` |
| **`#2206` vector index** | See §4. | **VIOLATED** | `RT-01`, `RT-02`, `RT-03` |
| **`[pending calibration]` hardcoding** | See §5: 13 hardcoded values, 10 mapping directly to calibration parameters named by the frozen text, 3 adjacent findings. **Note**: a constant is not by itself a violation; the violation is that these values are fixed with no configuration injection point, conflicting with V3's requirement that `#2184` decide them. | **PARTIAL** | `RT-08`, `RT-10`, `RT-20` |

## 3. `BR-07` seven-port responsibility check

| Port | V3 duty | Current state (evidence) | trait / replaceable? | Verdict |
|---|---|---|---|---|
| `EventAcceptancePort` | Sole authoritative acceptance entry | `trait EventStore::accept` (`memory-event-store/src/lib.rs:88`) | trait, but merged with status/replay | **PARTIAL** |
| `DAuthorityPort` | D-authority decisions, Fence/Cursor issuance | `AuthoritativeForgetFence` concrete struct (`event-store-sqlite/authoritative_fence.rs`) with real write methods | No | **PARTIAL** |
| `CanonicalCommitPort` | Canonical Commit identity and commit | Only data types (`memory-domain/src/canonical_commit.rs:25,46`) and a table (`admission.rs:465`); no commit interface | No | **UNPROVEN** |
| `CompileOutboxPort` | Outbox persistence, claim, ack, retry | Only insert (`payload.rs:203`) and read-only `pending_compile_intents` (`lib.rs:331`; a test states "does not consume", `lib.rs:691`); no ack/complete | No | **UNPROVEN** |
| `AdmissionLedgerPort` | Authoritative admission ledger records | `AdmissionStore` concrete struct (`memory-compiler/src/admission.rs:398`), in the wrong crate | No | **PARTIAL** |
| `PublicationDecisionPort` | Publication decision and persistence | `final_publication_gate` (`admission.rs:952`) | No | **PARTIAL** |
| `GidDecisionPort` | GID decision and authority source | Only `GidReplay` / `replay_gid` (`storage-sqlite/src/gid_ledger.rs:43,177`); no decision write. The same crate's test `sc_owner_boundary.rs:177` states "no GID/COC coordinator, ... no terminal-decision authority exists in crates" | No | **UNPROVEN** |

Statistics:
- Name hits: **0 / 7**.
- Related code structures found: **7 / 7**.
- Proven callable Port duty (real business method plus replaceable interface): **4 / 7** (`EventAcceptancePort`, `DAuthorityPort`, `AdmissionLedgerPort`, `PublicationDecisionPort`).
- Proven to conform to "7 orthogonal Port traits": **0 / 7**.

Overall **VIOLATED**: the contract requires 7 replaceable orthogonal Ports; the code has 1 monolithic trait plus concrete structs, and 3 items have no capability owner evidence at all.

### 3.1 Write-authority ownership matrix (`BR-01`)

| Write class | Routed through a single coordinator? | Evidence |
|---|---|---|
| Event Acceptance | No | `SqliteEventStore::accept` starts its own transaction (`event-store-sqlite/lib.rs:408`) |
| Admission | No | `AdmissionStore` holds its own `Connection` (`admission.rs:405`) with 8 self-started transactions |
| Canonical Commit | No | `canonical_commits` table written directly by the compiler (`admission.rs:465`) |
| Forget Fence | No | `AuthoritativeForgetFence` starts its own transactions (`authoritative_fence.rs:277,452,563`) |
| Compile Outbox | No | `payload.rs:129` inserts in its own transaction |
| Publication | No | `final_publication_gate` runs in an `AdmissionStore` transaction (`admission.rs:959`) |
| GID terminal | No writer at all | Only `replay_gid` (`gid_ledger.rs:177`) |

Conclusion: 6 of 7 write classes hold their own transaction boundary and 1 has no writer; no cross-class coordinator exists. This directly conflicts with `#2180` §4's "ONE `BEGIN IMMEDIATE` -> `&mut ActiveWriteTx`".

## 4. `#2206` `SqliteVectorIndex` item-by-item check

| Item | Evidence | Static verdict |
|---|---|---|
| Independent fence table | `vector_index.rs:201-204` `CREATE TABLE vector_forget_fences (memory_id PRIMARY KEY, fence_cursor)` | Local projection table exists; **not proven to replace D issuance**, but it points against the `#2206` addendum's requirement to eliminate the independent `vector_forget_fences` authority divergence |
| Local fence synthesis | `:631-634` `fence_cursor = MAX(vector_forget_fences.fence_cursor, excluded.fence_cursor)` | Local MAX merge present (`DIRECT`) |
| Self-started write transactions | `:229`, `:333`, `:564`, `:628` | 4 sites (`DIRECT`) |
| Stale-write rejection | `:426` `FenceLag`, `:445` `CommitLag`, `:431-439` `Forgotten` | Three static reject branches found; **full coverage and runtime effectiveness unverified** |
| Read atomicity | `:673` `unchecked_transaction()`; watermark (`:676`), documents (`:700`), and fence (`:431` subquery) read on the same `transaction` handle | Static structure shows one index read transaction covering the listed reads; **no concurrency or fault-injection acceptance** |
| PermissionEpoch comparison | `:437-441` document epoch != watermark epoch yields `PermissionEpochMismatch` | Numerical comparison inside the index only; **does not prove both sides share one authoritative Epoch source** |
| Canonical Commit authoritative identity | Stores only `canonical_cursor: i64`, no authoritative Commit identity field | Unproven |
| Cross-component read atomicity | No shared snapshot boundary across FTS5 / Vector / ContextVersion / Forget Fence | **Unproven** (a single-index transaction cannot substitute for cross-component consistency) |
| Crash-recovery consistency | No recovery test run | **Unverified** |
| `ContextVersion` / Forget race | `load_version` / `load_latest_head` have no fence-race acceptance | **Unverified** |

## 5. Suspected hardcoded `[pending calibration]` points (13)

| # | Location | Hardcoded value | Mapping to the frozen text |
|---|---|---|---|
| 1 | `crates/brain-cli/src/main.rs:51` | `DEFAULT_RECALL_LIMIT = 32` | candidate caps (named) |
| 2 | `crates/memory-storage-sqlite/src/fts5.rs:724` | `limit: 20` | candidate caps |
| 3 | `crates/memory-storage-sqlite/src/lib.rs:53,60,72,78` | `busy_timeout(5s)` / `PRAGMA busy_timeout=5000` | `#2180` §4 "Lock timeout / busy retry limits `[pending calibration]`" |
| 4 | `crates/memory-compiler/src/admission.rs:406-407,416-418` | `busy_timeout 5s` + PRAGMA 5000 | Same |
| 5 | `crates/memory-storage-sqlite/src/conflict_store.rs:64,78` | `busy_timeout 5s` | Same |
| 6 | `crates/memory-storage-sqlite/src/context_version_store.rs:191-208` | `5000ms` / PRAGMA 5000 | Same |
| 7 | `crates/bmcp-server/src/lib.rs:13` | `DEFAULT_MAX_CONCURRENCY = 4` | concurrency caps |
| 8 | `crates/bmcp-server/src/lib.rs:14` | `DEFAULT_REQUEST_DEADLINE_MS = 5_000` | timeout |
| 9 | `crates/bmcp-server/src/lib.rs:16` | `MAX_REQUEST_BYTES = 1024 * 1024` | token/byte budget |
| 10 | `crates/memory-context/src/orthogonal/cache_policy.rs:175-178` | `promote_after_steps: 3`, `demote_at_disagreements: 2` | `ProjectionThresholds`, explicitly `[pending calibration]` |
| 11 | `crates/memory-authorization/src/break_glass.rs:7-11` | `900s` / `3600s` / `2` | adjacent finding (not named by the frozen text) |
| 12 | `crates/memory-authorization/src/delegation.rs:23` | `MAX_DELEGATION_DEPTH = 4` | adjacent finding |
| 13 | `crates/memory-authorization/src/payload_binding.rs:28` | `DIMENSIONS = 8` | adjacent finding; inconsistent with the 7-dimension binding in `#2181` §3, see §7.5 |

No `k = 8` (`ThinkingWindow.k` is not implemented), no `threshold = 0.7` (no float threshold), and no `timeout = 30` were found.

## 6. Supplementary clauses (`#2186` / `BR-05` / `BR-05b` / `NT-07` / `NT-08`)

| Clause | Current state (code evidence) | Verdict | RT gate |
|---|---|---|---|
| `#2186` Phase 1 read-only surface | `bmcp-server` registers only 3 tools: `validate_applied_delivery_evidence`, `digest_applied_delivery_evidence`, `validate_unified_1_2_17_envelope` (`crates/bmcp-server/src/lib.rs:390-392`, catalog `:403-421`, expected snapshot `:1250`). `memory.search_candidates` / `memory.read_verified` do not exist on the BMCP surface. | **VIOLATED** (limited to the BMCP Phase 1 exposure surface) | `RT-15`, `RT-16` |
| `BR-05` zero-trust caller auth | `CallerAuthenticator` / `AuthenticatedCaller` / `TransportContext` have 0 hits; `tools/call` reads `params.name` directly (`lib.rs:422-427`) with no identity derivation. | **VIOLATED** | `RT-15` |
| `BR-05b` taint propagation | `ProvenanceRecord` / `ContentTrust` / `TaintSet` have 0 hits. | **VIOLATED** | `RT-17` |
| `NT-07` / `NT-08` single tool catalog | `ToolDescriptor` / `tool_catalog.rs` have 0 hits; the catalog is `tools_catalog()` string concatenation (`lib.rs:403`), separate from the `match name.as_str()` dispatch (`:482`); no parity workflow found among the 31 workflows in `.github/workflows/` (`rg -i 'parity|tool_catalog' .github/workflows` has 0 hits). | **VIOLATED** | `RT-18` |

## 7. Additional evidence

1. **T1/T2 not decoupled**: `storage-sqlite/src/fts5.rs:399` `erase_and_reindex` performs the erase transaction (`:402`), `wal_checkpoint(TRUNCATE)` (`:482,496`), and `VACUUM` (`:492`) in one synchronous call. `VACUUM` runs after `tx.commit()` (`:480`), but the caller still waits for the whole call, so `RT-12`'s "must not wait for VACUUM" is unmet.
2. **Checkpoint busy status discarded**: `fts5.rs:481-489` reads the three columns returned by `PRAGMA wal_checkpoint(TRUNCATE)` into a tuple and **never checks them**, so busy (`1`) returns on the same path as success — silent success when a long reader blocks — and `RT-13` has no retry or alert. `secure_delete` 0 hits, canary 0 hits, backup purge 0 hits (`RT-14`).
3. **Local fence decision in `fts5.rs`**: `:585` reads the local `canonical_forget_fences`, `:594` reads `authoritative_canonical_fences`; `upsert_fts5_entry` calls `Self::is_fenced` inside its own transaction (`:113-116`). Violates `#2181` §2's prohibition on "re-querying potentially stale local Storage Fence projection to override/decide D Authority inside a write tx".
4. **`IndexWatermark` three-way split (`BR-02b`)**: `memory-storage` has no such type; two exist (`memory-runtime/src/lib.rs:30` with `applied_through: CanonicalCommitCursor`, and `fts5.rs:10` with `generation: i64`, `applied_canonical_cursor: i64`), plus `DerivedIndexWatermark` (`verified_read.rs:62`); no single auditable pure conversion function.
5. **Evidence dimension mismatch**: `payload_binding.rs:28` `DIMENSIONS = 8`, while `#2181` §3 cross-evidence binding has 7 dimensions.
6. **`AdmissionStore` sets its own PRAGMA**: `admission.rs:407,418` sets `journal_mode=WAL; synchronous=FULL; busy_timeout=5000` itself, conflicting with the centralized initialization required by `#2180` §4.

## 8. `RT-01..RT-20` gate-by-gate status

| Gate | Status | Basis |
|---|---|---|
| `RT-01` | **VIOLATED** | No `SqliteUnitOfWork` (structural absence); 6 of 7 write classes hold their own transaction boundary (§3.1) |
| `RT-02` | **VIOLATED** | `fts5.rs:113-116` reads the local fence projection to decide inside a write transaction |
| `RT-03` | **VIOLATED** | §3.1 matrix: no cross-class coordinator exists |
| `RT-04` | **VIOLATED** | The three Evidence types do not exist; the seal trap remains |
| `RT-05` | **VIOLATED** | Four types outside `memory-domain`; `pub u64` allows raw construction; `CanonicalFenceTargetKind` duplicated |
| `RT-06` | **NOT-VERIFIED** | No test run; statically `PermissionEpoch` has only a private field plus `new/value`, with no monotonic-advance code |
| `RT-07` | **PARTIAL** | `DerivedIndexWatermark` exists; the single auditable conversion is missing; the `has_gap` default path is unaudited |
| `RT-08` | **NOT-VERIFIED** | No test run; multi-turn ordering code exists |
| `RT-09` | **NOT-VERIFIED** | No test run; `ThinkingView` read-back isolation unverified |
| `RT-10` | **NOT-VERIFIED** | No test run; semantic equivalence of the three `CachePolicy` tiers unverified |
| `RT-11` | **NOT-VERIFIED** | No test run; tail rotation unverified |
| `RT-12` | **VIOLATED** | `erase_and_reindex` runs `VACUUM` synchronously (`fts5.rs:492`) |
| `RT-13` | **VIOLATED** | Checkpoint busy status discarded (`fts5.rs:481-489`); no retry or alert |
| `RT-14` | **VIOLATED** | No `secure_delete`, no canary, no backup purge |
| `RT-15` | **VIOLATED** | No `TransportContext` / `CallerAuthenticator` |
| `RT-16` | **VIOLATED** | No BMCP Phase 1 retrieval surface, so it cannot enforce cross-tenant isolation (limited to that surface) |
| `RT-17` | **VIOLATED** | No `TaintSet` / `ContentTrust` |
| `RT-18` | **VIOLATED** | No `ToolDescriptor`; no parity CI workflow found |
| `RT-19` | **VIOLATED** | `rusqlite` + `default = ["sqlite"]` still present |
| `RT-20` | **NOT-VERIFIED** | No test run; 14-crate topology alignment does not make any `RT-20` sub-item pass |

> This table is not evidence that any `RT-xx` passed. `PARTIAL` = some sub-items have static evidence, others are unproven; `NOT-VERIFIED` = dynamic acceptance not executed (which does not imply the absence of structural defects).

## 9. Gate procedure

- Bilingual gate: `python scripts/check_bilingual_docs.py` with `BASE_SHA` / `HEAD_SHA`, and `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
- Document governance gate: `python scripts/check_document_management.py --require-changed origin/main`.
- This document supplies static evidence only; **the actual output of both gates is out of scope for this document**.

## 10. Reproduction commands

```powershell
git fetch origin
git log -1 --format=%h origin/main
rg -n "SqliteUnitOfWork|transaction_with_behavior|Connection::open" crates
rg -n "pub trait" crates/memory-event-store/src
rg -n "pub struct (PermissionEpoch|ForgetFenceCursor|CanonicalCommitCursor|LifecycleEventCursor)" crates
rg -n "AuthorizationEvidence|ForgetFenceEvidence|CommitEvidence|AuthorityProvider" crates
rg -n "search_fts5|lexical.?fallback" crates
rg -n "vector_forget_fences|secure_delete|VACUUM" crates
rg -n "TemporaryDatabase::new" crates/brain-cli/src/main.rs
```
