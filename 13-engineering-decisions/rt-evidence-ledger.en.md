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

## 1. Scope and boundaries of this ledger

This document records only the test, static-source, registry, and CI execution evidence for RT-01–RT-20 against the V3 frozen contract, together with independent coverage verdicts supported by that evidence. This document does not modify gate definitions, does not modify `scripts/ci/rt_contract.json` or `scripts/ci/rt_gates.json`, and does not replace the original V3 contract.

Normative basis:

- `13-engineering-decisions/architecture-freeze-v3-contract.md`: §3 (3.1–3.7), §4 (RT-01–RT-20), Appendix A (BR-01–BR-07), and Appendix B (NT-01–NT-10).
- Umbrella Issues corresponding to RT-01–RT-20: #1865–#1874.
- Review baseline for this audit: `40afc35eb83761aa0f64dac893198bb064542a49`.

This review uses only two verdicts. They describe the **actual degree to which the evidence covers the V3 frozen contract**. They are neither machine-registry statuses nor equivalent to workflow success statuses.

| Verdict | Meaning |
|---|---|
| `PROVEN` | At the review baseline, locatable test or static evidence exists, with an actual execution record; the available evidence covers the V3 frozen requirements corresponding to the RT. Registration alone, successful compilation, or a green CI job must not be used as the sole basis for a `PROVEN` verdict. |
| `PARTIAL` | Some verifiable tests, static evidence, or execution records exist, but at least one V3 requirement still has an explicit gap, registration or execution is incomplete, or a critical boundary remains unverified. Every gap must be recorded separately, its evidence-completion method explained, and its owning Umbrella Issue identified. |

### 1.1 Relationship to the former four-tier verdict model

The previous ledger used four verdicts: `PROVEN`, `PARTIAL`, `NO-TEST-EXISTS`, and `PENDING`. This review under Issue #2620 consolidates the verdict model into `PROVEN` / `PARTIAL`:

- The former `NO-TEST-EXISTS` is no longer an independent tier. If the corresponding requirement has no test or other acceptable evidence, it must be classified as `PARTIAL`, with the specific sub-requirement lacking a test or evidence explicitly identified.
- The former `PENDING` is no longer an independent tier. If a test exists but has not been executed, cannot be executed, or its execution result cannot prove the requirement, it must be classified as `PARTIAL`, with the reason for non-execution or the unverified boundary recorded.
- A former `PROVEN` verdict may remain `PROVEN` only if it still satisfies the complete-coverage requirement after re-verification in this review.
- Execution-report `PASSED`, `coverage_complete=true`, CI workflow success, and this document's `PROVEN` verdict are different concepts. They must be recorded separately and must not substitute for one another.
- `UNVERIFIED` is a status in a registry or execution report, not a third verdict tier in this document. If a registry reports `UNVERIFIED`, but tests at another entry point, exact-SHA test source, and actual execution evidence are sufficient to prove complete coverage, this document may independently classify the gate as `PROVEN`; the registry status and its reason must still be retained.

### 1.2 Freshness rules (anti-rot)

This ledger is an evidence snapshot bound to an exact commit, not a statement of continuously current facts. Every subsequent change must be assessable for whether it has made the evidence stale.

