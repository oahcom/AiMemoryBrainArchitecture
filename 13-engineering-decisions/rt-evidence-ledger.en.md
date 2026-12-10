---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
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
# RT-01–RT-20 Evidence Ledger

## 1. Authority Mapping, Verdict Model, and Freshness

This ledger provides the single authoritative mapping between `RT-01`–`RT-20` in the V3 frozen contract (`13-engineering-decisions/architecture-freeze-v3-contract.md` §4, covering `OD-01`–`OD-04`, `BR-01`–`BR-05b`, `NT-02`–`NT-10`) and the machine-enforced registries (`scripts/ci/rt_gates.json` and `scripts/ci/rt_contract.json`, executed by `scripts/ci/check_rt_gates.py` and `scripts/ci/check_rt_contract.py` in `.github/workflows/arch-gates.yml`).

- **Anchored baseline SHA**: `5dd3778303cdde9f59add7840b835cb4f4d0170d` (`2026-12-09`, `0 crates/**`; includes `36b6d6d1f` stdout/selector isolation hardening in `check_rt_contract.py`, `29/29` checker unit tests passing, `rt_gates.json` static audit `path_missing=0`, `registered_pending=0`).
- **Tracked issues**: Parent `#2620`, Umbrella `#1865`–`#1873`, and NT-10 benchmark tracking `#1874`.
- **Three-tier fail-closed verdicts**:
  - `PROVEN`: Locatable tests and source at the baseline SHA cover every V3 frozen invariant for the gate with zero tautologies, zero false-green markers, zero skips, and zero production-path bypasses.
  - `PARTIAL`: Real tests or static gates pass for part of the contract, but at least one V3 invariant retains an explicit gap or deferred Rust-side debt.
  - `UNVERIFIED`: Existing tests rely on tautologies or never invoke the production transition under test, providing no independent contract proof regardless of exit code `0`.
- **DOC-TEST-001 BLOCKED crosswalk (fail-closed)**: Full block with no valid evidence → `UNVERIFIED`; partial block with reviewable partial evidence → `PARTIAL`; complete proof → `PROVEN`; reproducible counterexample → `FAIL`. Invalid/tautological evidence without a counterexample remains `UNVERIFIED`. Every non-`PROVEN` state MUST retain `coverage_complete: false`.
- **Freshness & anti-false-green rules**: All 20 rows below bind to baseline `5dd3778303cdde9f59add7840b835cb4f4d0170d`. Any PR modifying referenced tests, implementations, registries, checkers, or workflows must refresh affected rows in the same PR. Exit code `0`, `SkipTest`, missing `case_names`, or over-broad stdout markers (such as `rt_18_catalog_parity.rs:996`) never count as `PROVEN`.

## 2. RT-01–RT-20 Single-Source Evidence Matrix

Summary at baseline `5dd3778303cdde9f59add7840b835cb4f4d0170d`: **Independent verdicts = `1 PROVEN` (`RT-04`) / `18 PARTIAL` / `1 UNVERIFIED` (`RT-08`)**; **`rt_contract.json` = `PASS=1` (`RT-04`, `coverage_complete=true`) / `FAIL=0` / `UNVERIFIED=19` (`coverage_complete=false`, exit code `2`)**; **`rt_gates.json` = 20/20 registered paths resolvable** (excluding non-evidence `crates/bmcp-server/tests/rt_scenarios.rs`; parenthesized counts denote file-level test functions, with `case_names` subset selection noted explicitly where narrower).

