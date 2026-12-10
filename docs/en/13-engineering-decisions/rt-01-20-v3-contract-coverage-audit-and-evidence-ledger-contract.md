---
document_metadata:
  domain: architecture
  role: reference
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "English mirror synced to normative root blob 90fe03234acdf30fe1ce388a2be63edd3006d974 (Issue #2620)."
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
    canonical_status: Non-Canonical
    canonical_scope: "English mirror of RT-01..RT-20 V3 coverage audit and evidence ledger governance contract (Issue #2620)."
    canonical_scope_id: "testing-acceptance/rt-01-20-v3-contract-coverage-audit-en"
    canonical_scope_keywords:
      - rt-gates
      - v3-contract
      - evidence-ledger
      - coverage-audit
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md"
---
> Bilingual mirror notice:
> - Source: [Normative source specification](../../../13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md)
> - Source revision: 90fe03234acdf30fe1ce388a2be63edd3006d974
> - Companion translation: [Chinese translation](../../zh-CN/13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md)

# RT-01 to RT-20 V3 Contract Coverage Audit and Evidence Ledger Contract

## 1. Scope and Authoritative Baseline

This specification establishes the standalone governance contract for auditing `RT-01` through `RT-20` runtime gates against `13-engineering-decisions/architecture-freeze-v3-contract.md` (`§2 OD-01`–`OD-04`, `§3 #2180`–`#2186`, `BR-01`–`BR-07`, and `NT-01`–`NT-10`) and maintaining `13-engineering-decisions/rt-evidence-ledger.md` for Issue `#2620` (Parent Umbrella `#1865`). It preserves the 24 frozen architecture invariants (`I-01`–`I-24`).

- Every gate audit entry MUST map each gate in `scripts/ci/rt_gates.json` and `scripts/ci/rt_contract.json` to its exact V3 contract clauses (`OD-01`–`OD-04`, `BR-01`–`BR-07`, `NT-01`–`NT-10`) and Umbrella Issues (`#1865`–`#1874`).
- Audit records MUST NOT cite `crates/bmcp-server/tests/rt_scenarios.rs` as V3 Red-Team acceptance evidence for `RT-01` through `RT-17`, because `scripts/ci/rt_gates.json` explicitly excludes that file as a separate namespace.

## 2. Fail-Closed Coverage Verdict Model and Anti-False-Green Rules

Gate verification MUST enforce a three-tier fail-closed classification (`PROVEN`, `PARTIAL`, `UNVERIFIED`):

- `PROVEN`: Locatable tests and production code at the pinned baseline SHA cover every V3 frozen invariant assigned to the gate with zero tautologies, zero skipped tests, and zero production-path bypasses (`coverage_complete: true`).
- `PARTIAL`: Valid partial tests or static checks exist, but at least one V3 invariant or Rust-side wiring requirement retains a documented gap (`coverage_complete: false`).
- `UNVERIFIED`: Existing tests are tautological or fail to exercise the production transition under test (`coverage_complete: false`).

A test process exit code of `0`, `SkipTest`, missing `case_names` coverage, or out-of-scope stdout markers (such as `RT18_EIGHT_PARITY_DIMENSIONS_PASS` at `rt_18_catalog_parity.rs:996`) MUST NOT be promoted to `PROVEN`. Any gate with an unresolved production-path bypass or unimplemented port MUST remain `PARTIAL` or `UNVERIFIED` until the underlying code and test proof are closed in the same PR.

## 3. Full RT-01 to RT-20 V3 Contract Coverage Matrix

At baseline commit `5dd3778303cdde9f59add7840b835cb4f4d0170d`, the honest audit summary across all 20 gates is `1 PROVEN` (`RT-04`) / `18 PARTIAL` / `1 UNVERIFIED` (`RT-08`), matching `scripts/ci/rt_contract.json` (`PASS=1`, `FAIL=0`, `UNVERIFIED=19`, exit code `2`) with `20/20` resolvable paths in `scripts/ci/rt_gates.json`.