1. **Exact SHA binding**: Every `Last verified` value must contain the full 40-character commit SHA and must equal the baseline on which the evidence was actually verified. A short SHA, `main`, `HEAD`, a date, or a value such as "recently" must not be used as a substitute. The historical M20 audit baseline for this ledger is `40afc35eb83761aa0f64dac893198bb064542a49` (recording only the Issue #2620 source-coverage snapshot, not live gate runs for subsequent PRs).
2. **Refresh in the same PR**: Any PR that touches implementation, tests, registries, check scripts, or workflows referenced by this ledger must refresh the affected evidence, verdict, and `Last verified` value in that same PR; where a PR only removes unbacked status fields from `rt_gates.json` without changing `crates/**` or RT test targets (such as PR #2974), it must not fabricate an ungenerated Run ID or overwrite the historical audit SHA, and must instead state that live gate status is governed strictly by the current `head` commit's live `check_rt_gates.py --run` and `rt-gates-report.json` measurement.
3. **Path-touch invalidation rule**: Once a path referenced by an evidence entry changes after that entry's `Last verified` SHA, the evidence entry must be re-verified. Neither an unchanged test function name nor a historical report bound to `40afc35eb83761aa0f64dac893198bb064542a49` may be treated as a substitute for live gate verification on the current PR `head`.
4. **Commit-count threshold**: As an additional freshness warning, count the commits touching each entry's referenced paths after its `Last verified` SHA. When the count reaches or exceeds 10, mark that entry as requiring refresh. This threshold is an alert; it does not replace the path-change check and does not automatically prove that the evidence is invalid.
5. **Preserve registry differences**: The independent statuses of `rt_contract.json`, `rt_gates.json`, check scripts, workflows, and this ledger must be recorded separately. If their statuses or coverage differ, the differences and root causes must be retained; do not erase those differences by changing the ledger's wording.
6. **Failures and skips must not be converted into passes**: A test command returning 0 while executing 0 tests, filtering out the target test, a benchmark scenario reported as `SKIPPED`, or compilation without execution must not be treated as evidence that the corresponding behavior passed.
7. **Re-verification scope**: On refresh, re-verify the corresponding V3 clauses, actual test assertions, real execution commands and outputs, test targets selected by the registries, and applicable CI workflows. For concurrency, cross-tenant, physical-persistence, cross-process, and timing boundaries, unit tests or the static existence of symbols must not substitute for end-to-end evidence.

## 2. Review baseline and measured execution evidence

### 2.1 Review baseline for this audit

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Exact baseline SHA: `40afc35eb83761aa0f64dac893198bb064542a49`
- GitHub MCP: Read the V3 frozen contract, existing Chinese and English ledgers, `scripts/ci/rt_contract.json`, `scripts/ci/check_rt_contract.py`, `scripts/ci/rt_gates.json`, `scripts/ci/check_rt_gates.py`, and the designated RT-01–RT-20 test sources at the SHA above.
- Remote execution node: `vm-43-ubuntu`.
- Independent worktree: `/tmp/rt2620-audit-40afc35`.
- Worktree baseline: During the historical Issue #2620 audit, `git rev-parse HEAD` returned `40afc35eb83761aa0f64dac893198bb064542a49` on a clean working tree; this historical baseline is strictly distinct from live gate-verification runs executed on the current PR #2974 `head`.
- Toolchain: The VM provides Python 3 and Cargo; Cargo is located at `/home/ubuntu/.cargo/bin`. To avoid modifying the repository or polluting the working directory, execution set `TMPDIR` to `/var/tmp/rt2620-tmp` and `CARGO_TARGET_DIR` to `/var/tmp/rt2620-cargo-target`.
- No repository implementation, test, registry, or workflow files were modified during this review.

### 2.2 `check_rt_contract.py`: strict registry result

Execution command:

```bash
python -X utf8 scripts/ci/check_rt_contract.py --jobs 2 --timeout 1800
```

Exit code: `2`.

Key output summary:

```text
RT CONTRACT SUMMARY: pass=3 fail=0 unverified=17
EXITCODE=2
```

This result reflects the registration policy implemented by `check_rt_contract.py`; it is not the final verdict of the independent review matrix.

The checker's core policy is that a statically registered command must execute successfully, the expected assertion marker must appear, and the gate must have `coverage_complete=true` before it can be recorded as registry `PASS`. An empty command, a missing marker, or `coverage_complete=false` cannot be recorded as registry `PASS`. Therefore:

- `3 PASS / 17 UNVERIFIED` does not mean that only three RTs have tests.
- `UNVERIFIED` does not automatically mean `PARTIAL` in this ledger; other test entry points, actual test source, and execution records must still be examined.
- Conversely, successful execution of an independent test cannot automatically correct a command, marker, or `coverage_complete` value in the registry.

The three registry PASS results from this run of `check_rt_contract.py` are RT-12, RT-13, and RT-19. The expected marker for RT-02 was not observed; the specific reason is described in the later RT-02 detailed section of this document.

### 2.3 `check_rt_gates.py --run`: measured execution by the second registry

Execution command:

```bash
python scripts/ci/check_rt_gates.py --run --report /var/tmp/rt2620-gates-report-final.json
```

Exit code: `0`.

Key raw output:

```text
RT SUMMARY: passed=20 failed=0 not_runnable=0 path_missing=0 registered_pending=0
RT gate evaluation: PASS (passed=20 failed=0 not_runnable=0 path_missing=0 registered_pending=0; 20/20 recorded runs)
```

The historical audit baseline `commit_sha` bound to the execution report above is (Issue #2620 historical snapshot only, not a live CI run for PR #2974's current `head`):

```text
40afc35eb83761aa0f64dac893198bb064542a49
```

This proves only that all 20 test targets registered in `rt_gates.json` produced successful execution records at the historical audit baseline `40afc35eb83761aa0f64dac893198bb064542a49`. It does not prove that every target covers all sub-requirements of its corresponding V3 RT. Test-function selection, assertion content, and uncovered contract boundaries are still reviewed individually against the source.

Per §1.2, PR #2974 neither fabricates an ungenerated Run ID nor substitutes the historical `40afc35eb83761aa0f64dac893198bb064542a49` snapshot for live verification: `status` and `evidence_run_url` have been removed from every `rt_gates.json` row, so the registry no longer stores a second truth. For PR #2974 and every subsequent commit, live gate status is governed strictly by the real-time `check_rt_gates.py --run` output and its `rt-gates-report.json` artifact (GitHub Actions `pull_request` workflows check out the synthetic merge commit `refs/pull/<n>/merge` and record its `commit_sha`, while push/local runs record current `HEAD`); this document, a registry comment, or any historical record cannot turn a red run green.

In particular:

- RT-03, RT-14, and RT-18 have no executable command in `rt_contract.json`, but they have test targets in `rt_gates.json`, which were executed by this run of `check_rt_gates.py --run`.
- RT-20 has a command in `rt_contract.json`; the crate graph tests executed by that command do not cover the same scope as the NT-10 runtime stress scenarios.
- `20/20` in `rt-gates-report.json` is the execution result for registered targets, not `20/20 PROVEN` in this ledger.
- The `rt_gates.json:NN-MM` line references used throughout this document point at positions from before `status` / `evidence_run_url` were removed; each gate block shifted up by the deletion, so those ranges are historical locators only and the gate `id` is authoritative.

### 2.4 Independent measured execution of the dedicated RT-06 / RT-07 tests

Execution command for the RT-06 dedicated test file:

```bash
cargo test --offline --manifest-path crates/bmcp-server/Cargo.toml --test rt_06_permission_epoch_invalidation -- --nocapture
```

Result:

```text
test result: ok. 4 passed; 0 failed; 0 ignored
```

Execution command for the RT-07 dedicated test file:

```bash
cargo test --offline --manifest-path crates/memory-runtime/Cargo.toml --test rt_07_watermark_conversion -- --nocapture
```

Result:

```text
test result: ok. 8 passed; 0 failed; 0 ignored
```

These two results prove that the dedicated test files were executable and passed on the baseline used in this review. However, the actual targets/functions selected by `rt_gates.json` do not cover all tests in these two dedicated files. Therefore, this ledger retains RT-06 and RT-07 as `PARTIAL`: the gaps concern registration and completeness of CI execution, not a misrepresentation of the dedicated tests that passed as failures.

### 2.5 NT-10 `brain-bench` focused measurement

Execution command:

```bash
cargo bench --offline -p brain-bench --bench nt10 -- --test
```

Exit code: `0`.

However, the benchmark explicitly reported that the following three scenarios were skipped. The command's exit code of 0 must not be interpreted as all NT-10 scenarios having passed:

```text
SKIPPED nt10/long_read_transaction_wal: unsupported before Criterion measurement:
SqliteMemoryStorage does not expose a read transaction handle, connection accessor, or WAL/checkpoint metrics

SKIPPED nt10/t2_physical_cleanup_latency: unsupported before Criterion measurement:
No production physical-cleanup job, completion receipt, or reclamation watermark is exposed

SKIPPED nt10/crash_recovery: unsupported before Criterion measurement:
No supported crash-injection harness or interrupted-transaction recovery fixture is available
```

These three scenarios respectively lack an available long-read-transaction/WAL measurement interface, production physical-cleanup completion evidence, and a crash-injection / interrupted-transaction recovery fixture. They are direct execution evidence for the gaps currently retained under RT-20.

### 2.6 GitHub Actions status for base SHA `40afc35eb83761aa0f64dac893198bb064542a49`

The following GitHub Actions workflow runs are all bound to the audit baseline base SHA `40afc35eb83761aa0f64dac893198bb064542a49`; all were triggered by `push` events. The results are:

| Workflow / check | Run ID | Result | Description |
|---|---:|---|---|
| Architecture Gates | `47555737605` | `success` | The `rt-gates`, `public-api-snapshot`, and `crate-layering` jobs succeeded. |
| Rust Phase 1 Workspace Tests | `47555737640` | `success` | The `rust-workspace-test` job succeeded. |
| Brain Bench CI | `47512048117` | `success` | The workflow succeeded; the execution scope of its `bench.yml` is not equivalent to coverage of the three skipped NT-10 scenarios. |
| Repository hygiene | `47555737756` | `failure` | This workflow failed on the base SHA. |
| Architecture document management gate | `47512048466` | `failure` | The GOV-DOC-002 metadata job failed. |

Therefore, the CI listed in this section for the base SHA must not be characterized as "all green". Architecture Gates, Rust Phase 1, and Brain Bench succeeded; Repository hygiene and the GOV-DOC-002 metadata check failed. This section describes only the CI status for the base SHA; the PR head CI status is not covered here and is recorded in PR #2845. Base SHA workflow runs must not be conflated with PR head check-run conclusions. These workflow statuses describe only their respective CI checks and do not replace the contract-coverage verdict for each RT.

## 3. RT-01–RT-20 summary verdicts

This section provides summary results only. It does not expand on the detailed evidence, sub-requirements, gaps, or additional-test steps for individual RTs. Those details are presented in the subsequent RT-01–RT-10 and RT-11–RT-20 sections, respectively.

The "Registry status" column lists both registries to avoid conflating the statuses of different execution entry points:

- `contract`: the status produced by `check_rt_contract.py` for `scripts/ci/rt_contract.json`.
- `gates`: the live verdict `check_rt_gates.py --run` produces for `scripts/ci/rt_gates.json`, recorded in the `rt-gates-report.json` artifact (which carries a `commit_sha`); the registry itself no longer stores a status field.
- `PASSED` (from live `check_rt_gates.py --run` and its `rt-gates-report.json` output report, not a static field in `rt_gates.json`) / `PASS` / `UNVERIFIED` are gate/registry statuses, not verdicts in this ledger.

| gate | verdict | Gap count | umbrella | Registry status |
|---|---|---:|---|---|
| RT-01 | `PARTIAL` | 2 | #1867 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-02 | `PARTIAL` | 2 | #1867 | contract: `UNVERIFIED` (expected marker not observed); gates: `PASSED` |
| RT-03 | `PROVEN` | 0 | #1867 | contract: `UNVERIFIED` (command is empty); gates: `PASSED` |
| RT-04 | `PROVEN` | 0 | #1866 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-05 | `PROVEN` | 0 | #1866 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-06 | `PARTIAL` | 1 | #1872 | contract: `UNVERIFIED`; gates: `PASSED` (dedicated 4/4 test run separately) |
| RT-07 | `PARTIAL` | 1 | #1869 | contract: `UNVERIFIED`; gates: `PASSED` (dedicated 8/8 test run separately) |
| RT-08 | `PROVEN` | 0 | #1870 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-09 | `PROVEN` | 0 | #1870 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-10 | `PARTIAL` | 1 | #1870 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-11 | `PROVEN` | 0 | #1870 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-12 | `PROVEN` | 0 | #1867 | contract: `PASS`; gates: `PASSED` |
| RT-13 | `PROVEN` | 0 | #1867 | contract: `PASS`; gates: `PASSED` |
| RT-14 | `PROVEN` | 0 | #1867 | contract: `UNVERIFIED` (command is empty); gates: `PASSED` |
| RT-15 | `PROVEN` | 0 | #1872 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-16 | `PROVEN` | 0 | #1872 | contract: `UNVERIFIED`; gates: `PASSED` |
| RT-17 | `PROVEN` | 0 | #1869 | contract: `UNVERIFIED` (`unverified_reason` is stale); gates: `PASSED` |
| RT-18 | `PARTIAL` | 2 | #1873 | contract: `UNVERIFIED` (command is empty); gates: `PASSED` |
| RT-19 | `PROVEN` | 0 | #1868 | contract: `PASS`; gates: `PASSED` |
| RT-20 | `PARTIAL` | 4 | #1874 | contract: `UNVERIFIED` (`coverage_complete=false`); gates: `PASSED` |

**Independent verdict counts for this review: `PROVEN=13`, `PARTIAL=7`.** Any gate where registry results differ from the independent verdict must retain both statuses, with the specific reason explained in the detailed section; registry green status must not be equated directly with complete contract coverage to erase the difference.

#### RT-01 — Single SQLite UoW, Seven Ports, and Complete Rollback

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.1, §3.2 / BR-01, BR-07 / NT-01, NT-06, NT-10
- umbrella_issues: #1867 (Memory Brain & Storage Physical Consistency)
- registered_test: `cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test uow_atomicity uow_atomicity_rolls_back_fence_and_index_together -- --exact --nocapture`
- gates_target: `scripts/ci/rt_gates.json:31-43`; target `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`. This entry does not configure `case_names` and is recorded by target test file; the contract command separately selects one exact test in `uow_atomicity`.
- actual_test_files:
  - `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`
  - `crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs`
  - `crates/memory-storage-sqlite/tests/uow_atomicity.rs`
- actual_test_functions:
  - `five_steps_land_in_one_commit_cursor` (`rt_01_single_uow.rs:264`)
  - `second_begin_inside_the_uow_returns_explicit_error` (`:382`)
  - `failure_at_index_invalidation_rolls_every_table_back` (`:420`)
  - `independent_connection_write_probe_is_rejected_as_busy` (`:495`)
  - `port_writes_are_gated_on_the_uow_handle` (`:537`)
  - `gid_decisions_land_on_the_callers_transaction` (`:569`)
  - `event_acceptance_and_compile_outbox_share_one_transaction` (event-store file `:101`)
  - `identical_acceptance_and_outbox_replay_preserve_original_rows` (`:154`)
  - `missing_accepted_event_cannot_create_compile_outbox` (`:193`)
  - `acceptance_and_outbox_roll_back_together` (`:205`)
  - `active_write_tx_rejects_nested_transaction_control` (`:223`)
  - Exact contract test: `uow_atomicity_rolls_back_fence_and_index_together` (`uow_atomicity.rs`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Partially covered; storage transaction steps, event/outbox, and GID each have assertions, but there is no proof that all seven Ports are bound to the same transaction | `rt_01_single_uow.rs:264-380,537-602`; event-store `:101-222`; `uow_ports.rs:83-136` |
| Concurrency | Covered: a second begin while the same UoW is open and a write through an independent connection are rejected; the combined concurrent-call behavior of all seven Ports is not proven | `rt_01_single_uow.rs:382-418,495-535` |
| Fault injection | Covered: after failure at the index invalidation step, the entire transaction state rolls back; events/outbox also have a separate rollback test | `rt_01_single_uow.rs:420-493`; event-store `:205-222` |
| Cross-tenant | N/A; the core acceptance target of this RT is transaction coordination and Port binding | V3 `architecture-freeze-v3-contract.md:218-236` |
| Physical persistence | Covered: SQLite table state is read back through an independent connection after commit, and the snapshot remains consistent after failure | `rt_01_single_uow.rs:264-380,420-493` |
| Cross-process | N/A; existing assertions verify an independent connection, which is not equivalent to cross-process acceptance | `rt_01_single_uow.rs:495-535` |
| Temporal & Epoch | Partially covered; the commit cursor aligns with the fence cursor and lock waiting is bounded, but epoch changes under a joint transaction involving all seven Ports are not covered | `rt_01_single_uow.rs:264-380,382-418` |

- gaps:
  - **RT-01-G1**
    - Missing boundary: end-to-end proof that all seven orthogonal Ports use the same `ActiveWriteTx`, especially `AdmissionLedgerPort`.
    - Why existing evidence is insufficient: V3 defines seven Ports (`architecture-freeze-v3-contract.md:204-216`); general Ports use `&mut Tx` (`uow_ports.rs:83-136`), but `AdmissionLedgerPort` remains in a transitional interface shape. Its comments explicitly state that `with_immediate_tx` and the adapter's `begin_immediate`/`commit` serve as a transitional solution and that it has not yet converged on receiving the UoW tx (`admission.rs:208-224`). Existing storage tests impose the `ActiveWriteTx` type constraint on only some Ports (`rt_01_single_uow.rs:537-567`).
    - Additional testing required: add an integration test that invokes EventAcceptance, DAuthority, CanonicalCommit, CompileOutbox, AdmissionLedger, PublicationDecision, and GidDecision Ports in sequence on the `ActiveWriteTx` returned by a single `SqliteUnitOfWork::begin_write()`. Assert that all writes become visible together after the same commit, and that no Port independently begins/commits or creates a second write connection.
  - **RT-01-G2**
    - Missing boundary: joint fault rollback covering the write paths of all seven Ports.
    - Why existing evidence is insufficient: current rollback tests cover D fence, projection, canonical mutation, and index invalidation (`rt_01_single_uow.rs:420-493`), while event/outbox rollback is tested separately (event-store `:205-222`). These two groups of evidence do not include AdmissionLedger, GID, and all other Port writes in the same transaction.
    - Additional testing required: in the seven-Port integration test from G1, inject a failure once after each Port write. After each failure, discard the transaction and use a new connection to compare every table against its pre-transaction snapshot. Assert that none of the affected tables for any of the seven Ports retains residual data, and that cursors, projection, outbox, and admission/GID state all roll back.
- registry_status: contract **UNVERIFIED** (the command exists, but `coverage_complete=false`; its `unverified_reason` explicitly states that the existing rollback test does not prove that all seven Ports share the same `ActiveWriteTx`, see `rt_contract.json:11-38`); gates **PASSED** (`rt_gates.json:31-43`, proving only that the target test recorded by that gate passed, not complete seven-Port coverage).
- audit_reason: RT-01 already has fairly specific empirical evidence for its transaction core: within the same storage UoW, the fence, projection, canonical mutation, and index watermark use the same commit cursor; a second begin and writes through an independent connection are rejected; the storage snapshot is restored on failure; and event/outbox and GID each separately demonstrate writes through the caller's transaction. However, the normative V3 object is the seven orthogonal Ports, not several separate transaction tests. `AdmissionLedgerPort` retains a transitional transaction shape, and there is no unified success and failure path covering all seven Ports. Therefore, the gate's PASSED status cannot be elevated to complete PROVEN. Retain PARTIAL, with the gaps limited to shared tx binding and joint rollback across all seven Ports.

#### RT-02 — FTS Writes Must Be Authorized by the Current D Authority

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2, §3.3 / BR-01 / NT-05, NT-06
- umbrella_issues: #1867 (Memory Brain & Storage Physical Consistency)
- registered_test: `cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt02_single_uow_fence rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected -- --exact --nocapture`
- gates_target: `scripts/ci/rt_gates.json:45-68`; targets include `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs`, `uow_atomicity.rs`, and `sc12_projection_fail_closed.rs`; selected cases are `rt02_d_fence_advanced_in_same_tx_fails_closed`, `uow_atomicity_rolls_back_fence_and_index_together`, `uow_fts_write_path_requires_active_write_tx`, `rt02_stale_when_cursor_advances_without_generation_change`, and `rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence`.
- actual_test_files:
  - `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs`
  - `crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs`
  - `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs`
  - `crates/memory-storage-sqlite/tests/uow_atomicity.rs`
  - `crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs`
- actual_test_functions:
  - `rt02_d_fence_advanced_in_same_tx_fails_closed` (`rt02_single_uow_fence.rs:40`)
  - `rt02_gated_write_succeeds_and_is_searchable` (`rt_02_fts_authority.rs:61`)
  - `rt02_raw_fts_insert_bypass_is_visible_without_authority_gate` (same file `:94`)
  - The other three functions selected by the gates: `uow_atomicity_rolls_back_fence_and_index_together`, `uow_fts_write_path_requires_active_write_tx`, `rt02_stale_when_cursor_advances_without_generation_change`, and `rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence` (each in the file identified under `gates_target`).
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Partially covered; verifies fail-closed behavior after a same-transaction fence change and controlled FTS writes, but a raw SQL write bypass has also been observed in testing | `rt02_single_uow_fence.rs:40`; `rt_02_fts_authority.rs:61-124` |
| Concurrency | N/A; the core of this RT is the source of write authorization, not concurrency-race acceptance | `rt_contract.json:41-68` |
| Fault injection | Partially covered; stale authority and rollback-related gate cases exist, but the contract target does not cover all write entry points | `rt_gates.json:60-66` |
| Cross-tenant | N/A; the direct target of this RT is binding FTS writes to D Authority | `rt_contract.json:41-43` |
| Physical persistence | Partially covered; FTS search can observe the index results of controlled writes and raw inserts, but it has not been proven that all callable write entry points are protected | `rt_02_fts_authority.rs:61-124` |
| Cross-process | N/A; the existing target does not require a cross-process write-authorization test | `rt_gates.json:45-68` |
| Temporal & Epoch | The path that rejects stale state after the fence advances in the same transaction is covered; it has not been proven that all FTS write paths read the current D Authority | `rt02_single_uow_fence.rs:40`; `rt_gates.json:60-66` |

- gaps:
  - **RT-02-G1**
    - Missing boundary: every FTS write entry point reachable by production callers must be constrained by the current D Authority, with no bypass through local Storage projection or raw-write interfaces.
    - Why existing evidence is insufficient: the controlled path has `rt02_gated_write_succeeds_and_is_searchable`, but `rt_02_fts_authority.rs:94`'s `rt02_raw_fts_insert_bypass_is_visible_without_authority_gate` explicitly demonstrates that a direct raw FTS insert does not pass through the authority gate. This test does not itself prove that the production API can reach this bypass, but it also does not prove that the production exposure surface has closed it.
    - Additional testing required: enumerate all write entry points through publicly accessible production Storage/FTS APIs. For each entry point, construct three states separately—no fence, expired fence, and cursor advancement without generation change—and assert that all writes fail closed. Also add an API exposure-surface test proving that production callers cannot obtain raw FTS write capability that bypasses the authority gate.
  - **RT-02-G2**
    - Missing boundary: the contract's exact test selector must actually execute the existing test rather than pass with zero tests run.
    - Why existing evidence is insufficient: the function name registered in the contract is `rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected` (`rt_contract.json:44-55`), while the actual function name in source is `rt02_d_fence_advanced_in_same_tx_fails_closed` (`rt02_single_uow_fence.rs:40`). When `--exact` is used with the registered name, the execution output is `running 0 tests` and `1 filtered out`, while the exit code is still 0. Therefore, the exit code does not prove that the test assertions actually ran.
    - Additional testing required: align the contract test name with the actual function name in source. After running, assert that stdout contains exactly the target test's `... ok` and `running 1 test`. Also add a negative checker test: when the exact name does not exist, it must be classified as failure or UNVERIFIED and must not be marked PASS solely because the exit code is 0.
- registry_status: contract **UNVERIFIED** (the exact test name does not match, and `coverage_complete=false`; `rt_contract.json:41-68`); gates **PASSED** (`rt_gates.json:45-68`, recording the correctly named function as a case along with other supplementary cases).
- audit_reason: RT-02 has evidence that advancing the D fence within the same transaction causes stale state to fail closed, as well as tests showing that controlled FTS writes succeed and are searchable. However, the raw FTS insert bypass test reveals a write boundary that must be explicitly closed; current evidence is insufficient to infer whether production callers can reach that raw path. At the same time, the contract's exact filter name is incorrect, and the empirical run still exits with code 0 despite running zero tests. These are, respectively, insufficient write-surface coverage and inaccurate registry execution. Therefore, retain PARTIAL; gates PASSED cannot justify upgrading it to PROVEN.

#### RT-03 — Concurrent Forget, Read, and Index Must Not Expose Suppressed Data

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2, §3.3, §3.6 / BR-01 / NT-01, NT-05, NT-06, NT-10
- umbrella_issues: #1867 (Memory Brain & Storage Physical Consistency)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:70-82`; target `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`, with no `case_names` configured; the entire target file is recorded as the gate.
- actual_test_files:
  - `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`
- actual_test_functions:
  - `concurrent_reader_never_observes_the_target_after_t1_returns` (`:183`)
  - `index_rebuild_racing_a_forget_never_resurrects_the_target` (`:299`)
  - `write_lock_wait_is_bounded_and_reported_without_partial_state` (`:383`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; the read path cannot see the target after T1 returns, index rebuild does not resurrect the target, and lock failure leaves no partial state | `rt_03_concurrent_forget_read_index.rs:183-298,299-382,383-...` |
| Concurrency | Covered; concurrent reader, Forget, and index-rebuild races each have dedicated tests | `rt_03_concurrent_forget_read_index.rs:183-382` |
| Fault injection | N/A; the registered acceptance focus of this RT is concurrent interleaving and fail-closed behavior, rather than injecting failures at each write step | `rt_gates.json:70-82` |
| Cross-tenant | N/A; the acceptance target of this test file is concurrent consistency across Forget/Read/Index | `rt_contract.json:71-83` |
| Physical persistence | Covered; the tests use SQLite fixtures and observe persisted state and index read-back | `rt_03_concurrent_forget_read_index.rs:49-150,183-382` |
| Cross-process | N/A; existing tests verify interleaving across concurrent threads/connections and do not claim cross-process coverage | `rt_03_concurrent_forget_read_index.rs:177-298` |
| Temporal & Epoch | Covered; T1 return is used as the visibility boundary, and bounded write-lock waiting is checked | `rt_03_concurrent_forget_read_index.rs:183-298,383-...` |

- gaps: N/A (no uncovered mandatory acceptance gap in this round's verdict).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; the registered reason still claims that there is no complete concurrent integration test, see `rt_contract.json:71-83`); gates **PASSED** (`rt_gates.json:70-82`, with the target file registered as fault-injection/integration evidence).
- audit_reason: the empirical test file contains three tests directly corresponding to the acceptance objectives: a reader no longer observes the target after T1 returns; an index rebuild racing with Forget does not resurrect the target; and write-lock waiting is bounded without leaving partial state. The test scope matches V3's core assertions for fail-closed concurrent Forget/Read/Index behavior. The contract registry still has no executable command, and its `unverified_reason` does not match the test file that actually exists. This is a registry-status issue and is insufficient to overturn behavioral evidence already recorded by the gate and supported by test source. Therefore, classify as PROVEN under the established matrix while retaining the factual contract status of UNVERIFIED.

#### RT-04 — Authority Evidence Must Not Be Forged Through External Construction or Deserialization

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2 / BR-02 / N/A
- umbrella_issues: #1866 (Domain Model, Fact/Claim & Provenance Contracts)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:84-95`; target `crates/bmcp-server/tests/rt_04_evidence_construction.rs`, with no `case_names` configured; the entire target file is recorded as the gate.
- actual_test_files:
  - `crates/bmcp-server/tests/rt_04_evidence_construction.rs`
- actual_test_functions:
  - `struct_literals_cannot_construct_either_evidence_type` (`:45`)
  - `untrusted_json_cannot_deserialize_evidence` (`:80`)
  - `no_unchecked_or_numeric_evidence_constructors_exist` (`:105`)
  - `the_two_same_named_forget_fence_evidence_types_cannot_impersonate` (`:138`)
  - `authorization_evidence_cannot_be_forged_outside_its_issuer` (`:170`)
  - `all_authority_evidence_types_reject_serde_round_trips` (`:230`)
  - `an_untampered_triple_is_accepted` (`:346`)
  - `a_tampered_epoch_is_rejected_as_expired` (`:361`)
  - `tampered_identity_dimensions_are_rejected_individually` (`:393`)
  - `tampered_cursor_and_canonical_commit_are_rejected` (`:463`)
  - `tampered_fence_state_is_rejected` (`:536`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; private construction, serde rejection, unchecked-construction rejection, and tampered-evidence rejection each have independent assertions | `rt_04_evidence_construction.rs:45-229,230-279,346-560` |
| Concurrency | N/A; Evidence anti-forgery and cross-field validation do not require concurrency for acceptance | `rt_contract.json:86-99` |
| Fault injection | N/A; tests use compile failures and input tampering for validation, not runtime fault injection | `rt_04_evidence_construction.rs:40-229` |
| Cross-tenant | Covered; tampering with identity binding dimensions is covered and should be interpreted together with RT-05's complete tenant replay tests | `rt_04_evidence_construction.rs:393-462` |
| Physical persistence | N/A; this RT accepts the Evidence type-construction and verification boundary | `rt_04_evidence_construction.rs:45-279` |
| Cross-process | N/A; this is not an independent acceptance requirement for Evidence construction anti-forgery | `rt_contract.json:86-99` |
| Temporal & Epoch | Covered; epoch tampering is rejected as expired Evidence | `rt_04_evidence_construction.rs:361-392` |

- gaps: N/A (no uncovered mandatory acceptance gap in this round's verdict).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; `rt_contract.json:86-99`); gates **PASSED** (`rt_gates.json:84-95`).
- audit_reason: this test file verifies not only rejection of serde deserialization, but also struct literals, unchecked/numeric constructors, the Issuer boundary, and tampering with epoch, identity dimensions, cursor/canonical commit, and fence state. It also includes the positive baseline `an_untampered_triple_is_accepted`, preventing the tests from proving only that “everything is rejected.” These assertions directly correspond to the anti-forgery Evidence requirement of BR-02. The contract has no executable command, so the contract registry remains UNVERIFIED; however, the independent gate has registered the target tests and recorded PASSED, and source coverage is sufficient to support the PROVEN verdict for this item.

#### RT-05 — Cursor/Epoch Type Isolation and Rejection of Principal, Tenant, and Scope Replay

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2, §3.6 / BR-02 / NT-01
- umbrella_issues: #1866 (Domain Model, Fact/Claim & Provenance Contracts)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:97-124`; targets `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` and `crates/memory-runtime/tests/rt_05_replay_rejection.rs`; case selection covers the four domain types being non-interchangeable, prohibition of default/max/min synthesis, index-generation isolation, rejection of principal/scope/tenant replay, and positive acceptance of consistent Evidence.
- actual_test_files:
  - `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs`
  - `crates/memory-runtime/tests/rt_05_replay_rejection.rs`
- actual_test_functions:
  - `harness_rejects_a_broken_snippet_and_accepts_a_valid_one` (domain `:175`)
  - `four_domains_are_pairwise_incomparable_unaddable_and_unconvertible` (`:184`)
  - `same_domain_operations_remain_available` (`:225`)
  - `no_cursor_or_epoch_is_default_constructible` (`:235`)
  - `no_cross_domain_max_or_min_synthesis` (`:245`)
  - `index_generation_is_not_a_canonical_commit_cursor` (`:265`)
  - `a_consistent_triple_is_accepted` (runtime `:66`)
  - `tenant_a_evidence_cannot_read_tenant_b_candidates` (`:80`)
  - `principal_replay_is_rejected` (`:95`)
  - `scope_replay_is_rejected` (`:107`)
  - `matching_fence_and_commit_cursors_do_not_short_circuit_the_scope_check` (`:119`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; pairwise non-interchangeability of the four cursor/epoch types, prohibition of synthesis, and Evidence replay rejection all have positive and negative assertions | domain `:184-280`; runtime `:66-...` |
| Concurrency | N/A; the main acceptance target of this RT is type isolation and Evidence binding, not concurrent writes | `rt_gates.json:97-124` |
| Fault injection | N/A; the compile harness negative case verifies that illegal type usage does not compile, rather than performing runtime fault injection | domain `:117-182` |
| Cross-tenant | Covered; Tenant A's Evidence must not read Tenant B candidates | runtime `:80-94` |
| Physical persistence | N/A; the core type-isolation and replay-rejection tests use domain values and the runtime verifier | domain `:184-280`; runtime `:66-...` |
| Cross-process | N/A; cross-process behavior is not an independent acceptance item for this RT | `rt_gates.json:97-124` |
| Temporal & Epoch | Covered; cursor/epoch domains are non-interchangeable, and matching cursors cannot bypass the scope check | domain `:184-280`; runtime `:119-...` |

- gaps: N/A (no uncovered mandatory acceptance gap in this round's verdict).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; `rt_contract.json:101-114`); gates **PASSED** (`rt_gates.json:97-124`).
- audit_reason: domain tests use compile-time negative cases to verify that the four cursor/epoch domains cannot be compared, added, converted, or default-constructed, and also prohibit cross-domain max/min synthesis. Runtime tests further verify rejection of principal, tenant, and scope replay, with positive acceptance of a consistent triple. In particular, matching fence/commit cursors must not short-circuit the scope check, covering a path where comparing cursor values alone could incorrectly allow access. This evidence aligns with the binding requirements of NT-01 and BR-02, so the verdict is PROVEN under the matrix. The missing contract registration does not change the coverage conclusion supported by the gate and source evidence.

#### RT-06 — Advancing PermissionEpoch Must Reject Old Authorization Evidence

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2, §3.6 / BR-02 / NT-01, NT-10
- umbrella_issues: #1872 (Security, Authorization & Global Forget Governance)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:127-154`; the gate's primary target is `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs`, with additional targets `crates/memory-authorization/tests/epoch_monotonic_authorization.rs` and `crates/memory-runtime/tests/retrieval_suppression.rs`; 11 cases are registered, including epoch monotonicity, same-epoch idempotence, stale suppression, final-handoff rechecking, persistence across reopen, and concurrent advancement.
- actual_test_files:
  - `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs`
  - `crates/memory-authorization/tests/epoch_monotonic_authorization.rs`
  - `crates/memory-runtime/tests/retrieval_suppression.rs`
- actual_test_functions:
  - `permission_epoch_is_persisted_across_storage_reopen` (`rt_06_permission_epoch_invalidation.rs:91`)
  - `stale_authorization_evidence_is_rejected_after_persisted_epoch_advance` (`:125`)
  - `concurrent_epoch_advance_and_evidence_check_fail_closed_after_advance` (`:159`)
  - `concurrent_advances_are_monotonic_and_grants_follow_the_epoch` (`:218`)
  - The names of the selectors in the other two additional gate targets are recorded in the registry as `forward_epoch_passes`, `regressing_decision_epoch_is_refused`, `future_epoch_is_refused`, `same_epoch_is_idempotent`, `unknown_domain_is_refused`, `stale_permission_epoch_is_suppressed`, and `final_handoff_rechecks_advanced_fence_epoch_and_regression`; this audit does not present these selector names as source function names that have been individually verified line by line.
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | The main paths for epoch persistence, rejection of old Evidence, and concurrent advancement are covered | `rt_06_permission_epoch_invalidation.rs:91-257` |
| Concurrency | Covered; concurrent epoch advancement and Evidence checking, as well as monotonicity across multiple advances, are tested | `rt_06_permission_epoch_invalidation.rs:159-... ,218-...` |
| Fault injection | N/A; existing targets verify epoch races and rejection behavior, not transaction fault injection | `rt_gates.json:127-154` |
| Cross-tenant | N/A; this RT directly accepts the invalidation relationship between PermissionEpoch and old Evidence | `rt_contract.json:116-129` |
| Physical persistence | Covered; the permission epoch remains persisted after storage reopen | `rt_06_permission_epoch_invalidation.rs:91-124` |
| Cross-process | N/A; reopen and concurrent threads have been verified, but this does not establish cross-process coverage | `rt_06_permission_epoch_invalidation.rs:91-257` |
| Temporal & Epoch | The main paths are covered; old Evidence is rejected after advancement, and concurrent advances remain monotonic | `rt_06_permission_epoch_invalidation.rs:125-... ,159-... ,218-...` |

- gaps:
  - **RT-06-G1**
    - Missing boundary: the four dedicated RT-06 tests must be explicitly bound as auditable gate selections and, together with the additional final-handoff/retrieval-suppression cases, form a reproducible complete acceptance set.
    - Why existing evidence is insufficient: the dedicated file empirically passes 4/4, but the `planned_test_paths` list in `rt_gates.json:135-152` includes only `epoch_monotonic_authorization.rs` and `retrieval_suppression.rs`, and does not include the primary target `rt_06_permission_epoch_invalidation.rs` in `planned_test_paths`. The same gate lists 11 case selectors, while only four actual functions can be confirmed line by line in the dedicated file. Independent test success and complete binding to gate selectors are two different facts.
    - Additional testing required: explicitly add `rt_06_permission_epoch_invalidation.rs` to the gate's actual execution path; list the four dedicated functions and the cases from the two additional test files in separate groups; when running the gate, assert that each target test executes at least once, report the actual run count, and verify that it is nonzero. Retain the assertion that final handoff rejects old authorization after epoch advancement.
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`, and its old explanation states that existing epoch-monotonicity tests do not establish end-to-end invalidation of stale Evidence; `rt_contract.json:116-129`); gates **PASSED** (`rt_gates.json:127-154`); dedicated test file's independent execution result: **4 passed, 0 failed**.
- audit_reason: RT-06 does have behavioral evidence: the dedicated tests verify epoch persistence, rejection of old Evidence after persisted advancement, fail-closed behavior during concurrent advancement and verification, and monotonicity of concurrent advances. Independent execution passed 4/4. The reason for retaining PARTIAL is that the gate's primary target path does not match its `planned_test_paths` list, and the registry selectors do not clearly map execution of the four dedicated-file functions one by one. This gap concerns auditable execution binding; it should not be misstated as a complete absence of tests for core PermissionEpoch behavior, nor should gate PASSED alone be taken to prove that selector execution is complete.

#### RT-07 — The Single Authoritative Conversion from IndexWatermark to DerivedIndexWatermark

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2 / BR-02b / NT-01
- umbrella_issues: #1869 (Memory Runtime, Retrieval & Forget Suppression)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:157-174`; target `crates/memory-runtime/tests/rt_07_watermark_conversion.rs`; six case selectors are registered: deterministic conversion, reported gap, unknown fence, zero generation, partition imbalance, and the single conversion entry point.
- actual_test_files:
  - `crates/memory-runtime/tests/rt_07_watermark_conversion.rs`
- actual_test_functions:
  - `conversion_is_deterministic_and_uses_authoritative_metadata` (`:122`)
  - `a_reported_gap_is_preserved_and_has_no_verified_generation` (`:143`)
  - `an_unreported_fence_leaves_gap_and_generation_unknown` (`:151`)
  - `an_imbalanced_partition_is_not_silently_max_merged` (`:160`)
  - `persisted_commit_ahead_of_verified_commit_is_rejected` (`:172`)
  - `unregistered_partition_is_rejected` (`:180`)
  - `duplicate_partition_ids_are_rejected_as_a_batch` (`:191`)
  - `exactly_one_audited_conversion_exists_in_the_workspace` (`:201`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Partially covered; deterministic behavior, gaps, unknowns, partition imbalance, stale commit, and the single conversion entry point are all tested | `rt_07_watermark_conversion.rs:122-208` |
| Concurrency | N/A; this RT accepts pure conversion semantics and a single conversion entry point | `rt_contract.json:131-143` |
| Fault injection | N/A; current tests verify rejection of invalid/imbalanced watermarks and do not constitute runtime fault injection | `rt_07_watermark_conversion.rs:160-200` |
| Cross-tenant | N/A; conversion inputs are watermark and authority metadata | `rt_07_watermark_conversion.rs:78-120` |
| Physical persistence | N/A; this RT accepts the pure conversion boundary, not storage persistence | `rt_07_watermark_conversion.rs:115-208` |
| Cross-process | N/A; the conversion function is a local pure conversion and does not require cross-process behavior | `rt_07_watermark_conversion.rs:115-208` |
| Temporal & Epoch | Partially covered; reported gaps, unreported fences, commit-ahead, and unknown generation are verified, but there is no dedicated assertion for zero generation | `rt_07_watermark_conversion.rs:143-179` |

- gaps:
  - **RT-07-G1**
    - Missing boundary: when `generation == 0`, it must remain unknown and must not produce a seemingly verified generation 0.
    - Why existing evidence is insufficient: the gate case explicitly registers `a_zero_generation_stays_unknown_instead_of_becoming_generation_zero` (`rt_gates.json:166-172`), but that function does not exist in the actual test file. The current file has gap/unknown and partition-imbalance tests (`rt_07_watermark_conversion.rs:143-170`), but they cannot replace an independent assertion for the zero-value boundary.
    - Additional testing required: add the test `a_zero_generation_stays_unknown_instead_of_becoming_generation_zero`, with an `IndexWatermark` input whose generation is 0 and with no verified metadata. Assert that the conversion result does not produce a verified generation in the form `Some(0)`, and that the unknown/gap state is retained as required by the contract. Then add this function to the gate case list that is actually executed.
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; `rt_contract.json:131-143`); gates **PASSED** (`rt_gates.json:157-174`); dedicated test file's independent execution result: **8 passed, 0 failed**.
- audit_reason: current conversion tests cover determinism, authoritative metadata, reported/unreported gaps, partition imbalance, commit-ahead, unregistered partitions, duplicate partition IDs, and the single conversion entry point in the workspace. Independent execution passed 8/8, which is sufficient to prove most conversion constraints. However, the gate explicitly lists a zero-generation-specific case, while the source has no corresponding test function. Other unknown/gap tests cannot replace a direct assertion that the zero value is not incorrectly treated as a valid generation. Therefore, retain one PARTIAL gap that can be addressed with a direct test.

#### RT-08 — Region Stage Changes Must Not Alter Multi-Turn User/Assistant History Ordering

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4, §3.5 / BR-03 / NT-02, NT-09
- umbrella_issues: #1870 (Memory Context Manager & Versioning)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:177-187`; target `crates/memory-context/tests/rt_08_history_ordering.rs`, with no `case_names` configured; the entire target file is recorded as the gate.
- actual_test_files:
  - `crates/memory-context/tests/rt_08_history_ordering.rs`
- actual_test_functions:
  - `rt_08_history_ordering_survives_region_stage_transitions` (`:51`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; after Promotion, Demotion, and a local jump, the target Region changes while other Regions remain unchanged, and User/Assistant ordering is preserved | `rt_08_history_ordering.rs:51-...` |
| Concurrency | N/A; this RT accepts Region Stage changes and preservation of history ordering | `rt_gates.json:177-187` |
| Fault injection | N/A; this RT does not require runtime fault injection | `rt_contract.json:146-158` |
| Cross-tenant | N/A; test inputs are multi-turn sessions and Region projection | `rt_08_history_ordering.rs:30-100` |
| Physical persistence | N/A; this RT accepts the structural and ordering semantics of context projection | `rt_08_history_ordering.rs:51-100` |
| Cross-process | N/A; cross-process behavior is outside the acceptance scope of Region Stage ordering semantics | `rt_gates.json:177-187` |
| Temporal & Epoch | Session-turn ordering is covered; this is not expanded into a claim of timestamp or epoch persistence verification | `rt_08_history_ordering.rs:51-... ,91-...` |

- gaps: N/A (no uncovered mandatory acceptance gap in this round's verdict).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; `rt_contract.json:146-158`); gates **PASSED** (`rt_gates.json:177-187`).
- audit_reason: this test constructs three rounds of User/Assistant history and performs Stage2-to-Stage1 promotion, Stage1-to-Stage2 demotion, and an entity/symbol jump that promotes only the target Region. It then asserts that unaffected Regions retain their original values, that the global stage reflects the remaining Region state, and that User/Assistant content and original order remain unchanged across every turn (`rt_08_history_ordering.rs:51-...`). These assertions directly cover RT-08's Region-local transition and multi-turn history-ordering objectives. The contract registry has no executable command, but the independent gate has registered the target file and recorded PASSED; therefore, classify this item as PROVEN under the matrix.

#### RT-09 — Host Thinking Read-Back Must Be Isolated from Historical Assistant Text

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4 / BR-03 / NT-04
- umbrella_issues: #1870 (Memory Context Manager & Versioning)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:189-199`; target `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`, with no `case_names` configured; the entire target file is recorded as the gate.
- actual_test_files:
  - `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`
- actual_test_functions:
  - `rt09_thinking_window_is_isolated_from_context_selection` (`:66`)
  - `rt09_window_digest_changes_for_every_semantic_mutation` (`:124`)
  - `rt09_unrecoverable_references_fail_closed_on_new_and_deserialize` (`:180`)
  - `rt09_a_readback_isolated_and_digest_only_rejected` (`:236`)
  - `rt09_b_redacted_and_hidden_never_expose_body` (`:286`)
  - `rt09_c_epoch_forget_digest_and_idempotence` (`:310`)
  - `rt09_d_lifecycle_precedes_digest_validation` (`:327`)
  - `rt09_e_all_twelve_lifecycle_and_body_state_combinations` (`:344`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; ThinkingWindow isolation, digest changes, rejection of unrecoverable references, readback visibility, and lifecycle/body-state combinations all have assertions | `rt_09_thinking_readback_isolation.rs:66-121,124-211,236-385` |
| Concurrency | N/A; this RT accepts readback isolation and reference validity and does not require concurrency | `rt_gates.json:189-199` |
| Fault injection | N/A; tests use invalid references, expired epochs, and incorrect digest inputs, rather than runtime fault injection | `rt_09_thinking_readback_isolation.rs:180-211,310-385` |
| Cross-tenant | N/A; the direct acceptance target of this RT is isolation between Host readback and historical Assistant content | `rt_09_thinking_readback_isolation.rs:236-308` |
| Physical persistence | N/A; tests verify the in-memory semantics of ThinkingView and readback | `rt_09_thinking_readback_isolation.rs:213-385` |
| Cross-process | N/A; cross-process behavior is outside the acceptance scope of ThinkingView reference resolution semantics | `rt_gates.json:189-199` |
| Temporal & Epoch | Covered; stale epoch, forget watermark, digest changes, and lifecycle validation preceding digest validation are verified | `rt_09_thinking_readback_isolation.rs:310-385` |

- gaps: N/A (no uncovered mandatory acceptance gap in this round's verdict).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; `rt_contract.json:161-174`); gates **PASSED** (`rt_gates.json:189-199`).
- audit_reason: this file covers isolation of readback from historical text, non-disclosure of body for Redacted/Hidden states, rejection of DigestOnly references, fail-closed behavior for reference construction and deserialization, digest sensitivity to semantic changes, and rejection during resolution of stale epochs/forgotten bodies/stale digests/lifecycle states. The final test exhaustively covers all 12 combinations of three lifecycle states and four body states; only Active + BodyAuthoritative can be resolved successfully. The evidence aligns with RT-09's isolation and digest-invalidation objectives, so classify it as PROVEN. The absence of a contract command remains separately recorded as registry UNVERIFIED.

#### RT-10 — Semantic Equivalence of High-Cache, Balanced, and Low-Cache

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4, §3.5 / BR-03 / NT-09, NT-10
- umbrella_issues: #1870 (Memory Context Manager & Versioning)
- registered_test: `NONE`
- gates_target: `scripts/ci/rt_gates.json:201-212`; target `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs`, with no `case_names` configured; the entire target file is recorded as the gate.
- actual_test_files:
  - `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs`
- actual_test_functions:
  - `layouts_differ_without_changing_selection_semantics` (`:85`)
  - `lifecycle_forget_suppression_is_policy_independent` (`:125`)
  - `authorization_scope_is_enforced_under_every_policy` (`:150`)
  - `provenance_and_digest_integrity_are_policy_independent` (`:177`)
  - `ordering_truncation_and_suppression_are_deterministic` (`:214`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Partially covered; layout, Forget suppression, scope, provenance/digest, and ordering/truncation are tested across the three policies, but inputs with differing Trust/Taint are not covered | `rt_10_cache_policy_equivalence.rs:9-13,85-237` |
| Concurrency | N/A; this RT accepts semantic equivalence across three cache policies and does not require concurrency | `rt_gates.json:201-212` |
| Fault injection | N/A; tests use lifecycle, scope, digest, and other counterexample inputs, not runtime fault injection | `rt_10_cache_policy_equivalence.rs:125-210` |
| Cross-tenant | Partially covered; foreign scope rejection is verified, but there is no complete multi-tenant Trust/Taint differential comparison | `rt_10_cache_policy_equivalence.rs:150-173` |
| Physical persistence | N/A; tests directly verify ContextCandidate selection and snapshot hash semantics | `rt_10_cache_policy_equivalence.rs:41-81,177-210` |
| Cross-process | N/A; cross-process behavior is not required by this RT's policy-equivalence tests | `rt_gates.json:201-212` |
| Temporal & Epoch | N/A; current tests focus on lifecycle suppression and deterministic ordering, with no independent epoch-semantic requirement | `rt_10_cache_policy_equivalence.rs:125-237` |

- gaps:
  - **RT-10-G1**
    - Missing boundary: semantic equivalence of the three CachePolicy variants for non-clean Taint/Trust inputs.
    - Why existing evidence is insufficient: the test helper `candidate()` always sets taint to `TaintSet::clean()` (`rt_10_cache_policy_equivalence.rs:41-57`). Although the five tests cover layout, lifecycle, scope, provenance/digest, and ordering/truncation (`:85-237`), they do not construct untrusted/tainted candidates or assert that the three policies preserve the same security semantics for trust/taint propagation or presentation. The V3 gate criterion explicitly requires Trust/Taint among the five semantic invariants (`rt_contract.json:176-188`).
    - Additional testing required: construct at least three input classes for the same candidate set: clean, untrusted-source, and tainted. Execute the complete selection/render path under HighCache, Balanced, and LowCache. Assert that the taint set, trust state, rejection/degradation behavior, and visible content are completely identical. Add a differential test that fails if any policy produces higher trust or loses taint.
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`, with the reason explicitly stating that there is no three-policy differential semantic-equivalence test; `rt_contract.json:176-188`); gates **PASSED** (`rt_gates.json:201-212`).
- audit_reason: current tests do cover layout differences with unchanged selection semantics across the three policies, Forget lifecycle suppression, scope enforcement, provenance/digest integrity, and ordering/truncation determinism. Therefore, there is evidence of policy equivalence; it is not absent. However, candidate construction always uses clean taint, so the tests cannot prove that different policies do not alter the trust state, taint propagation, or presentation-security semantics of non-clean content. V3 explicitly includes Trust/Taint among the five equivalence invariants, making this a substantive coverage gap that must not be replaced by the other four categories of tests. Retain PARTIAL under the established matrix.

#### RT-11 — High-Cache Tail Rotation Must Preserve Complete ConversationTurns

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4 / BR-03 / NT-02、NT-04
- umbrella_issues: #1870 (Memory Context Manager & Versioning)
- registered_test: `NONE`
- gates_target: RT-11 entry in `scripts/ci/rt_gates.json`; target `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs`
- actual_test_functions:
  - `max_turns_one_drops_oldest_two_complete_turns_and_keeps_newest` (`:106`)
  - `max_turns_zero_drops_every_complete_turn` (`:169`)
  - `max_turns_equal_to_length_keeps_every_turn` (`:199`)
  - `max_turns_greater_than_length_keeps_every_turn` (`:208`)
  - `max_turns_one_retains_turn_two_from_a_two_turn_input` (`:217`)
  - Helper assertions `assert_turn_2_exchanges_are_intact` (`:53`) and `assert_all_turns_kept` (`:89`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; verifies retention/discarding of complete turns, original ordering, non-overlap, and integrity of ToolCall/ToolResult exchanges | `rt_11_conversation_turn_rotation.rs:53-104,106-167,169-225` |
| Concurrency | N/A; this RT accepts turn-splitting semantics and does not involve concurrent writes | RT-11 entry in `rt_gates.json` |
| Fault injection | N/A; this RT does not involve runtime fault injection | `rt_11_conversation_turn_rotation.rs:106-225` |
| Cross-tenant | N/A; the rotation input is a sequence of ConversationTurns | `rt_11_conversation_turn_rotation.rs:22-104` |
| Physical persistence | N/A; the test subject is the turn structure at the context layer | `rt_11_conversation_turn_rotation.rs:106-225` |
| Cross-process | N/A; this RT does not require cross-process rotation | RT-11 entry in `rt_gates.json` |
| Temporal & Epoch | Covered for turn ordering and tail-truncation boundaries; turn ordering is not over-interpreted as Epoch persistence | `rt_11_conversation_turn_rotation.rs:106-225` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; the RT-11 entry in `rt_contract.json` still says that the whole-ConversationTurn test is not registered); gates **PASSED** (RT-11 entry in `rt_gates.json`).
- audit_reason: The test uses complete `ConversationTurn` objects as the rotation unit. It verifies retention/discarding when max_turns is 0, 1, equal to the input length, and greater than the input length. It also asserts the ordering of dropped and kept turns, that the two sets do not overlap, and—through the exchange-integrity helper assertions—that ToolCall/ToolResult exchanges are not split apart. `max_turns_one_drops_oldest_two_complete_turns_and_keeps_newest` also emits the contract's expected marker `RT11_COMPLETE_CONVERSATION_TURN_ROTATION`. The contract registry has not been updated, which is a registration omission; source code and the gate already provide direct evidence covering this core invariant. Therefore, under the established matrix, the verdict is PROVEN.

#### RT-12 — T1 Online Forget Completes the Authority-State and Visibility Transition in a Single Commit

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.3 / BR-01、BR-04 / NT-01、NT-05、NT-06
- umbrella_issues: #1867 (Memory Brain & Storage Physical Consistency)
- registered_test: `cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test forget_t1_t2 t1_fences_projects_and_enqueues_without_reclaiming -- --exact --nocapture`
- gates_target: RT-12 entry in `scripts/ci/rt_gates.json`; target `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs`
- actual_test_functions:
  - `t1_moves_every_observable_state_in_one_commit` (`:200`)
  - `t1_is_online_while_an_old_reader_snapshot_is_open` (`:320`)
  - `t2_finalizes_the_debt_and_zeroes_the_canary` (`:381`)
  - `t1_is_idempotent_on_the_d_path_and_keeps_the_projection_empty` (`:415`)
  - `a_rejected_t1_leaves_no_trace` (`:443`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; checks D Fence, permission epoch, Forgotten projection, payload tombstone, FTS invalidation, cleanup debt, and read-path invisibility | `rt_12_online_forget.rs:200-319` |
| Concurrency | Covered; while an old reader snapshot remains readable, T1 must complete online, and a new connection must observe the committed Forget | `rt_12_online_forget.rs:320-380` |
| Fault injection | Covered; a rejected T1 must leave no partial changes to the fence, cleanup debt, index, or projection | `rt_12_online_forget.rs:443-...` |
| Cross-tenant | N/A; this file uses a single scope to verify T1 atomicity; cross-tenant isolation is accepted by RT-16 | `rt_12_online_forget.rs:107-123,200-319` |
| Physical persistence | Covered; verifies committed persistence results through raw SQLite queries, readback from a new connection, FTS count, page_count, and cleanup-state checks | `rt_12_online_forget.rs:200-319,320-380,381-414` |
| Cross-process | N/A; validation using old/new SQLite connections is not equivalent to a cross-process crash-recovery test | `rt_12_online_forget.rs:320-380` |
| Temporal & Epoch | Covered; checks D fence generation, D cursor, permission epoch, immediate T1 effectiveness, idempotent replay, and subsequent T2 completion | `rt_12_online_forget.rs:200-319,381-442` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **PASS** (the command and `required_paths` are registered, with `coverage_complete=true`; RT-12 entry in `rt_contract.json`); gates **PASSED** (RT-12 entry in `rt_gates.json`). The old test filename registered in the contract and the gate's current dedicated test file are different paths. Therefore, PASS only means that the contract command itself passed; the two paths are not treated as the same test.
- audit_reason: The dedicated test covers T1 advancing the D Fence, updating the projection, clearing FTS documents, writing the payload tombstone, and persisting T2 cleanup debt in one commit. It also verifies that T1 does not wait for the old reader to release, does not perform physical compaction, and that a fresh connection immediately observes the invisible state. Additional tests cover T2 canary zero-hit, T1 idempotency, and the absence of residual state after a rejected request. Together, this evidence covers the core lifecycle requirement that T1 and T2 remain separate. The mismatch between the old contract command's target file and the gate target is a registry-maintenance issue, not a behavioral gap that remains open in this round's matrix.

#### RT-13 — T2 Safely Retries Around Long-Running Readers and Completes Maintenance

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.3 / BR-04 / NT-06、NT-10
- umbrella_issues: #1867 (Memory Brain & Storage Physical Consistency)
- registered_test: `cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt_13_maintenance_reader_contention t2_retry_scheduler_completes_after_reader_releases_during_backoff -- --exact --nocapture`
- gates_target: RT-13 entry in `scripts/ci/rt_gates.json`; target `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`; six selected cases:
  `t2_checkpoint_blocked_by_long_reader_reports_busy`,
  `t2_checkpoint_success_reports_truncated_wal`,
  `t2_checkpoint_succeeds_after_reader_releases`,
  `t2_retry_scheduler_alerts_and_returns_pending_when_reader_remains`,
  `t2_retry_scheduler_completes_after_reader_releases_during_backoff`,
  `t2_pending_cleanup_resumes_after_database_reopen`.
- actual_test_files:
  - `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`
- actual_test_functions:
  - `t2_checkpoint_blocked_by_long_reader_reports_busy` (`:155`)
  - `t2_checkpoint_success_reports_truncated_wal` (`:193`)
  - `t2_checkpoint_succeeds_after_reader_releases` (`:214`)
  - `t2_retry_scheduler_alerts_and_returns_pending_when_reader_remains` (`:251`)
  - `t2_retry_scheduler_completes_after_reader_releases_during_backoff` (`:319`)
  - `t2_pending_cleanup_resumes_after_database_reopen` (`:389`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; verifies T2 busy, pending debt, successful retry, canary zero-hit, and recovery after reopen | `rt_13_maintenance_reader_contention.rs:155-430` |
| Concurrency | Covered; triggers T2 while a long-running Reader holds a snapshot; another thread releases the reader during backoff | `rt_13_maintenance_reader_contention.rs:155-192,214-250,319-388` |
| Fault injection | Covered; triggers failure through a real WAL checkpoint-busy condition, then checks retry exhaustion and the success path after release | `rt_13_maintenance_reader_contention.rs:155-192,251-318,319-388` |
| Cross-tenant | N/A; this RT focuses on SQLite maintenance and reader contention | `rt_13_maintenance_reader_contention.rs:75-87,155-430` |
| Physical persistence | Covered; checks checkpoint frames, WAL state, persisted cleanup debt, and recovery after database reopen | `rt_13_maintenance_reader_contention.rs:193-250,389-...` |
| Cross-process | Partially covered; database reopen checks persistence recovery, but does not constitute multi-process crash-recovery acceptance | `rt_13_maintenance_reader_contention.rs:389-...` |
| Temporal & Epoch | Covered; verifies bounded retry counts/backoff while the reader blocks, and that the scheduler completes cleanup and clears debt after the reader releases | `rt_13_maintenance_reader_contention.rs:251-388` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **PASS** (the command, target path, and `coverage_complete=true` are registered; RT-13 entry in `rt_contract.json`); gates **PASSED** (RT-13 entry in `rt_gates.json`, listing six cases).
- audit_reason: The tests cover checkpoint busy while a reader is holding a snapshot, T2 debt remaining pending, retry-exhaustion alerts, direct retry after the reader releases, and scheduler detection of reader release during backoff followed by cleanup completion. They also verify that cleanup debt can be recovered after reopening the database. The six cases in the dedicated test file match the gate selection, and the contract command also points to the successful-retry function in that dedicated file. The reopen evidence is not overstated as cross-process crash recovery; RT-13's core acceptance requirement is safe waiting/retrying and eventual completion of T2 when blocked by a long-running reader. The existing evidence is sufficient to support PROVEN.

#### RT-14 — WAL, SHM, Journal, Backup, and Snapshot Purge Results Must Be Audited Separately

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.3 / BR-04 / NT-06、NT-10
- umbrella_issues: #1867 (Memory Brain & Storage Physical Consistency)
- registered_test: `NONE`
- gates_target: RT-14 entry in `scripts/ci/rt_gates.json`; target `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs`
- actual_test_functions:
  - `rt_14_each_purge_artifact_is_audited_separately` (`:151`)
  - Helper functions `audit_file` (`:114`), `describe` (`:132`), `journal_mode` (`:86`), `integrity` (`:93`), `file_digest` (`:100`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; generates an independent audit result for each physical artifact type rather than inheriting the main database cleanup result | `rt_14_purge_state_audit.rs:114-150,151-...` |
| Concurrency | N/A; this RT targets independent auditing of physical-copy state | `rt_14_purge_state_audit.rs:151-...` |
| Fault injection | N/A; the test checks artifact state and audit evidence, not T2 retry fault injection | `rt_14_purge_state_audit.rs:114-150` |
| Cross-tenant | N/A; this test uses a namespace fixture to verify artifact auditing and does not target cross-tenant isolation | `rt_14_purge_state_audit.rs:48-75,139-150` |
| Physical persistence | Covered; independently checks file existence, size, database integrity, journal mode, and digest | `rt_14_purge_state_audit.rs:77-112,114-150` |
| Cross-process | N/A; cross-process execution is not an independent acceptance condition for this artifact matrix | RT-14 entry in `rt_gates.json` |
| Temporal & Epoch | N/A; this RT does not accept Fence/Epoch monotonicity | `rt_14_purge_state_audit.rs:114-...` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; the registered reason says an independent WAL/SHM/Journal/Backup/Snapshot purge matrix is missing; RT-14 entry in `rt_contract.json`); gates **PASSED** (RT-14 entry in `rt_gates.json`).
- audit_reason: The source already contains the dedicated `rt_14_each_purge_artifact_is_audited_separately` test and helper functions for independent artifact auditing. These can separately observe physical file state, size, integrity, journal mode, and digest. The test target directly corresponds to the physical purge audit registered in the gate, whose status is PASSED. The contract still has no command, and its `unverified_reason` conflicts with the current source test's existence. This is stale registry content rather than missing behavioral evidence. Therefore, under the established matrix, this round's verdict is PROVEN while the contract status remains accurately recorded as UNVERIFIED.

#### RT-15 — BMCP Transport Identity Must Originate from a Verified TransportContext

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-02 / NT-01、NT-07
- umbrella_issues: #1872 (Security, Authorization & Global Forget Governance)
- registered_test: `NONE`
- gates_target: RT-15 entry in `scripts/ci/rt_gates.json`; target `crates/bmcp-server/tests/rt_15_transport_identity.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/bmcp-server/tests/rt_15_transport_identity.rs`
- actual_test_functions:
  - `rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params` (`:65`)
  - `rt_15_invalid_transport_credential_never_reaches_memory_port` (`:120`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; verifies that the identity received by the Memory Port comes from the transport and cannot be overridden by params.principal_id | `rt_15_transport_identity.rs:65-119` |
| Concurrency | N/A; this RT accepts identity provenance and the dispatch boundary | `rt_15_transport_identity.rs:65-145` |
| Fault injection | Covered; an invalid transport credential must fail before reaching the Memory Port | `rt_15_transport_identity.rs:120-...` |
| Cross-tenant | Partially covered; verifies that transport identity cannot be overridden by parameters, while full cross-tenant search/read is accepted by RT-16 | `rt_15_transport_identity.rs:65-119` |
| Physical persistence | N/A; this RT accepts transport dispatch identity | `rt_15_transport_identity.rs:65-145` |
| Cross-process | N/A; the test verifies identity propagation from transport to Port within the BMCP server process boundary | `rt_15_transport_identity.rs:65-145` |
| Temporal & Epoch | N/A; this RT does not accept PermissionEpoch or D Fence advancement | `rt_15_transport_identity.rs:65-145` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; the registered explanation considers the existing inline transport_auth test insufficient to form an end-to-end params.principal_id dispatch test; RT-15 entry in `rt_contract.json`); gates **PASSED** (RT-15 entry in `rt_gates.json`).
- audit_reason: The dedicated test directly passes transport identity through to the Memory Port and uses params.principal_id spoofing as a counterexample. Another test verifies that an invalid credential never reaches the Memory Port. These assertions directly cover RT-15's authoritative identity source and fail-closed boundary. The contract's empty command and outdated explanation do not reflect the dedicated test file; this is registry lag. The gate has registered that file and recorded PASSED, so under the established matrix the verdict is PROVEN.

#### RT-16 — BMCP Search/Read Must Reject Cross-Tenant Resource Access

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-02 / NT-01、NT-07
- umbrella_issues: #1872 (Security, Authorization & Global Forget Governance)
- registered_test: `NONE`
- gates_target: RT-16 entry in `scripts/ci/rt_gates.json`; target `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`
- actual_test_functions:
  - `rt_16_cross_tenant_spoofing_never_reaches_port` (`:135`)
  - `rt_16_argument_tenant_and_principal_spoofing_is_rejected` (`:155`)
  - `rt_16_missing_or_invalid_credentials_fail_closed` (`:172`)
  - `rt_16_missing_scope_or_capability_fails_closed` (`:185`)
  - `rt_16_cross_tenant_resource_is_rejected_without_disclosure` (`:390`)
  - `rt_16_same_tenant_resource_is_returned_with_exact_facts` (`:425`)
  - `rt_16_missing_tenant_is_rejected_at_the_transport_boundary` (`:475`)
  - `rt_16_sqlite_search_and_read_are_isolated_by_authenticated_tenant` (`:626`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; verifies cross-tenant rejection, non-disclosure, positive same-tenant readback, and rejection of transport spoofing | `rt_16_cross_tenant_authorization.rs:135-200,390-497,626-...` |
| Concurrency | N/A; this RT's core is tenant authorization and information isolation | `rt_16_cross_tenant_authorization.rs:135-200,390-497` |
| Fault injection | Covered; missing/invalid credentials, missing scope/capability, and forged tenant/principal must all fail closed | `rt_16_cross_tenant_authorization.rs:155-200,475-497` |
| Cross-tenant | Covered; cross-tenant resources are rejected without disclosure, and SQLite Search/Read is isolated by authenticated tenant | `rt_16_cross_tenant_authorization.rs:390-474,626-...` |
| Physical persistence | Covered; after writing tenant-scoped records into a SQLite fixture, Search/Read requests verify the authenticated-tenant constraint | `rt_16_cross_tenant_authorization.rs:498-625,626-...` |
| Cross-process | N/A; the test verifies the combined BMCP transport/server path and does not claim multi-process isolation on that basis | `rt_16_cross_tenant_authorization.rs:116-200,331-425` |
| Temporal & Epoch | N/A; this RT does not verify permission epoch changes | `rt_16_cross_tenant_authorization.rs:135-200,390-497` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; the old explanation says there is no end-to-end cross-tenant search/read test; RT-16 entry in `rt_contract.json`); gates **PASSED** (RT-16 entry in `rt_gates.json`).
- audit_reason: The tests cover more than parameter spoofing and missing permissions. They directly construct cross-tenant resource requests and assert that rejection does not disclose resource facts; the same-tenant path verifies that exact facts are returned, and the SQLite combined path further covers Search and Read isolation under the authenticated tenant. This evidence directly corresponds to RT-16's cross-tenant fail-closed objective. The contract's missing command and outdated explanation have fallen behind the current test file; the gate has registered the dedicated test and recorded PASSED. Therefore, under the established matrix, the verdict is PROVEN.

#### RT-17 — Untrusted Taint Must Propagate Through Search, Read, Compression, and Projection

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-02 / NT-05、NT-07
- umbrella_issues: #1869 (Memory Runtime, Retrieval & Forget Suppression)
- registered_test: `NONE`
- gates_target: RT-17 entry in `scripts/ci/rt_gates.json`; target `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs`
  - `crates/memory-domain/src/trust.rs`
- actual_test_functions:
  - `rt17_protocol_envelope_preserves_direct_untrusted_taint` (`:5`)
  - `rt17_protocol_envelope_preserves_derived_taint` (`:23`)
  - `rt17_protocol_envelope_preserves_both_taint_bits` (`:40`)
  - `rt17_protocol_envelope_does_not_accept_duplicate_taint_keys` (`:62`)
  - `rt17_protocol_envelope_rejects_trailing_data_after_taint_payload` (`:79`)
  - `rt17_search_path_keeps_each_candidates_taint` (`:123`)
  - `rt17_read_path_keeps_content_taint_and_content` (`:162`)
  - `rt17_compression_path_derivation_retains_taint` (`:179`)
  - `rt17_projection_path_derivation_retains_taint` (`:193`)
  - `rt17_empty_taint_is_never_inflated` (`:210`)
  - `rt17_partial_taint_object_is_rejected_not_defaulted_clean` (`:233`)
  - `rt17_merge_is_monotonic_and_never_clears` (`:242`)
  - `rt17_tainted_input_is_refused_at_the_trust_boundary` (`:251`)
  - `search_and_read_return_the_declared_taint_not_a_constant` (`:491`)
  - `undeclared_rows_stay_conservative_in_the_adapter` (`:562`)
  - `clean_content_entering_context_stays_clean_across_projection` (`:595`)
  - `untrusted_content_stays_tainted_across_search_read_compression_projection` (`:642`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; covers protocol envelope, direct/derived taint, malformed-payload rejection, monotonic merge, and propagation through four content paths | `rt_17_untrusted_taint_propagation.rs:5-102,123-270,491-700` |
| Concurrency | N/A; this RT accepts non-clearing taint propagation and does not assume concurrency | `rt_17_untrusted_taint_propagation.rs:123-270` |
| Fault injection | Covered; duplicate keys, trailing data, partial taint objects, and trust-boundary refusal all have rejection assertions | `rt_17_untrusted_taint_propagation.rs:62-102,233-270` |
| Cross-tenant | N/A; this RT focuses on taint provenance and propagation chains and does not replace RT-16 tenant isolation | `rt_17_untrusted_taint_propagation.rs:123-270,491-700` |
| Physical persistence | Covered; includes the combined SQLite adapter/search/read/projection path and verifies that content and taint are returned consistently | `rt_17_untrusted_taint_propagation.rs:304-400,491-700` |
| Cross-process | N/A; a protocol envelope roundtrip is not equivalent to a multi-process deployment test | `rt_17_untrusted_taint_propagation.rs:5-122` |
| Temporal & Epoch | Partially covered; proves taint merge is monotonic and is not cleared, but does not prove PermissionEpoch or D Fence temporal behavior | `rt_17_untrusted_taint_propagation.rs:242-270,642-...` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; `unverified_reason` claims that `TaintSet`, `ContentTrust`, and `untrusted_source` do not exist; RT-17 entry in `rt_contract.json`); gates **PASSED** (RT-17 entry in `rt_gates.json`).
- audit_reason: The contract's `unverified_reason` directly contradicts source facts at this SHA: `ContentTrust` is defined at `trust.rs:161`, `TaintSet` at `trust.rs:196`, and `untrusted_source()` at `trust.rs:217`. The tests also cover protocol serialization and four propagation paths—Search, Read, Compression, and Projection—verifying that clean content is not incorrectly elevated and untrusted content is not incorrectly cleared, while rejecting incomplete or malformed taint representations. What the contract needs corrected is its outdated existence statement and its missing command registration; neither constitutes an implementation-level gap. Therefore, the matrix verdict is PROVEN.

#### RT-18 — BMCP Catalog, Schema, Dispatch, Authorization, and Return Parity

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-05 / NT-07、NT-08
- umbrella_issues: #1873 (BMCP Protocol Canonical Baseline & Conformance)
- registered_test: `NONE`
- gates_target: RT-18 entry in `scripts/ci/rt_gates.json`; target `crates/bmcp-server/tests/rt_18_catalog_parity.rs`, with no `case_names` configured; the entire target file is executed.
- actual_test_files:
  - `crates/bmcp-server/tests/rt_18_catalog_parity.rs`
  - `crates/bmcp-server/src/tool_catalog.rs`
- actual_test_functions:
  - `rt_18_published_catalog_matches_the_pinned_contract` (`:220`)
  - `rt_18_schema_dispatch_parity_rejects_arguments_the_schema_forbids` (`:285`)
  - `rt_18_authz_parity_gates_every_identity_tool_fail_closed` (`:352`)
  - `rt_18_unknown_and_phase2_tools_are_rejected_not_silently_dispatched` (`:411`)
  - `rt_18_return_shape_matches_the_published_output_envelope` (`:432`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Partially covered; catalog, schema dispatch, authz, unknown-tool denial, and return envelope are covered, but there is no item-by-item evidence for complete eight-dimension parity | `rt_18_catalog_parity.rs:220-269,285-349,352-429,432-481` |
| Concurrency | N/A; this RT accepts protocol-definition and dispatch parity | `rt_18_catalog_parity.rs:220-481` |
| Fault injection | Some rejection paths are covered; unknown tools, Phase 2 tools, missing required parameters, extra parameters, and missing identity/scope/capability all fail closed | `rt_18_catalog_parity.rs:285-429` |
| Cross-tenant | Partially covered; authorization tests check identity class, scope, and capability, but are not an independent cross-tenant resource-isolation test | `rt_18_catalog_parity.rs:352-408` |
| Physical persistence | N/A; this RT focuses on protocol schema/dispatch/return parity | `rt_18_catalog_parity.rs:220-481` |
| Cross-process | N/A; existing tests cover the server dispatch entry point and do not establish independent cross-process conformance | `rt_18_catalog_parity.rs:151-219` |
| Temporal & Epoch | Partially covered; fail-closed identity authorization is covered, but complete output taint/lifecycle/epoch semantic parity is not | `rt_18_catalog_parity.rs:352-408,432-481` |

- gaps:
  - **RT-18-G1**
    - Missing boundary: Item-by-item, auditable mapping of all eight parity dimensions required by V3 to test assertions, especially OutputSchema and actual output semantics not yet covered by the existing catalog/schema/dispatch/authz/return tests.
    - Why the existing evidence is insufficient: Existing tests explicitly cover the published catalog, rejection of extra/missing parameters by the schema, identity-tool authorization, unknown/Phase 2 tool denial, and the `content`/`isError` structure of the successful response envelope (`rt_18_catalog_parity.rs:220-481`); however, these tests do not individually prove that all eight parity dimensions have independent assertions. The corresponding V3 requirements are at `architecture-freeze-v3-contract.md:1438-1470`.
    - Additional testing required: Establish an eight-dimension parity matrix, binding each dimension to a separate test or independent assertion. Compare the published input schema, dispatcher parameter validation, handler behavior, authorization, OutputSchema, actual Return envelope, error codes/error shapes, and unknown-tool denial item by item. Each item must include one positive and one negative input, and emit the dimension name for CI inspection.
  - **RT-18-G2**
    - Missing boundary: Runtime consistency proof for OutputTaintPolicy and EffectParity.
    - Why the existing evidence is insufficient: The current return-shape test checks the JSON-RPC result structure, content array, text part, and `isError` type (`rt_18_catalog_parity.rs:432-481`); this is not equivalent to validating the taint policy of returned content and tool side-effect semantics. Current authz parity also cannot replace per-tool verification of EffectParity.
    - Additional testing required: Add OutputTaintPolicy tests: provide different states such as clean, untrusted, and redacted/hidden, and assert that output does not lose taint or incorrectly expose restricted content. Add EffectParity tests: declare the expected effect class for each tool and separately assert successful execution, rejection, and repeated invocation, verifying that actual side effects match the catalog/protocol declarations. Add both test groups to the RT-18 gate and check that each case executes at least once.
- registry_status: contract **UNVERIFIED** (`command=[]`, `required_paths=[]`, `coverage_complete=false`; the old explanation acknowledges that current tests do not cover complete eight-dimension parity; RT-18 entry in `rt_contract.json`); gates **PASSED** (RT-18 entry in `rt_gates.json`).
- audit_reason: The current dedicated tests already provide important Phase 1 parity evidence: comparison of the tool catalog with the pinned catalog, schema/dispatcher parameter consistency, fail-closed authorization for identity tools, rejection of unknown/Phase 2 tools, and the successful return-envelope structure. However, V3's acceptance criterion is complete eight-dimension parity, not merely passing several major dispatch tests. Structural checks of OutputSchema also cannot prove OutputTaintPolicy and EffectParity. The gaps are therefore limited to complete dimension mapping and proof of these two runtime semantics. The gate's PASSED status only means that the registered target passed; the contract remains UNVERIFIED. The verdict therefore remains PARTIAL.

#### RT-19 — Memory Compiler Must Not Depend on the SQLite Adapter or rusqlite

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.1 / BR-05 / NT-08
- umbrella_issues: #1868 (Memory Compiler & Producer Publication)
- registered_test: `python -m pytest scripts/ci/test_rt_19_crate_layering.py -v`
- gates_target: RT-19 entry in `scripts/ci/rt_gates.json`; target `scripts/ci/test_rt_19_crate_layering.py`, executed as a pytest file.
- actual_test_files:
  - `scripts/ci/test_rt_19_crate_layering.py`
  - `scripts/ci/check_crate_layering.py`
  - `scripts/ci/rt19_pending_removal.json`
- actual_test_functions:
  - `test_layer_matrix_covers_the_workspace_exactly_once` (`:139`)
  - `test_every_exemption_still_reproduces` (`:146`)
  - `test_no_reverse_edge_outside_the_exemption_list` (`:160`)
  - `test_compiler_declares_no_banned_dependency_or_feature` (`:172`)
  - `test_actual_banned_edges_equal_the_registered_baseline` (`:199`)
  - `test_head_baseline_is_subset_of_base_branch_baseline` (`:219`)
  - `test_empty_baseline_turns_a_banned_edge_into_a_hard_failure` (`:249`)
  - `test_expanding_the_baseline_fails_even_if_actual_matches_it` (`:253`)
  - `test_rusqlite_is_declared_in_no_dependency_table` (`:261`)
  - `test_no_compiler_source_references_the_rusqlite_api` (`:280`)
  - `test_default_graph_activates_neither_the_adapter_nor_rusqlite` (`:288`)
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Covered; checks manifests, dependency tables, all-features/default graph, source references, baseline ratchet, and reverse dependency edges | `test_rt_19_crate_layering.py:139-306` |
| Concurrency | N/A; RT-19 accepts dependency-graph boundaries and the baseline ratchet | `test_rt_19_crate_layering.py:139-306` |
| Fault injection | Policy negative cases are covered; injecting a new banned edge, expanding the baseline, or retaining a dependency declaration must cause failure | `test_rt_19_crate_layering.py:249-278` |
| Cross-tenant | N/A; this RT does not involve tenant data access | `test_rt_19_crate_layering.py:172-217` |
| Physical persistence | N/A; this RT accepts Cargo manifests, source code, and dependency-resolution graphs | `test_rt_19_crate_layering.py:172-306` |
| Cross-process | N/A; Cargo metadata/tree subprocesses are used to resolve dependencies and do not represent cross-process business-protocol acceptance | `test_rt_19_crate_layering.py:83-99,118-132` |
| Temporal & Epoch | Partially covered; the subset ratchet between the head baseline and base-branch baseline performs version comparison, but does not involve business Epochs | `test_rt_19_crate_layering.py:42-80,219-247` |

- gaps: N/A (this round's verdict identifies no uncovered mandatory acceptance gap).
- registry_status: contract **PASS** (the command, target path, and `coverage_complete=true` are registered; RT-19 entry in `rt_contract.json`); gates **PASSED** (RT-19 entry in `rt_gates.json`).
- audit_reason: The RT-19 tests do not merely check the current Cargo graph. They also check that the `memory-compiler` manifest contains no banned dependency/feature, that source code does not reference rusqlite, that neither the default nor all-features graph includes prohibited dependencies, and that the baseline ratchet prevents new edges or expanded exemptions from concealing new edges. The tests also include negative cases that deliberately inject a banned edge or expand the baseline, verifying that the gate actually fails. The contract command and gate target both point to the same test file, and the coverage marker is complete. Therefore, under the matrix, the verdict is PROVEN.

#### RT-20 — Dependency Graph for Fourteen Crates and brain-bench, and NT-10 Runtime Stress

- verdict / evidence_commit_sha / v3_section / blocking_requirements (BR) / normative_requirements (NT): **PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.1、§3.3 / BR-05 / NT-08、NT-10
- umbrella_issues: #1874 (Phase 1 Minimal Vertical Slice & Rust Reference Implementation)
- registered_test: `python -m pytest scripts/ci/test_rt_20_crate_graph.py -v`
- gates_target: RT-20 entry in `scripts/ci/rt_gates.json`; target `scripts/ci/test_rt_20_crate_graph.py`, executed as a pytest file. The NT-10 benchmark is located at `benchmarks/brain-bench/benches/nt10.rs`, but is not part of that pytest command itself.
- actual_test_files:
  - `scripts/ci/test_rt_20_crate_graph.py`
  - `scripts/ci/check_crate_layering.py`
  - `benchmarks/brain-bench/benches/nt10.rs`
  - `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs`
  - `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`
- actual_test_functions:
  - `Rt20DependencyGraphTests.test_workspace_membership_is_pinned` (`:44`)
  - `Rt20DependencyGraphTests.test_each_member_maps_to_its_physical_crate` (`:60`)
  - `Rt20DependencyGraphTests.test_layer_order_is_contiguous_and_each_layer_owns_members` (`:73`)
  - `Rt20DependencyGraphTests.test_no_cross_layer_reverse_edges` (`:83`)
  - `Rt20DependencyGraphTests.test_dependency_graph_is_acyclic` (`:98`)
  - `Rt20DependencyGraphTests.test_concurrent_metadata_resolution_matches_the_serial_baseline` (`:119`)
  - `Rt20DependencyGraphTests.test_concurrent_graph_derivation_is_deterministic_and_acyclic` (`:138`)
  - `Rt20DependencyGraphTests.test_dense_synthetic_graph_stays_acyclic_and_stable_under_stress` (`:162`)
  - NT-10 scenario functions: `long_read_transaction_wal` (`nt10.rs:298`), `t2_physical_cleanup_latency` (`:349`), `crash_recovery` (`:372`); these functions currently return `unsupported` and do not count as completed tests.
- Boundary coverage table:

| Boundary | Coverage | Evidence (file:line or execution output) |
|---|---|---|
| Assertion completeness | Partially covered; pytest covers workspace membership, layer ownership, reverse edges, acyclicity, and concurrent graph derivation, but NT-10 runtime scenarios are incomplete | `test_rt_20_crate_graph.py:44-184`; `nt10.rs:298-388` |
| Concurrency | Partially covered; there are tests for concurrent stability of dependency metadata and graph derivation, but these are not equivalent to production runtime stress tests for Forget/Read/Index | `test_rt_20_crate_graph.py:119-184` |
| Fault injection | Partially covered; a cycle is injected into a synthetic graph and successful detection is asserted, but a production crash-injection fixture is missing | `test_rt_20_crate_graph.py:162-184`; `nt10.rs:372-388` |
| Cross-tenant | Partially covered; NT-10 has a multi-tenant scan scenario function, but it does not compensate for the other runtime scenarios not being executed | `nt10.rs:227-264` |
| Physical persistence | Partially covered; RT-12/13 have independent tests for Forget/T2 physical state, but NT-10's long-reader WAL, T2 latency, and crash-recovery scenarios could not be executed | `rt_12_online_forget.rs:320-414`; `rt_13_maintenance_reader_contention.rs:155-430`; `nt10.rs:298-388` |
| Cross-process | Partially covered; NT-10 declares a crash-recovery scenario, but lacks a crash-injection harness and interrupted-transaction fixture | `nt10.rs:372-388` |
| Temporal & Epoch | Partially covered; NT-10 includes T1 latency and idempotent retry scenarios, but long-reader WAL/T2 cleanup latency/crash recovery remain unsupported | `nt10.rs:328-388` |

- gaps:
  - **RT-20-G1**
    - Missing boundary: WAL growth and checkpoint behavior while a long-running production reader holds a snapshot.
    - Why the existing evidence is insufficient: `long_read_transaction_wal` explicitly returns unsupported because `SqliteMemoryStorage` does not expose a read transaction/snapshot handle or WAL/checkpoint metrics (`nt10.rs:298-325`).
    - Additional testing required: After the production Storage API provides a controlled read snapshot and WAL/checkpoint metrics, add the `nt10_long_reader_wal_growth` test. Hold that snapshot concurrently, execute T1/T2, and assert WAL growth, checkpoint-busy state, and recovery after the reader releases.
  - **RT-20-G2**
    - Missing boundary: Measurable completion proof for NT-10 T2 physical-cleanup latency.
    - Why the existing evidence is insufficient: `t2_physical_cleanup_latency` explicitly returns unsupported; the current public API does not expose a production physical-cleanup job, completion receipt, or reclamation watermark (`nt10.rs:349-369`). The time taken to delete files during benchmark-fixture teardown cannot substitute for the production T2 SLA.
    - Additional testing required: Provide an observable T2 cleanup job, completion receipt, and reclamation watermark. Add the `nt10_t2_physical_cleanup_latency` test to record latency from committed T1 debt to T2 completion/Canary zero-hit, and assert compliance with the SLA specified by V3.
  - **RT-20-G3**
    - Missing boundary: Crash recovery for a real interrupted transaction.
    - Why the existing evidence is insufficient: `crash_recovery` explicitly returns unsupported because a crash-injection harness and interrupted-transaction recovery fixture are missing; reopening after a normal shutdown does not represent crash recovery (`nt10.rs:372-392`).
    - Additional testing required: Add the `nt10_crash_recovery` integration test, using a controlled subprocess to inject abrupt termination before and after the transaction commit boundary. After restart, check the consistency of D Fence, canonical projection, FTS, cleanup debt, and the recovery report, proving that uncommitted transactions are rolled back and committed transactions are not lost.
  - **RT-20-G4**
    - Missing boundary: Complete CI registration of NT-10 runtime scenarios and aggregation of acceptance results.
    - Why the existing evidence is insufficient: The contract command runs only `test_rt_20_crate_graph.py`, with `coverage_complete=false`, and the eight tests in that file mainly prove crate-graph and graph-algorithm concurrency stability (`rt_contract.json` RT-20 entry; `test_rt_20_crate_graph.py:44-184`). NT-10 benchmark scenarios must be executed separately. In the measured output for this baseline, `long_read_transaction_wal`, `t2_physical_cleanup_latency`, and `crash_recovery` were all `SKIPPED ... unsupported`; these cannot be substituted by pytest PASS or Architecture Gates 20/20.
    - Additional testing required: Establish an independent NT-10 CI job that explicitly runs `cargo bench --offline -p brain-bench --bench nt10 -- --test`; write each scenario's executed/skipped/failed status to a machine-readable report; require every V3-mandatory scenario to be executed, and keep RT-20 incomplete if any scenario is unsupported/skipped.
- registry_status: contract **UNVERIFIED** (the command covers only `test_rt_20_crate_graph.py`, `coverage_complete=false`, and the registered reason explicitly identifies missing concurrent stress coverage; RT-20 entry in `rt_contract.json`); gates **PASSED** (RT-20 entry in `rt_gates.json`). The NT-10 baseline measurements separately show three unsupported scenarios: `nt10/long_read_transaction_wal`, `nt10/t2_physical_cleanup_latency`, and `nt10/crash_recovery`.
- audit_reason: The crate-graph half of RT-20 is not without coverage: pytest checks workspace membership for the 14 layered packages plus brain-bench, crate-directory ownership, layer ordering, reverse edges, acyclicity, and concurrent stress for metadata resolution and graph derivation; the synthetic graph also injects a cycle to verify that the algorithm can detect an anomaly. However, this cannot replace NT-10 production runtime stress. In the measured NT-10 results, three scenarios are unsupported because production APIs are missing; the contract command also runs only the graph pytest and does not execute NT-10. Therefore, this item retains four actionable gaps: long-reader WAL, T2 latency, crash recovery, and integration of runtime scenarios into independent CI with a requirement for complete execution.

## 4. Gap Register

| gap_id | gate | verdict | Missing boundary | umbrella | status | Additional test entry point (suggested test file path) |
|---|---|---|---|---|---|---|
| RT-01-G1 | RT-01 | PARTIAL | End-to-end proof that all seven Ports are bound to the same `ActiveWriteTx` | #1867 | OPEN | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` |
| RT-01-G2 | RT-01 | PARTIAL | Joint fault rollback across all seven Ports | #1867 | OPEN | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` |
| RT-02-G1 | RT-02 | PARTIAL | All production-reachable FTS write entry points are protected by D Authority | #1867 | OPEN | `crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs` |
| RT-02-G2 | RT-02 | PARTIAL | The contract exact selector must execute a nonzero number of tests | #1867 | OPEN | `scripts/ci/test_check_rt_contract.py` |
| RT-06-G1 | RT-06 | PARTIAL | The dedicated PermissionEpoch test must be fully bound to the gate cases | #1872 | OPEN | `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs` |
| RT-07-G1 | RT-07 | PARTIAL | Generation zero must remain unknown | #1869 | OPEN | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` |
| RT-10-G1 | RT-10 | PARTIAL | Non-clean Trust/Taint inputs must be semantically equivalent under all three CachePolicy variants | #1870 | OPEN | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` |
| RT-18-G1 | RT-18 | PARTIAL | Independent assertion for each of the eight parity dimensions and OutputSchema mapping | #1873 | OPEN | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` |
| RT-18-G2 | RT-18 | PARTIAL | Runtime proof of OutputTaintPolicy and EffectParity | #1873 | OPEN | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` |
| RT-20-G1 | RT-20 | PARTIAL | WAL growth and checkpoint behavior under a production long-reader snapshot | #1874 | OPEN | `benchmarks/brain-bench/benches/nt10.rs` |
| RT-20-G2 | RT-20 | PARTIAL | Latency/receipt/watermark for the production T2 cleanup job | #1874 | OPEN | `benchmarks/brain-bench/benches/nt10.rs` |
| RT-20-G3 | RT-20 | PARTIAL | Interrupted-transaction crash recovery | #1874 | OPEN | `benchmarks/brain-bench/benches/nt10.rs` |
| RT-20-G4 | RT-20 | PARTIAL | Independent CI registration of NT-10 scenarios and an unsupported-blocking rule | #1874 | OPEN | `scripts/ci/test_rt_20_crate_graph.py`, `benchmarks/brain-bench/benches/nt10.rs` |

## 5. Registry Status and Differences from Independent Verdicts

This section records separately the execution/coverage status of the contract registry, the live execution-report status of the gates, and the verdicts in this ledger based on source code and measured results. **Registry/execution-report status is not a substitute for a verdict**: contract `PASS` means only that its registered command satisfies the checker's conditions; gates `PASSED` (from live `check_rt_gates.py --run` and its `rt-gates-report.json` output) means only that the registered gate target passed, and does not automatically prove that all V3 coverage requirements are met.

### 5.1 Global Status

| Registry | Measured baseline status | Meaning |
|---|---|---|
| `scripts/ci/rt_contract.json` + `check_rt_contract.py` | **3 PASS / 17 UNVERIFIED** | Only RT-12, RT-13, and RT-19 meet the contract checker's PASS conditions. The remaining 17 entries stay UNVERIFIED due to empty commands, missing paths, incomplete coverage, or unmet selector/expected-marker conditions. |
| `scripts/ci/rt_gates.json` + `check_rt_gates.py` | **20/20 PASSED (backed by the `rt-gates-report.json` artifact, which carries a `commit_sha`)** | The targets recorded by all 20 gates passed; this does not mean contract coverage is complete or that all NT-10 runtime scenarios have been executed; the registry no longer carries `status` / `evidence_run_url` fields |

### 5.2 Per-Item Differences

| RT | contract | gates | Ledger verdict | Reason for difference |
|---|---|---|---|---|
| RT-01 | UNVERIFIED | PASSED | PARTIAL | The gate passes the existing UoW tests, but there is no joint success/failure proof that all seven Ports use the same `ActiveWriteTx`. |
| RT-02 | UNVERIFIED | PASSED | PARTIAL | The contract exact selector does not match the actual function name; the measured result was `running 0 tests`, `1 filtered out`, exit code 0. The gate uses the actual case name, but whether production-reachable raw FTS write entry points can be bypassed remains unresolved. |
| RT-03 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | Dedicated concurrent Forget/Read/Index tests exist in source; the contract's empty command and outdated explanation do not reflect the actual tests. |
| RT-04 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | There are direct tests for private Evidence construction, serde rejection, tampering rejection, and positive validation; the contract has no registered command. |
| RT-05 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | Domain cursor/epoch type isolation and runtime principal/tenant/scope replay rejection already have direct tests. |
| RT-06 | UNVERIFIED (`command=[]`) | PASSED | PARTIAL | The dedicated test independently executes 4/4, but the gate's `planned_test_paths` does not fully bind the four functions in the dedicated file. |
| RT-07 | UNVERIFIED (`command=[]`) | PASSED | PARTIAL | The dedicated test independently executes 8/8, but the zero-generation case declared by the gate has no corresponding test function in source. |
| RT-08 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | There are dedicated tests for Region Stage transitions and User/Assistant history ordering. |
| RT-09 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | Dedicated tests cover Thinking readback, digest invalidation, and lifecycle/body-state combinations. |
| RT-10 | UNVERIFIED (`command=[]`) | PASSED | PARTIAL | Existing tests for the three policies always use clean taint and do not verify differential equivalence for non-clean Trust/Taint. |
| RT-11 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | Whole-ConversationTurn rotation tests exist and include ToolCall/ToolResult integrity assertions; the contract's “not registered” explanation is outdated. |
| RT-12 | PASS | PASSED | PROVEN | Both the contract command and gate pass; dedicated T1/T2 tests additionally verify atomic commit, old-reader behavior, idempotency, and cleanup. |
| RT-13 | PASS | PASSED | PROVEN | The contract command, six gate cases, and dedicated test file correspond. |
| RT-14 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | `rt_14_each_purge_artifact_is_audited_separately` exists; the contract's empty command and “no independent matrix” explanation are outdated. |
| RT-15 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | An end-to-end transport identity test exists; the contract's old explanation does not reflect the dedicated test. |
| RT-16 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | Cross-tenant search/read, spoofing, and no-disclosure tests exist; the contract's old explanation is outdated. |
| RT-17 | UNVERIFIED (`command=[]`) | PASSED | PROVEN | `ContentTrust`, `TaintSet`, and `untrusted_source()` all exist; `unverified_reason` claims that these symbols do not exist, which is an outdated fact. |
| RT-18 | UNVERIFIED (`command=[]`) | PASSED | PARTIAL | The gate covers the tested Phase 1 catalog/schema/authz/return dimensions, but evidence for complete eight-dimension parity, OutputTaintPolicy, and EffectParity remains missing. |
| RT-19 | PASS | PASSED | PROVEN | The contract pytest, crate-layering gate, and source/dependency-graph assertions correspond. |
| RT-20 | UNVERIFIED (`coverage_complete=false`) | PASSED | PARTIAL | The contract command executes only the crate-graph pytest, not the NT-10 benchmark; three NT-10 runtime scenarios measured as unsupported, and the fourth gap is the CI registration/complete-execution closure. |

### 5.3 Registry Corrections That Must Be Preserved

1. **RT-02 zero-test exit code 0**: The exact test name registered in the contract is `rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected`, while the actual function name in source is `rt02_d_fence_advanced_in_same_tx_fails_closed`. When the registered name is used with `--exact`, the output is `running 0 tests`, `1 filtered out`, while the exit code remains 0. The checker must verify the actual number of target tests executed and the test marker; it must not rely only on the exit code.
2. **RT-17 `unverified_reason` is outdated**: `ContentTrust`, `TaintSet`, and `untrusted_source()` are defined at `crates/memory-domain/src/trust.rs:161,196,217`; this UNVERIFIED status reflects stale registry content, not missing symbols.
3. **RT-03, RT-14, RT-18 `command=[]`**: All three RTs have dedicated test files and are registered in `rt_gates.json`, but the contract has no executable command. The contract registrations should be completed; an empty command must not be interpreted as meaning the source code does not exist.
4. **RT-20 command is not equivalent to NT-10**: `test_rt_20_crate_graph.py` covers crate graphs, layering, and concurrent stability of graph algorithms; NT-10's long-reader WAL, T2 cleanup latency, and crash recovery are independent runtime benchmark scenarios. pytest PASS and gate PASSED cannot replace complete NT-10 execution.
5. **gates 20/20 and PARTIAL are not contradictory**: PASSED means the currently registered gate targets were executed successfully; PARTIAL means that explicit gaps remain in the evidence set required by V3. RT-01, RT-02, RT-06, RT-07, RT-10, RT-18, and RT-20 can be reconsidered only after all corresponding gaps have been closed and re-verified.

## 6. Bilingual Synchronization and Subsequent Maintenance

1. The Chinese file `13-engineering-decisions/rt-evidence-ledger.md` and the English file `13-engineering-decisions/rt-evidence-ledger.en.md` must maintain the same evidence baseline SHA, the same RT verdicts, the same gap_id values, the same umbrella issues, and the same contract/gates statuses. Translation may adjust sentence order and terminology, but must not change evidence conclusions or weaken gaps.
2. Whenever either language version is updated, the other version must be updated synchronously and compared item by item:
   - `evidence_commit_sha` and `Last verified` must contain the complete 40-character SHA;
   - verdicts for RT-01 through RT-20 must match;
   - the Gap Register's gap_id values, count, statuses, and additional test entry points must match;
   - umbrella issue mappings must match;
   - per-item contract and gates statuses and reasons for differences must match.
3. The V3 contract `13-engineering-decisions/architecture-freeze-v3-contract.md` is the source of normative requirements; `scripts/ci/rt_contract.json` is the executable registration source for the contract checker; `scripts/ci/rt_gates.json` is the registration source for gate targets (gate status comes solely from a live `check_rt_gates.py --run` and its `rt-gates-report.json` output report). This ledger is an evidence and verdict index. It does not replace the above files and has no authority to modify their normative clauses or gate behavior.
4. This ledger must not change any gate definition through modifications to verdict descriptions, the Gap Register, or bilingual text. To change BR/NT acceptance requirements, contract commands, required paths, coverage_complete, gate targets, or case selectors, the respective authoritative source files must be modified and reviewed through the repository process; the corresponding checkers/gates must then be rerun and the new SHA recorded.
5. Closing any gap requires, together, locatable source tests, actual execution records, proof of nonzero test execution, and mapping to the corresponding BR/NT clauses. Merely adding a test function without including it in the gate/contract, or merely marking registry/report status as PASSED/PASS, is insufficient to close a gap.
6. Any detail in this verification that cannot be supported by source line numbers or execution output must be marked `UNVERIFIED-BY-ME`; it must not be filled in by inference. Subsequent maintainers should reread the corresponding baseline and complete the evidence before updating the status.

## 7. Conclusion

The verdict for this baseline is **13 PROVEN / 7 PARTIAL**. The remaining gaps to close are `RT-01-G1`, `RT-01-G2`, `RT-02-G1`, `RT-02-G2`, `RT-06-G1`, `RT-07-G1`, `RT-10-G1`, `RT-18-G1`, `RT-18-G2`, `RT-20-G1`, `RT-20-G2`, `RT-20-G3`, and `RT-20-G4`.