| Gate | V3 Contract & Umbrella | Verdict / `rt_contract.json` | Registered Evidence Targets (`rt_gates.json`) | Verified Coverage & Honest Remaining Gaps |
|---|---|---|---|---|
| `RT-01` | `OD-01` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (8), `crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs` (6) | Single-DB `ActiveWriteTx` and rollback pass; omits `AdmissionLedgerPort` (still `with_immediate_tx`) and substitutes `SqliteVectorIndex::set_watermark` as 7th port. |
| `RT-02` | `BR-01` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` (5), `crates/memory-storage-sqlite/tests/{rt02_single_uow_fence,uow_atomicity,sc12_projection_fail_closed}.rs` (13; `case_names`: 11 selected / 18 in files) | Proves D Authority gating and rejects local `canonical_forget_fences` self-authorization; full production raw FTS write-path closure awaits Rust unfreeze. |
| `RT-03` | `BR-01` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs` (4) | SQLite concurrent Forget/Read/Index passes with zero split-brain; `bmcp-server` production read path bypasses `VerifiedReadAuthority` (production `[dependencies]` omit `memory-runtime`, `[dev-dependencies]` only; `sqlite_memory_read.rs` hardcodes `signature_status: Unchecked`). |
| `RT-04` | `BR-02` / `#1866` | `PROVEN` / `PASS` | `crates/bmcp-server/tests/rt_04_evidence_construction.rs` (13) | Sole full-coverage gate (`coverage_complete=true`): proves private construction, serde rejection, tamper rejection, and non-impersonation across all four Evidence structs. |
| `RT-05` | `BR-02` / `#1866`, `#1869` | `PARTIAL` / `UNVERIFIED` | `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` (6), `crates/memory-runtime/tests/rt_05_replay_rejection.rs` (6) | Four-domain cursor/epoch isolation and 7-dimension replay rejection pass; `bmcp-server` production read bypasses `VerifiedReadAuthority`. |
| `RT-06` | `BR-05` / `#1872`, `#1869` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs` (5), `crates/memory-authorization/tests/epoch_monotonic_authorization.rs` (5), `crates/memory-runtime/tests/retrieval_suppression.rs` (14; `case_names`: 12 selected / 24 in files) | Unit/storage tests prove monotonic `PermissionEpoch` invalidation and non-restorable idempotence; `bmcp-server` production read is not wired to `VerifiedReadAuthority`. |
| `RT-07` | `BR-02b` / `#1869` | `PARTIAL` / `UNVERIFIED` | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` (9) | Single audited conversion and gap/unknown preservation pass; zero-generation stays-unknown and multi-partition edge assertions remain open. |
| `RT-08` | `NT-02` / `#1870` | `UNVERIFIED` / `UNVERIFIED` | `crates/memory-context/tests/rt_08_history_ordering.rs` (1) | Tautology: `rt_08_history_ordering.rs:52-53,98` clones `original = history.clone()` and asserts `assert_eq!(history, original)` without passing `history` into any production Stage transition. |
| `RT-09` | `NT-04` / `#1870`, `#1871` | `PARTIAL` / `UNVERIFIED` | `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs` (8) | Unit tests cover `ThinkingView` isolation and digest invalidation; lacks production rendering/projection end-to-end binding proof. |
| `RT-10` | `OD-03`, `NT-09` / `#1870`, `#1871` | `PARTIAL` / `UNVERIFIED` | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` (7) | Case 7 (`L473-568`) verifies single untrusted inputs (direct/derived) across all 3 policies; lacks mixed-taint (`clean` + `untrusted`) same-batch differential equivalence and runtime E2E assembly proof. |
| `RT-11` | `BR-03` / `#1870`, `#1871` | `PARTIAL` / `UNVERIFIED` | `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs` (5) | Unit tests cover whole `ConversationTurn` tail rotation and `ToolCall`/`ToolResult` pairing; lacks runtime prompt assembly and Provider Wire E2E proof. |
| `RT-12` | `OD-02`, `BR-04` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs` (5), `crates/memory-storage-sqlite/tests/forget_t1_t2.rs` (11) | Storage tests prove T1 online Forget commits without waiting for `VACUUM` or global disconnect; `bmcp-server`/runtime E2E online Forget wiring awaits unfreeze. |
| `RT-13` | `OD-02` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs` (6) | Storage tests cover `BUSY` reporting and T2 backoff retry under long readers; `nt10.rs` production long-reader WAL and T2 physical cleanup latency benchmarks remain `unsupported`. |
| `RT-14` | `OD-02` / `#1867`, `#1872` | `PARTIAL` / `UNVERIFIED` | `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs` (1), `crates/memory-storage-sqlite/tests/{rt_14_physical_purge_evidence,rt_14_anchor_auth_and_purge}.rs` (18) | In-process WAL/SHM/Journal/Backup/Snapshot purge matrix and anti-rollback anchor pass; lacks cross-process crash-recovery erasure audit verifying zero residue and idempotent restart after mid-purge OS crash. |
| `RT-15` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_15_transport_identity.rs` (5) | Proves `TransportContext` identity and rejects/ignores `params.principal_id`; `bmcp-server` production read bypasses `VerifiedReadAuthority` and hardcodes `Unchecked`. |
| `RT-16` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs` (8) | Cross-tenant fail-closed denial tests pass; `bmcp-server` production read directly queries Storage bypassing `VerifiedReadAuthority`. |
| `RT-17` | `BR-05b` / `#1869`, `#1866` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs` (17) | Irreversible taint propagation tests pass; production read bypasses `VerifiedReadAuthority` and full compression pipeline E2E wiring awaits unfreeze. |
| `RT-18` | `OD-04`, `NT-07`, `NT-08` / `#1873` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` (9) | Phase 1 catalog/schema/dispatch/authz/TCP parity passes; `rt_18_catalog_parity.rs:996` emits over-broad `RT18_EIGHT_PARITY_DIMENSIONS_PASS` while omitting `OutputTaintPolicy` and `EffectParity` runtime proofs. |
| `RT-19` | `#2180` / `#1868`, `#1865` | `PARTIAL` / `UNVERIFIED` | `scripts/ci/test_rt_19_crate_layering.py` (11) | Enforces `memory-compiler` `rusqlite`/`default = ["sqlite"]` removal and fail-closed base ratchet; post-unfreeze full-workspace compilation/dependency re-verification remains open. |
| `RT-20` | `#2180`, `NT-10` / `#1865`, `#1874` | `PARTIAL` / `UNVERIFIED` | `scripts/ci/test_rt_20_crate_graph.py` (10), `benchmarks/brain-bench/benches/nt10.rs` | 14-crate (+ `brain-bench`) DAG and `concurrency.rs --quick` pass; `nt10.rs` retains 3 `ScenarioOutcome::unsupported` benchmarks (long-reader WAL, T2 cleanup latency, crash recovery) and lacks full CI gating. |

