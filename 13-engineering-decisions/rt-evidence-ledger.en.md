---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# RT-01–RT-20 Evidence Ledger (M20-RT-LEDGER-UPDATE)

## 1. Boundary of this ledger

This file records **measured evidence only**. It does not change the meaning of any gate status and does not replace the V3 contract text.
The normative basis remains §4 of `13-engineering-decisions/architecture-freeze-v3-contract.md` and the `#2180`–`#2186` clauses.

There are exactly four verdicts, and every verdict must trace to a run output or a static evidence command cited here:

| Verdict | Meaning |
|---|---|
| `PROVEN` | A test exists and actually ran, its output is quoted, and it covers every requirement of the V3 text |
| `PARTIAL` | Some requirements have evidence, the rest is missing, and the gap is listed item by item |
| `NO-TEST-EXISTS` | No test covers the gate at all |
| `PENDING` | A test exists but was not run / cannot run (reason stated) |

**The machine registry is not synchronised.** `scripts/ci/rt_gates.json` still lists `RT-01`–`RT-20` as `Pending`,
and `python scripts/ci/check_rt_gates.py` reports the following on this baseline (exit code 4):

```
RT SUMMARY: passed=0 failed=0 not_runnable=5 path_missing=15
RT gate evaluation: NOT READY (path_missing=15 not_runnable=5); no RT gate has a recorded passing run.
```

This file does not modify that JSON and does not claim any gate has passed. **No RT gate is judged `PROVEN` in this update.**

## 2. Evidence environment

- Baseline: `origin/main` = `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` (2026-12-03 03:01:30 +0800, `refactor(l0): single type identity, one IndexWatermark owner and one watermark conversion (AID-2026-831) (#2390)`)
- Workspace: a detached worktree of `origin/main`; `crates/`, the V3 contract text, the baselines and the checkers were not modified
- Toolchain: `cargo 1.100.0`, `gcc 16.2.0 (MinGW-W64 x86_64-ucrt-posix-seh)`, `CC=gcc`
- Commands actually run and their output (all `exit=0`):

```
cargo test -p memory-event-store-sqlite   -> 8 suites  passed=72  failed=0 exit=0
cargo test -p brain-cli                   -> 20 suites passed=88  failed=0 exit=0
cargo test -p memory-storage-sqlite       -> 22 suites passed=213 failed=0 exit=0
cargo test -p memory-compiler             -> 8 suites  passed=200 failed=0 exit=0
python -m pytest scripts/ci/test_rt_19_crate_layering.py -q  -> 8 passed in 0.29s
python -m pytest scripts/ci/test_rt_20_crate_graph.py -q     -> 5 passed in 0.10s
```

573 tests passed in total, 0 failed.

## 3. Item-by-item verdicts for the four work items

### RT-01 — `D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof`

V3 §4, verbatim:

> `RT-01` | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof

`#2180` §4, verbatim:

> One coordinator creates the `SqliteUnitOfWork`. One `BEGIN IMMEDIATE` establishes the active write transaction and exposes `&mut ActiveWriteTx` to the participating adapters. Adapters must not start nested transactions, implicitly open a second connection for the same logical write, or commit independently.

> The following are mandatory verification areas:
> - Lock-timeout behavior.
> - Busy-retry behavior.
> - WAL initialization.
> - Migration write-lock behavior.
> - Full-table rollback verification.

**Status**: `PARTIAL`

**Evidence**:

| Sub-requirement (V3 fragment) | Evidence | Verdict |
|---|---|---|
| D Fence + Storage Projection inside one UoW | `crates/memory-storage-sqlite/tests/uow_atomicity.rs:128` `uow_atomicity_rolls_back_fence_and_index_together` ran green (inside the 213 passed of `memory-storage-sqlite`) | Met (single test) |
| 7 Ports in a single UoW | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (the `planned_test_path` in `scripts/ci/rt_gates.json`) does not exist; `check_rt_gates.py` reports `PATH_MISSING` | Missing |
| `Adapters must not start nested transactions … or commit independently` | Static counter-evidence: `git grep -c "transaction_with_behavior" origin/main -- crates/` yields **28** hits over 9 files (`memory-compiler/src/admission.rs` 8; `memory-event-store-sqlite/src/{admission_ledger.rs 1, authoritative_fence.rs 3, lib.rs 1, payload.rs 1}`; `memory-storage-sqlite/src/{authoritative_fence.rs 1, conflict_store.rs 3, context_version_store.rs 1, lib.rs 9}`), all self-opening `TransactionBehavior::Immediate` | Not met (no test proves they neither nest nor commit independently) |
| Nested-transaction API removed (half of `#2357`) | `git grep -c "begin_nested" origin/main -- crates/` → 0 hits | Partial (the API surface is gone, the 28 self-opened transactions remain) |
| full rollback proof | The same `uow_atomicity_rolls_back_fence_and_index_together` covers fence+index rollback; whole-table rollback is not covered | Partial |
| Lock-timeout / Busy-retry behavior | `uow_atomicity.rs:311` `uow_begin_retries_and_succeeds_after_lock_release`, `:372` `uow_begin_returns_lock_busy_after_retry_exhaustion`, `:433` `uow_begin_does_not_retry_non_busy_sqlite_errors` all ran green | Met (UoW level) |
| WAL initialization / Migration write-lock behavior | No corresponding test file or assertion | `NO-EVIDENCE` |

**Gap**: There is still no single-UoW test for the 7 Ports; 9 files (including 9 sites in `memory-storage-sqlite/src/lib.rs`) still open 28 `BEGIN IMMEDIATE` transactions themselves, and no test asserts that adapters do not nest transactions, commit independently or open a second connection; WAL initialization and the migration write lock are unverified.

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

### RT-02 — `FTS writes gated by current D Authority; no local projection self-decision`

V3 §4, verbatim:

> `RT-02` | FTS writes gated by current D Authority; no local projection self-decision

`#2182` §4 / §5 and hard constraint 5 of §5, verbatim:

> Until FTS5 clears SC-04–SC-18, TAB-G1–G5, and the applicable erasure gates, ALL production search paths MUST use Lexical Fallback.

> FTS5 must never return production search results.
> FTS5 must never participate in admission decisions.
> No feature flag, environment variable, or alternate execution path may bypass this restriction.

> Lexical Fallback must enforce bounded resource consumption. The following limits remain `[pending empirical calibration]`:
> - Maximum scan bytes.
> - Maximum versions.
> - Maximum tokens.
> - Maximum candidates.
> - Maximum execution time.

> Before returning results, it must re-verify the authority snapshot. If the Epoch or Fence changes during the scan, the operation must abort or fail closed; it must not return results based on a stale authority snapshot.

**Status**: `PARTIAL`

**Evidence**:

| Sub-requirement (V3 fragment) | Evidence | Verdict |
|---|---|---|
| ALL production search paths MUST use Lexical Fallback | `git grep -c "search_fts5" origin/main -- crates/brain-cli/` → 0; `git grep -c "fts5" origin/main -- crates/brain-cli/src/` → 0 | Met (static evidence) |
| FTS writes gated by current D Authority | `crates/memory-storage-sqlite/tests/uow_atomicity.rs:237` `uow_fts_write_path_requires_active_write_tx` ran green; `:476` `rt02_stale_when_cursor_advances_without_generation_change` ran green | Met (write path + stale detection) |
| FTS5 must never participate in admission decisions | Same static 0 hits; no test asserts that FTS5 stays out of admission decisions | Partial |
| Bounded: max scan bytes / versions / tokens / candidates / execution time | Five constants at `crates/brain-cli/src/main.rs:57-61`: `DEFAULT_RECALL_MAX_SCAN_BYTES`, `DEFAULT_RECALL_MAX_VERSIONS`, `DEFAULT_RECALL_MAX_TOKENS`, `DEFAULT_RECALL_MAX_CANDIDATES`, `DEFAULT_RECALL_TIMEOUT_MS`, each carrying `// [待实测校准]`; CLI overrides at `main.rs:566-694`; enforcement in `collect_lexical_candidates` (`main.rs:1610`) and `main.rs:1638/1657/1682/1747` | Partial: all five are **code-literal constants**, not configuration-driven, and uncalibrated |
| Deterministic truncation once a budget fires | `main.rs:3702` `bounded_lexical_scan_truncates_on_max_versions` (asserts `!complete`, `stop_reason == MaxVersions`, `scanned_versions == 1`); `main.rs:3741` `bounded_lexical_truncation_reaches_the_gate_as_an_index_gap` (a truncated scan must not be admitted as complete) | Partial: only `max_versions` is exercised; `max_scan_bytes`/`max_tokens`/`max_candidates`/`timeout` have no dedicated case |
| deterministic ordering and a deterministic tie-breaker | `main.rs:3797` `bounded_lexical_order_is_deterministic` (score desc, commit sequence desc, memory id asc; repeated scans agree) | Met |
| Re-verify the authority snapshot before returning; fail closed if Epoch/Fence changes | `main.rs:1029` and `main.rs:1116` call `revalidate_cli_authority_snapshot` (implementation `main.rs:2112`); `main.rs:3081` `legacy_version_forget_is_detected_by_cli_authority_snapshot_and_revalidation` asserts that a fence advance during the scan makes revalidation return `Err` | Met (has a test) |