| Gate | V3 Clauses / Umbrella | Verdict | Registered Target(s) | Verified Coverage and Remaining Gap |
|---|---|---|---|---|
| `RT-01` | `OD-01` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (8), `crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs` (6) | Single-DB `ActiveWriteTx` and rollback pass; missing `AdmissionLedgerPort` (uses `with_immediate_tx`) and uses `SqliteVectorIndex::set_watermark` as proxy 7th Port. |
| `RT-02` | `BR-01` / `#1867` | `PARTIAL` | `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` (5), `crates/memory-storage-sqlite/tests/{rt02_single_uow_fence,uow_atomicity,sc12_projection_fail_closed}.rs` (11/18) | Proves D Authority gating and rejects local `canonical_forget_fences` self-authorization; full closure of raw FTS production write paths awaits Rust unfreeze. |
| `RT-03` | `BR-01` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs` (4) | Concurrent SQLite Forget/Read/Index passes with zero split-brain; `bmcp-server` production read path bypasses `VerifiedReadAuthority` and hardcodes `signature_status: Unchecked`. |
| `RT-04` | `BR-02` / `#1866` | `PROVEN` | `crates/bmcp-server/tests/rt_04_evidence_construction.rs` (13) | Sole `coverage_complete: true` gate: proves private construction, serde deserialization rejection, tamper rejection, and non-forgeability of all four Evidence structs. |
| `RT-05` | `BR-02` / `#1866`, `#1869` | `PARTIAL` | `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` (6), `crates/memory-runtime/tests/rt_05_replay_rejection.rs` (6) | Four-domain cursor/epoch isolation and 7-dimension replay rejection pass; `bmcp-server` production read path still bypasses `VerifiedReadAuthority`. |
| `RT-06` | `BR-05` / `#1872`, `#1869` | `PARTIAL` | `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs` (5), `crates/memory-authorization/tests/epoch_monotonic_authorization.rs` (5), `crates/memory-runtime/tests/retrieval_suppression.rs` (12/24) | Proves monotonic `PermissionEpoch` invalidation and idempotent non-recovery; `bmcp-server` production read path is not wired to `VerifiedReadAuthority`. |
| `RT-07` | `BR-02b` / `#1869` | `PARTIAL` | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` (9) | Single audited watermark conversion and gap/unknown preservation pass; zero-generation unknown retention and multi-partition edge assertions remain open. |
| `RT-08` | `NT-02` / `#1870` | `UNVERIFIED` | `crates/memory-context/tests/rt_08_history_ordering.rs` (1) | Tautology: clones `original = history.clone()` and asserts `assert_eq!(history, original)` without invoking any production Stage transition function. |
| `RT-09` | `NT-04` / `#1870`, `#1871` | `PARTIAL` | `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs` (8) | Unit tests cover `ThinkingView` isolation and digest invalidation; lacks end-to-end production rendering/projection binding proof. |
| `RT-10` | `OD-03`, `NT-09` / `#1870`, `#1871` | `PARTIAL` | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` (7) | Covers single untrusted item across three cache policies; lacks mixed-taint (`clean` + `untrusted`) batch differential equivalence and runtime E2E assembly proof. |
| `RT-11` | `BR-03` / `#1870`, `#1871` | `PARTIAL` | `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs` (5) | Unit tests cover whole `ConversationTurn` tail rotation and `ToolCall`/`ToolResult` pairing; lacks runtime prompt assembly and Provider Wire E2E proof. |
| `RT-12` | `OD-02`, `BR-04` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs` (5), `crates/memory-storage-sqlite/tests/forget_t1_t2.rs` (11) | Storage layer proves T1 online Forget without `VACUUM` or global connection close; `bmcp-server`/runtime E2E wiring awaits Rust unfreeze. |
| `RT-13` | `OD-02` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs` (6) | Covers `BUSY` reporting and T2 backoff retry under long readers; `nt10.rs` production long-reader WAL and T2 purge latency benchmarks remain `unsupported`. |
| `RT-14` | `OD-02` / `#1867`, `#1872` | `PARTIAL` | `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs` (1), `crates/memory-storage-sqlite/tests/{rt_14_physical_purge_evidence,rt_14_anchor_auth_and_purge}.rs` (18) | Single-process WAL/SHM/Journal/Backup/Snapshot purge matrix and anti-rollback anchor pass; lacks cross-process crash-purge audit for mid-purge OS crash recovery. |
| `RT-15` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` | `crates/bmcp-server/tests/rt_15_transport_identity.rs` (5) | Proves `TransportContext` identity and rejects `params.principal_id`; `bmcp-server` production read path bypasses `VerifiedReadAuthority` (`Unchecked`). |
| `RT-16` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` | `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs` (8) | Cross-tenant fail-closed rejection tests pass; `bmcp-server` production read path connects directly to Storage bypassing `VerifiedReadAuthority`. |
| `RT-17` | `BR-05b` / `#1869`, `#1866` | `PARTIAL` | `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs` (17) | Irreversible taint propagation tests pass; production read path bypasses `VerifiedReadAuthority` and full compression E2E wiring awaits unfreeze. |
| `RT-18` | `OD-04`, `NT-07`, `NT-08` / `#1873` | `PARTIAL` | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` (9) | Phase 1 catalog/Schema/Dispatch/Authz/TCP parity passes; lacks runtime proof for `OutputTaintPolicy` and `EffectParity` beyond stdout marker. |
| `RT-19` | `#2180` / `#1868`, `#1865` | `PARTIAL` | `scripts/ci/test_rt_19_crate_layering.py` (11) | Enforces `memory-compiler` removal of `rusqlite`/`default = ["sqlite"]` and fail-closed base check; full post-unfreeze workspace dependency verification remains open. |
| `RT-20` | `#2180`, `NT-10` / `#1865`, `#1874` | `PARTIAL` | `scripts/ci/test_rt_20_crate_graph.py` (10), `benchmarks/brain-bench/benches/nt10.rs` | 14-crate (+ `brain-bench`) DAG and `concurrency.rs --quick` pass; `nt10.rs` still reports 3 `ScenarioOutcome::unsupported` items and lacks mandatory full CI gating. |

