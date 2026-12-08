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
# RT-01–RT-20 Evidence Ledger (#3011 False-Green Elimination Calibration)

## 1. Scope, Verdict Model, and Freshness Rules

This ledger records the source-verified coverage verdicts, dual-registry execution states, and deferred Rust-side debt for RT-01–RT-20 against the V3 frozen contract (`13-engineering-decisions/architecture-freeze-v3-contract.md`). It enforces Fail-Closed Integrity: a `PASSED` gate report, successful compilation, or green CI workflow never substitutes for complete V3 contract coverage (`PROVEN`).

- **Tracked issues**: Parent #2620, P0 governance calibration sub-issue #3011, Umbrella Issues #1865–#1874.
- **Rust source-audit baseline SHA**: `c9d28bb1faf96c562217fe6f2aa258799a106e40` (`0 crates/**` touched; that historical commit still held 20 `TRUE` in `rt_contract.json`, while the live summary below reflects the post-calibration PR #3015 state).
- **Two-tier independent verdicts**:
  - `PROVEN`: Locatable tests and execution records at the exact baseline SHA cover every V3 frozen requirement for the RT with zero tautologies, zero silent skips, and zero production-path bypasses.
  - `PARTIAL`: Verifiable tests or static evidence exist, but at least one V3 requirement retains an explicit gap, local/pure pseudo-coverage, or unclosed Rust-side debt (former `NO-TEST-EXISTS` and `PENDING` tiers collapse into `PARTIAL` with itemized gaps).
- **Freshness (anti-rot) rules**:
  1. Every `Last verified` entry binds to a full 40-character commit SHA; any PR touching referenced tests, implementations, registries, checkers, or workflows must refresh affected entries in the same PR.
  2. Exit code `0` with `0` executed tests, `SkipTest` skips, dropped `planned_test_path` targets, or nonexistent `case_names` never count as passing evidence.
  3. `rt_contract.json` (three-state coverage contract), `rt_gates.json` (live CI gate registry), and this ledger's independent verdicts are tracked separately; discrepancies are preserved rather than smoothed over.

## 2. Six P0 False-Green Root Causes Exposed in Issue #3011 and Remediation Status

Full 20-RT source audit and independent cold-start adversarial review result: **1 true coverage (`RT-04`), 18 partial coverage (`RT-09`/`RT-10` include local pseudo-coverage), 1 pure pseudo-coverage (`RT-08`)**.

| ID | Exposed Defect & Source Evidence | Pure-Arch Remediation (0 `crates/**`) | Deferred Rust-Side Debt (Post-Unfreeze) |
|---|---|---|---|
| P0-1 | `RT-08` pure tautology marked `coverage_complete: true` / `PROVEN` (`crates/memory-context/tests/rt_08_history_ordering.rs:51-94` calls `assert_eq!(history, original)` without invoking any Stage transition) | Downgraded in `rt_contract.json` to `coverage_complete: false`; ledger reverted to `PARTIAL` (flagged as pure pseudo-coverage) | Rewrite `rt_08_history_ordering.rs` to exercise real production Stage transitions (#1870) |
| P0-2 | `RT-01` omits `AdmissionLedgerPort` (still `with_immediate_tx`) and substitutes `SqliteVectorIndex::set_watermark` as the 7th port while claiming `coverage_complete: true` | Downgraded in `rt_contract.json` to `coverage_complete: false`; unified both `rt_01_single_uow.rs` targets in `rt_gates.json` | Bind `AdmissionLedgerPort` into single `ActiveWriteTx` with 7-port rollback proof (#1867) |
| P0-3 | `check_rt_gates.py` silent test skips: `candidate_paths` dropped `planned_test_path` whenever `planned_test_paths` existed (`RT-02`/`RT-06` skipped); `discover_gate_tests` treated `case_names` as a filter only (`RT-07` passed with 5/6 missing cases) | **Root-cause fixed**: merge `planned_test_path` + `planned_test_paths`; fail-closed `NOT_RUNNABLE` on any missing declared `case_names` or candidate path; calibrated `RT-02`/`RT-05`/`RT-06`/`RT-07` and added unit tests | Close `RT-07` zero-generation Rust edge assertions (#1869) |
| P0-4 | `RT-20` ran `concurrency.rs --quick` only, masking 3 `ScenarioOutcome::unsupported` benchmarks in `nt10.rs` (long-reader WAL, T2 physical cleanup latency, crash recovery) while claiming `coverage_complete: true` | Downgraded in `rt_contract.json` to `coverage_complete: false` with all 3 `unsupported` gaps recorded | Implement the 3 NT-10 production APIs and enforce full execution in CI (#1874) |
| P0-5 | `bmcp-server` production reads bypass `memory-runtime::VerifiedReadAuthority` (`crates/bmcp-server/Cargo.toml:7-12` omits `memory-runtime`; `sqlite_memory_read.rs:20-26,124-133` reads Storage directly with hardcoded `signature_status: Unchecked`) | Honestly downgraded affected gates (`RT-03`/`RT-05`/`RT-06`/`RT-15`/`RT-16`/`RT-17`) in `rt_contract.json` and bilingual ledgers | Wire `bmcp-server` production reads through `VerifiedReadAuthority` after unfreeze (#1872/#1866) |
| P0-6 | `.github/workflows/arch-gates.yml:59-74` ran `test_check_rt_contract.py` twice and never ran `check_rt_contract.py`; dual registries diverged on `RT-01`/`RT-05`/`RT-12`/`RT-14`; `test_rt_19_crate_layering.py:108-116` exited `0` via `SkipTest` on unresolvable base | **Root-cause fixed**: deduplicated and wired `check_rt_contract.py` (`exit 1`/`3` fail CI, `exit 0`/`2` pass honestly); unified `RT-01`/`RT-05`/`RT-12`/`RT-14` targets (including anti-rollback anchor tests); `test_rt_19_crate_layering.py` now fails closed via `AssertionError`/`self.fail` | Tighten `check_rt_contract.py` workflow gate to `exit 0` only once Rust debt closes |

## 3. RT-01–RT-20 Independent Coverage Summary (PR #3015 Post-Calibration State on Source Baseline `c9d28bb1faf96c562217fe6f2aa258799a106e40`)

- **Independent verdict counts**: **`PROVEN=1` (`RT-04` only), `PARTIAL=19` (18 partial + 1 pure pseudo-coverage `RT-08`)**.
- **`check_rt_contract.py` reconciliation**: **`PASS=1` (`RT-04`), `FAIL=0`, `UNVERIFIED=19`** (exit code `2`: all 20 registered commands execute with exit 0 and expected markers; 19 honestly remain `UNVERIFIED` via `coverage_complete: false`).
- **`check_rt_gates.py --run` live gate status**: **`PASSED=20 / FAILED=0 / NOT_RUNNABLE=0 / PATH_MISSING=0`** (every merged `planned_test_path` + `planned_test_paths` target and every declared `case_names` entry exists and executes).

| Gate | Independent Verdict | Gaps | Umbrella | `rt_contract.json` | `rt_gates.json` | Verified Gap / Deferred Rust-Side Debt |
|---|---|---:|---|---|---|---|
| RT-01 | `PARTIAL` | 2 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Omits AdmissionLedgerPort (still uses with_immediate_tx) and substitutes SqliteVectorIndex::set_watermark as the 7th port (P0-2) |
| RT-02 | `PARTIAL` | 2 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | candidate_paths previously dropped rt_02_fts_authority.rs (fixed P0-3); full production raw FTS write-path D Authority closure deferred to Rust unfreeze |
| RT-03 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | SQLite storage concurrency tests pass, but bmcp-server production read path bypasses VerifiedReadAuthority (P0-5) |
| RT-04 | `PROVEN` | 0 | #1866 | `PASS` | `PASSED` | No gaps (sole true full-coverage gate at this baseline): 13 tests prove private construction, serde rejection, tamper rejection, and non-impersonation |
| RT-05 | `PARTIAL` | 1 | #1866 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Type isolation and runtime replay rejection pass (12 cases), but bmcp-server production read bypasses VerifiedReadAuthority (P0-5) |
| RT-06 | `PARTIAL` | 1 | #1872 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | candidate_paths previously dropped dedicated cases (fixed P0-3); bmcp-server production read is not wired to VerifiedReadAuthority (P0-5) |
| RT-07 | `PARTIAL` | 1 | #1869 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | rt_gates.json previously declared 5/6 nonexistent cases yet passed (fixed P0-3); zero-generation stays-unknown Rust boundary remains open |
| RT-08 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | [Pure pseudo-coverage P0-1] history is never passed to any production Stage transition before assert_eq!(history, original); requires rewrite after Rust unfreeze |
| RT-09 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Contains local pseudo-coverage: unit tests cover isolation and digest invalidation, lacking end-to-end production render/projection proof |
| RT-10 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Contains local pseudo-coverage: CachePolicy tests only use clean taint and do not prove differential equivalence under Untrusted taint |
| RT-11 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | memory-context unit tests cover tail rotation and ToolCall/ToolResult pairing, lacking end-to-end runtime prompt assembly proof |
| RT-12 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Dual-registry targets unified (16 cases); end-to-end bmcp-server/runtime online Forget integration remains deferred to Rust unfreeze |
| RT-13 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Storage-layer 6 cases pass, but NT-10 production long-reader WAL and T2 physical cleanup latency benchmarks remain unsupported (P0-4) |
| RT-14 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Dual-registry targets unified (19 cases including anti-rollback anchor tests, fixed P0-6); full cross-process crash-recovery audit deferred to unfreeze |
| RT-15 | `PARTIAL` | 1 | #1872 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Transport identity tests pass, but bmcp-server production read bypasses VerifiedReadAuthority and hardcodes signature_status: Unchecked (P0-5) |
| RT-16 | `PARTIAL` | 1 | #1872 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Cross-tenant denial tests pass, but bmcp-server production read directly queries Storage bypassing VerifiedReadAuthority (P0-5) |
| RT-17 | `PARTIAL` | 1 | #1869 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 17 cases cover taint propagation, but production read bypasses VerifiedReadAuthority and full compression pipeline wiring awaits unfreeze |
| RT-18 | `PARTIAL` | 2 | #1873 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Phase 1 dimension tests pass; OutputTaintPolicy and EffectParity runtime proofs within full 8-dimension parity remain open |
| RT-19 | `PARTIAL` | 1 | #1868 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | test_rt_19 unresolvable-base path is now fail-closed (fixed P0-6); post-unfreeze full-workspace closure remains open |
| RT-20 | `PARTIAL` | 4 | #1874 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | test_rt_20 runs concurrency.rs --quick only, masking three ScenarioOutcome::unsupported benchmarks in nt10.rs (long-reader WAL, T2 cleanup latency, crash recovery) (P0-4) |

## 4. Per-RT Evidence Targets & Deferred Unfreeze Debt (Last verified: `c9d28bb1faf96c562217fe6f2aa258799a106e40`)

### RT-01 — `PARTIAL` (Umbrella #1867, gaps: 2)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs + crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs`
- **Audit finding & debt**: Omits AdmissionLedgerPort (still uses with_immediate_tx) and substitutes SqliteVectorIndex::set_watermark as the 7th port (P0-2)

### RT-02 — `PARTIAL` (Umbrella #1867, gaps: 2)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs + crates/memory-storage-sqlite/tests/{rt02_single_uow_fence,uow_atomicity,sc12_projection_fail_closed}.rs`
- **Audit finding & debt**: candidate_paths previously dropped rt_02_fts_authority.rs (fixed P0-3); full production raw FTS write-path D Authority closure deferred to Rust unfreeze

### RT-03 — `PARTIAL` (Umbrella #1867, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`
- **Audit finding & debt**: SQLite storage concurrency tests pass, but bmcp-server production read path bypasses VerifiedReadAuthority (P0-5)

### RT-04 — `PROVEN` (Umbrella #1866, gaps: 0)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/bmcp-server/tests/rt_04_evidence_construction.rs`
- **Audit finding & debt**: No gaps (sole true full-coverage gate at this baseline): 13 tests prove private construction, serde rejection, tamper rejection, and non-impersonation

### RT-05 — `PARTIAL` (Umbrella #1866, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs + crates/memory-runtime/tests/rt_05_replay_rejection.rs`
- **Audit finding & debt**: Type isolation and runtime replay rejection pass (12 cases), but bmcp-server production read bypasses VerifiedReadAuthority (P0-5)

### RT-06 — `PARTIAL` (Umbrella #1872, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs + crates/memory-authorization/tests/epoch_monotonic_authorization.rs + crates/memory-runtime/tests/retrieval_suppression.rs`
- **Audit finding & debt**: candidate_paths previously dropped dedicated cases (fixed P0-3); bmcp-server production read is not wired to VerifiedReadAuthority (P0-5)

### RT-07 — `PARTIAL` (Umbrella #1869, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-runtime/tests/rt_07_watermark_conversion.rs`
- **Audit finding & debt**: rt_gates.json previously declared 5/6 nonexistent cases yet passed (fixed P0-3); zero-generation stays-unknown Rust boundary remains open

### RT-08 — `PARTIAL` (Umbrella #1870, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-context/tests/rt_08_history_ordering.rs`
- **Audit finding & debt**: [Pure pseudo-coverage P0-1] history is never passed to any production Stage transition before assert_eq!(history, original); requires rewrite after Rust unfreeze

### RT-09 — `PARTIAL` (Umbrella #1870, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`
- **Audit finding & debt**: Contains local pseudo-coverage: unit tests cover isolation and digest invalidation, lacking end-to-end production render/projection proof

### RT-10 — `PARTIAL` (Umbrella #1870, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs`
- **Audit finding & debt**: Contains local pseudo-coverage: CachePolicy tests only use clean taint and do not prove differential equivalence under Untrusted taint

### RT-11 — `PARTIAL` (Umbrella #1870, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs`
- **Audit finding & debt**: memory-context unit tests cover tail rotation and ToolCall/ToolResult pairing, lacking end-to-end runtime prompt assembly proof

### RT-12 — `PARTIAL` (Umbrella #1867, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs + crates/memory-storage-sqlite/tests/forget_t1_t2.rs`
- **Audit finding & debt**: Dual-registry targets unified (16 cases); end-to-end bmcp-server/runtime online Forget integration remains deferred to Rust unfreeze

### RT-13 — `PARTIAL` (Umbrella #1867, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`
- **Audit finding & debt**: Storage-layer 6 cases pass, but NT-10 production long-reader WAL and T2 physical cleanup latency benchmarks remain unsupported (P0-4)

### RT-14 — `PARTIAL` (Umbrella #1867, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs + crates/memory-storage-sqlite/tests/{rt_14_physical_purge_evidence,rt_14_anchor_auth_and_purge}.rs`
- **Audit finding & debt**: Dual-registry targets unified (19 cases including anti-rollback anchor tests, fixed P0-6); full cross-process crash-recovery audit deferred to unfreeze

### RT-15 — `PARTIAL` (Umbrella #1872, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/bmcp-server/tests/rt_15_transport_identity.rs`
- **Audit finding & debt**: Transport identity tests pass, but bmcp-server production read bypasses VerifiedReadAuthority and hardcodes signature_status: Unchecked (P0-5)

### RT-16 — `PARTIAL` (Umbrella #1872, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`
- **Audit finding & debt**: Cross-tenant denial tests pass, but bmcp-server production read directly queries Storage bypassing VerifiedReadAuthority (P0-5)

### RT-17 — `PARTIAL` (Umbrella #1869, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs`
- **Audit finding & debt**: 17 cases cover taint propagation, but production read bypasses VerifiedReadAuthority and full compression pipeline wiring awaits unfreeze

### RT-18 — `PARTIAL` (Umbrella #1873, gaps: 2)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `crates/bmcp-server/tests/rt_18_catalog_parity.rs`
- **Audit finding & debt**: Phase 1 dimension tests pass; OutputTaintPolicy and EffectParity runtime proofs within full 8-dimension parity remain open

### RT-19 — `PARTIAL` (Umbrella #1868, gaps: 1)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `scripts/ci/test_rt_19_crate_layering.py`
- **Audit finding & debt**: test_rt_19 unresolvable-base path is now fail-closed (fixed P0-6); post-unfreeze full-workspace closure remains open

### RT-20 — `PARTIAL` (Umbrella #1874, gaps: 4)
- **Last verified**: `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Unified test targets**: `scripts/ci/test_rt_20_crate_graph.py + benchmarks/brain-bench/benches/nt10.rs`
- **Audit finding & debt**: test_rt_20 runs concurrency.rs --quick only, masking three ScenarioOutcome::unsupported benchmarks in nt10.rs (long-reader WAL, T2 cleanup latency, crash recovery) (P0-4)

## 5. Dual-Registry Reconciliation & Bilingual Parity Conclusion

1. **Clear dual-registry separation without drift**: `scripts/ci/check_rt_gates.py --run` verifies that every merged candidate path and every declared `case_names` entry exists and executes (20/20 `PASSED`, zero silent skips); `scripts/ci/check_rt_contract.py` is wired into `.github/workflows/arch-gates.yml` to enforce schema validity and zero `FAIL` across all 20 commands while honestly reporting the 19 Rust-frozen debts via `coverage_complete: false` (`pass=1 fail=0 unverified=19`, exit code `2`).
2. **Strict bilingual parity**: `13-engineering-decisions/rt-evidence-ledger.md` and `13-engineering-decisions/rt-evidence-ledger.en.md` share the exact 40-character audit baseline `c9d28bb1faf96c562217fe6f2aa258799a106e40`, identical independent verdict counts (**`1 PROVEN / 19 PARTIAL`**), identical 6 P0 root-cause records, and identical Umbrella Issue ownership.
3. **Closure requirement**: Once the pure-architecture freeze lifts, each RT's Rust-side debt (P0-1/P0-2/P0-4/P0-5, etc.) must be closed in `crates/**` and re-verified in the same PR before promoting `coverage_complete` to `true` and upgrading its ledger verdict to `PROVEN`.