**Gap**: The five NT-05 budgets remain `[待实测校准]` code literals rather than configuration-driven, calibrated values; only `max_versions` has a truncation case, while `max_scan_bytes`/`max_tokens`/`max_candidates`/`timeout` have no dedicated test; the "FTS5 must never participate in admission" clause is backed only by static 0 hits, with no assertion.

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

### RT-19 — `memory-compiler` removes `rusqlite` & `default = ["sqlite"]`

V3 §4, verbatim:

> `RT-19` | `memory-compiler` removes `rusqlite` & `default = ["sqlite"]`

`#2180` §3, verbatim, for that crate:

> `memory-compiler` | L4 | Depends on `memory-domain`, `memory-context`, `memory-authorization`, `memory-store`, and `memory-event-store`. Removes `rusqlite`, `memory-event-store-sqlite`, and `default = ["sqlite"]`. Moves the eight `AdmissionStore` SQLite table DDL definitions to `memory-event-store-sqlite`, while retaining `final_publication_gate` through Ports.

**Status**: `PARTIAL`

**Evidence**:

| Sub-requirement (V3 fragment) | Evidence | Verdict |
|---|---|---|
| removes `default = ["sqlite"]` | `crates/memory-compiler/Cargo.toml`: `[features] default = []` | Met |
| removes `rusqlite` | The same file still declares `rusqlite = { version = "0.43.0", features = ["bundled"], optional = true }`; `crates/memory-compiler/src/admission.rs:140` still has `impl From<rusqlite::Error> for AdmissionError` (gated by `#[cfg(feature = "sqlite")]`) | Not met (`optional = true` only gates feature activation; it is not a removal) |
| removes `memory-event-store-sqlite` | The same file still declares `memory-event-store-sqlite = { path = "...", optional = true }` | Not met |
| Moves the eight `AdmissionStore` SQLite table DDL definitions to `memory-event-store-sqlite` | `crates/memory-compiler/src/admission.rs` has 0 `CREATE TABLE` hits; `crates/memory-event-store-sqlite/src/` carries the eight admission tables: `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` | Met |
| retaining `final_publication_gate` through Ports | `crates/memory-event-store/src/admission.rs:224` `pub trait AdmissionLedgerPort` (16 methods, including `with_immediate_tx`); `:99` `pub trait AdmissionTx` (19 methods); `crates/memory-event-store-sqlite/src/admission_ledger.rs` implements it in 996 lines | Met |
| Whether the gate test itself proves "removed" | `python -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → 8 passed; but that test is a **ratchet over a pending-removal baseline**: `scripts/ci/rt19_pending_removal.json` still registers `memory-compiler -> rusqlite` (`V3-COMPILER-RUSQLITE`) and `memory-compiler -> memory-event-store-sqlite` (`DEP-ADAPTER-02`), and the module docstring states "Nothing here claims RT-19 passed gate acceptance." | What passes is "no new edges", not "removed" |

**Gap**: `rusqlite` and `memory-event-store-sqlite` remain optional direct dependencies of `memory-compiler`; the RT-19 gate test only ratchets `head ⊆ base` against the existing pending-removal debt and does not prove the removal is complete.

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

### RT-20 — Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI

V3 §4, verbatim:

> `RT-20` | Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI

`#2180` §1 / §5, verbatim:

> The frozen workspace consists of all 14 workspace crates plus `benchmarks/brain-bench`. The dependency graph and the responsibility boundaries below are normative.

> The benchmark and test suite must include, at minimum: Concurrent Forget, Read, and Index operations. Multi-tenant scans. Oversized scopes. Long-reader WAL growth. T1 and T2 latency. Crash recovery. Idempotent retry. These scenarios must exercise the runtime and authorized transaction boundaries.

**Status**: `PARTIAL`

**Evidence**:

| Sub-requirement (V3 fragment) | Evidence | Verdict |
|---|---|---|
| Full 14-crate (+ `brain-bench`) dependency graph | `python -m pytest scripts/ci/test_rt_20_crate_graph.py -q` → 5 passed; it asserts `len(members) == EXPECTED_LAYERED_PACKAGES + 1` ("14 crates plus brain-bench") and `out_of_scope == {"brain-bench"}` | Met (graph and membership) |
| Dependency-matrix reconciliation: `DEP-UP-04` narrowed to a unilateral exception | `scripts/ci/crate_layers.json:4` `rules_version: 4`; `:77` `DEP-UP-04` remains `kind: layer`, `source_layers: ["L3"]`, `target_layers: ["L4"]`, with one new `exceptions` entry: `:88` `from: agent-integration` → `to: memory-runtime`, reason “This single edge is permitted by ruling; every other L3 -> L4 edge stays forbidden.” (`#2367` is merged) | Met (single-edge exception landed) |
| concurrent stress checks pass CI | `scripts/ci/test_rt_20_crate_graph.py:3` states "The stress half of RT-20 is not covered here and is not claimed."; `benchmarks/brain-bench` contains only `benches/`, `src/`, `Cargo.toml`, with no tests; no `.github/workflows/` file references `brain-bench` or `stress` | `NO-EVIDENCE` |

**Gap**: The graph and the 14+1 membership are pinned by a test and the `DEP-UP-04` single-edge exception has landed; the concurrent-stress half (concurrent Forget/Read/Index, multi-tenant scans, oversized scopes, long-reader WAL growth, T1/T2 latency, crash recovery, idempotent retry) still has no CI evidence, and `brain-bench` is not wired into CI.

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

## 4. Summary

| Gate | Before | Now | Basis |
|---|---|---|---|
| `RT-01` | `Pending` (no evidence) | `PARTIAL` | Single-UoW rollback and busy-retry have cases; no single-UoW test for the 7 Ports; 28 self-opened transactions remain (`begin_nested` is gone) |
| `RT-02` | `Pending` (no evidence) | `PARTIAL` | Production paths are FTS5-free (static 0 hits) and the D-Authority write gate, truncation, determinism and authority re-check all have cases; the five budgets are uncalibrated literals and only `max_versions` is tested |
| `RT-19` | `Pending` (no evidence) | `PARTIAL` | `default = []` and the eight-table DDL hand-off are done; `rusqlite`/`memory-event-store-sqlite` are not removed and the ratchet only forbids new edges |
| `RT-20` | `Pending` (no evidence) | `PARTIAL` | The 14+1 graph test passes and the `DEP-UP-04` single-edge exception has landed; the concurrent-stress half has no evidence at all |

- `PROVEN`: 0 items
- `PARTIAL`: 4 items (RT-01, RT-02, RT-19, RT-20)
- `NO-TEST-EXISTS`: 0 items (among these four)
- Conclusion: **no RT gate is judged `PROVEN`**; every `PARTIAL` here is backed by a run output or a static evidence command, with the gap listed item by item.