## 3. Umbrella Issues (`#1865`–`#1873`) Reverse Traceability

| Umbrella | Module Domain | V3 Invariants | Linked RTs | Status |
|---|---|---|---|---|
| `#1865` | System Architecture (`01-system-architecture`) | `#2180` 14-crate DAG, unidirectional layering | `RT-19`, `RT-20` (with `#1874`) | `PARTIAL` |
| `#1866` | Domain Model (`02-domain-model`) | `BR-02`, `#2185` cursor/epoch isolation, `BR-05b` | `RT-04`, `RT-05`, `RT-17` | `PARTIAL` (`1 PROVEN / 2 PARTIAL`) |
| `#1867` | Memory Brain & Storage (`03/10`) | `OD-01`, `BR-01`, `OD-02`, `BR-04` | `RT-01`, `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | `PARTIAL` |
| `#1868` | Memory Compiler (`04-memory-compiler`) | `#2180` `rusqlite` removal & dependency ratchet | `RT-19` | `PARTIAL` |
| `#1869` | Memory Runtime (`05-memory-runtime`) | `BR-02b`, `BR-05b`, retrieval suppression | `RT-05`, `RT-06`, `RT-07`, `RT-17` | `PARTIAL` |
| `#1870` | Memory Context (`06-memory-context`) | `NT-02`, `NT-04`, `OD-03`/`NT-09`, `BR-03` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | `UNVERIFIED` / `PARTIAL` (`1 UNVERIFIED / 3 PARTIAL`) |
| `#1871` | Agent Integration (`07-agent-integration`) | `BR-03` Provider Wire & prompt assembly | `RT-09`, `RT-10`, `RT-11` | `PARTIAL` |
| `#1872` | Security Governance (`09-security-governance`) | `BR-05` Zero-Trust identity, `PermissionEpoch`, purge | `RT-06`, `RT-14`, `RT-15`, `RT-16` | `PARTIAL` |
| `#1873` | BMCP Protocol (`08-bmcp-protocol`) | `OD-04`, `NT-07`, `NT-08` | `RT-15`, `RT-16`, `RT-18` | `PARTIAL` |

## 4. Promotion & Closure Criteria

1. **Dual-registry discipline**: `check_rt_gates.py --run` verifies that all registered paths and `case_names` exist and execute with zero silent skips; `check_rt_contract.py` keeps the 19 incomplete gates at `coverage_complete: false` (`UNVERIFIED`, exit code `2`) until real proofs land.
2. **Rust-side unfreeze closure**: Promoting any non-`PROVEN` gate requires closing its Rust-side debt in `crates/**` (rewriting `RT-08` against real Stage transitions, wiring `RT-01` `AdmissionLedgerPort`, adding `RT-10` mixed-taint differential equivalence, `RT-14` cross-process crash-erasure audit, `RT-18` `OutputTaintPolicy`/`EffectParity`, `RT-20` NT-10 benchmarks, and `bmcp-server` `VerifiedReadAuthority` reads) and re-verifying in the same PR before setting `coverage_complete: true` and `PROVEN`.
3. **Bilingual parity**: `13-engineering-decisions/rt-evidence-ledger.md` and `13-engineering-decisions/rt-evidence-ledger.en.md` must stay strictly mirrored on baseline SHA, verdict counts, RT-01–RT-20 rows, and Umbrella mappings.
## 5. Layer-12 Convergence: Verdict Crosswalk & `I-01`–`I-24` Coverage (`#3112`)

- **Documentation convergence baseline**: `3f63f546a4313f268290abcd1398d328d57a6cdd` (last Rust/RT test execution baseline remains `5dd3778303cdde9f59add7840b835cb4f4d0170d`; no Rust test claim is inflated).
- **Governed convergence index**: `13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.en.md` defines the unified 4-source acceptance index, the unique crosswalk between `DOC-TEST-001` states (`TO_VALIDATE` / `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS`) and this ledger's `UNVERIFIED` / `PARTIAL` / `PROVEN` tiers, and the bidirectional `I-01`–`I-24` invariant matrix.
- **Key Layer-01–10 closure priorities**: `RT-08` (tautology rewrite), `RT-03`/`RT-05`/`RT-06`/`RT-15`/`RT-16`/`RT-17` (`bmcp-server` `VerifiedReadAuthority` production read wiring), `RT-14` (cross-process crash-erasure audit for Forget anti-resurrection), and `RT-07` (cross-partition zero-gen/common-cut assertions).