## 4. High-Risk Gate Audit Findings

Three high-risk clusters require explicit remediation before any affected gate may advance to `PROVEN`:

1. **Single-UoW and Authority Path (`RT-01`, `RT-02`, `RT-03`)**: Production write paths MUST integrate `AdmissionLedgerPort` instead of relying on `with_immediate_tx` or `SqliteVectorIndex::set_watermark` as a substitute 7th Port, and `bmcp-server` production reads MUST route through `VerifiedReadAuthority` rather than direct storage queries with hardcoded `signature_status: Unchecked`.
2. **Online Forget and Physical Purge (`RT-12`, `RT-13`, `RT-14`)**: Storage-layer `T1`/`T2` tests MUST be supplemented with cross-process crash-recovery purge verification and non-`unsupported` `nt10.rs` long-reader WAL/purge latency benchmarks.
3. **Zero-Trust Caller Auth and Taint (`RT-04`, `RT-06`, `RT-15`, `RT-16`, `RT-17`)**: While `RT-04` is `PROVEN` for Evidence struct construction, `RT-06` and `RT-15`–`RT-17` MUST wire `VerifiedReadAuthority` and compression E2E paths in `bmcp-server` so `PermissionEpoch`, `TransportContext` binding, and `Untrusted` taint hold in production execution.

## 5. Evidence Ledger Refresh and Provenance Rules

To prevent stale baseline drift in `13-engineering-decisions/rt-evidence-ledger.md`:

- Every ledger entry MUST record an exact commit SHA and verifiable test execution output; entries MUST NOT remain pinned to an obsolete baseline when referenced code changes.
- Any PR modifying referenced gate tests, production implementations, `scripts/ci/rt_gates.json`, `scripts/ci/rt_contract.json`, or `.github/workflows/arch-gates.yml` MUST update the corresponding ledger entries in the same PR.
- `13-engineering-decisions/rt-evidence-ledger.md` and `13-engineering-decisions/rt-evidence-ledger.en.md` MUST maintain strict 1:1 parity in baseline SHA, verdict counts, `RT-01`–`RT-20` rows, and Umbrella mappings.

## 6. Umbrella Issue Remediation and Promotion Mapping

All `PARTIAL` and `UNVERIFIED` gaps track cleanly to the `#1865`–`#1874` Umbrella hierarchy:

| Umbrella | Domain | V3 Invariants | Linked Gates | Status |
|---|---|---|---|---|
| `#1865` | System Architecture (`01-system-architecture`) | `#2180` 14-crate DAG, unidirectional layering | `RT-19`, `RT-20` (with `#1874`) | `PARTIAL` |
| `#1866` | Domain Model (`02-domain-model`) | `BR-02`, `#2185` cursor/epoch isolation, `BR-05b` | `RT-04`, `RT-05`, `RT-17` | `PARTIAL` (`1 PROVEN` / `2 PARTIAL`) |
| `#1867` | Memory Brain & Storage (`03/10`) | `OD-01`, `BR-01`, `OD-02`, `BR-04` | `RT-01`, `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | `PARTIAL` |
| `#1868` | Memory Compiler (`04-memory-compiler`) | `#2180` `rusqlite` removal & ratchet | `RT-19` | `PARTIAL` |
| `#1869` | Memory Runtime (`05-memory-runtime`) | `BR-02b`, `BR-05b`, retrieval suppression | `RT-05`, `RT-06`, `RT-07`, `RT-17` | `PARTIAL` |
| `#1870` | Memory Context (`06-memory-context`) | `NT-02`, `NT-04`, `OD-03`/`NT-09`, `BR-03` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | `UNVERIFIED` / `PARTIAL` |
| `#1871` | Agent Integration (`07-agent-integration`) | `BR-03` Provider Wire & prompt assembly | `RT-09`, `RT-10`, `RT-11` | `PARTIAL` |
| `#1872` | Security Governance (`09-security-governance`) | `BR-05` Zero-Trust identity, `PermissionEpoch`, purge | `RT-06`, `RT-14`, `RT-15`, `RT-16` | `PARTIAL` |
| `#1873` | BMCP Protocol (`08-bmcp-protocol`) | `OD-04`, `NT-07`, `NT-08` | `RT-15`, `RT-16`, `RT-18` | `PARTIAL` |
| `#1874` | Performance & Concurrency Benchmarks | `NT-10` concurrent stress & WAL/purge latency | `RT-13`, `RT-20` | `PARTIAL` |

A gate MUST NOT be promoted to `coverage_complete: true` (`PROVEN`) in `scripts/ci/rt_contract.json` until its mapped Umbrella remediation item closes the Rust-side debt and passes re-verification in CI.
