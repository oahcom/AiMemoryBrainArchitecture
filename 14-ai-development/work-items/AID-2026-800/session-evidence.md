# AID-2026-800 — Session evidence

Work item: `AID-2026-800`
Repository: `oahcom/AiMemoryBrainArchitecture`
Base branch: `main`
Base commit: `d448fd6f657c70e6748870745848e81989e65983`

implementing_ai_session: 6b0d9138-5a70-83ec-831a-ffcdd6679b6f

## 1. Roles

| Role | Party | Recorded status |
| --- | --- | --- |
| Prompt author (design owner) | ChatGPT session `6b0d9138-5a70-83ec-831a-ffcdd6679b6f` (account `acct5`) | recorded below |
| Mechanical applier / verifier | coordinator session (local Rust toolchain, Windows, PowerShell) | recorded below |
| Independent reviewer | not assigned | NOT_RECORDED |
| Acceptance authority | not assigned | NOT_RECORDED |

## 2. Prompt provenance

The executed prompt is the byte-identical payload that was delivered to the
ChatGPT session. It is snapshotted verbatim at `prompt-v1.md`
(SHA-256 and byte count pinned in `manifest.yaml`). Source of the snapshot:
`chatgpt-session-ops/scripts/prompts/m12-01-benchmarks.md`, copied with CRLF
normalised to LF so the committed blob matches the repository line-ending
policy.

Provenance is `NOT_VERIFIED`: the delivery script recorded the round trip, but
the transport was not independently attested. What is verifiable is that the
file in this directory is exactly what the delivery command read.

## 3. What the design session produced

The session returned a design plus full file bodies for:

- a new `benchmarks/brain-bench` workspace crate (Cargo manifest, library
  entry, one Criterion benchmark target);
- the workspace `members` entry that registers it;
- a minimal new-file admission rule for `benchmarks/<name>/Cargo.toml` in
  `scripts/ci/check_repository_hygiene.py`, plus a `CHECK_VERSION` bump;
- a regression test for that admission rule.

The session also corrected two source facts before writing code: the compiler
entry point is `IngestionStage::run(AcceptedEvent, u64)` (not
`MemoryCompiler::run`), and `memory-domain` exposes canonical encoding but no
public canonical digest function, so no digest benchmark was fabricated.

## 4. Deviations applied by the mechanical applier

Each deviation is a gate fact discovered by running the repository's own
checks, not a redesign:

1. **Dependency placement.** The five path dependencies and `criterion` moved
   from `[dependencies]` to `[dev-dependencies]`. They are used only by
   `benches/core.rs`; as normal dependencies Cargo reported four
   `unused dependency` warnings for the crate.
2. **`let _ = black_box(...)`.** Four benchmark bodies wrapped a `Result` in
   `black_box` as a statement, which raised `unused_must_use`. The result is
   now bound to `_`; the measured work is unchanged.
3. **Test location.** The admission regression tests live in the existing
   `scripts/test_check_repository_hygiene.py`, not in a new
   `scripts/ci/test_check_repository_hygiene_benchmark_manifest.py`. The
   repository's `check_test_reachability.py` gate refuses a new `test_*.py`
   that no workflow runs, and editing `.github/workflows/**` is outside this
   work item's scope. The two tests keep the intended coverage: one flat
   `benchmarks/<name>/Cargo.toml` is admitted, one nested manifest is refused,
   both through the real tree-diff admission path.
4. **Version-string assertions.** Three existing tests asserted the literal
   `CHECK_VERSION` in gate output; they now assert `2026-12-01.1`, the value
   this change sets.

## 5. Local verification (this machine)

Environment: Windows, PowerShell, `rustc`/`cargo` from the installed toolchain,
`CC` pointed at a working WinLibs `gcc` (the previous shell wrapper had no
`cc1.exe`, which broke `libsqlite3-sys`). Every command ran in a clean
worktree of this branch.

| Command | Result |
| --- | --- |
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | exit 0, no warnings |
| `cargo test --workspace --all-targets --no-fail-fast` | exit 0, 59 suites, 855 passed, 0 failed |
| `cargo test --workspace --doc` | exit 0 |
| `cargo bench -p brain-bench --bench core -- --test` | exit 0, all 6 benchmarks reach `Success` |
| `python scripts/test_check_repository_hygiene.py` | 151 tests, 1 failure — see §6 |

## 6. Known non-green item, disclosed

`python scripts/test_check_repository_hygiene.py` reports
`test_review_contract_is_stable_across_two_base_commits` failing on this
machine with `REVIEW_IDENTITY_INVALID` for the synthetic
`AID-2099-999` fixture.

- The same test fails identically on a pristine checkout of the base commit
  `d448fd6f6` with none of this work item's changes applied, so it is not
  caused by this change.
- It is environment-sensitive (the fixture builds synthetic commits and the
  review-identity validator reads commit metadata); the gate runs on
  `ubuntu-latest`.
- It is not repaired here: the fixture is outside this work item's scope, and
  changing a review-identity validator to make a Windows run green would be a
  different change with its own evidence.

Every other test in that file passes, including the two added admission tests.

## 7. Not asserted

- CI status for the pull request: recorded in the pull request, not here.
- Independent review: NOT_RECORDED.
- Owner acceptance: NOT_RECORDED.
- Any performance number, threshold or baseline: this work item adds
  measurement entry points only. No benchmark was run in measurement mode, and
  no result is claimed.

## 8. Pillar A candidate deviation check (2026-12-01, architecture-first window)

Method: fetched the six Pillar A candidate heads by `refs/pull/<n>/head`
(`#2062`, `#2022`, `#1988`, `#2001`, `#2043`, `#1999`), merged all six onto this
branch's head in a scratch worktree, and re-ran the suite there. None of the six
touches `crates/`; every change is documentation, work-item registration or
Python conformance fixtures, so the merge is additive.

Pre-validation in the composed tree (scratch worktree, same toolchain):

| Command | Result |
| --- | --- |
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | exit 0 |
| `cargo test --workspace --all-targets --no-fail-fast` | exit 0 |
| `cargo test --workspace --doc` | exit 0 |
| `python -m unittest tests.conformance.unified_1_2_17.test_unified_1_2_17_wire_fixtures` | 8 tests, OK |

Findings, all non-blocking:

- **D1 — layer, not deviation.** The 1.2.17 candidate baseline governs the
  Unified single-message wire family (`message_type` `oneOf` branches under
  `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`). The
  benchmark's BMCP entry point is the MCP `tools/call` request body through
  `bmcp_server::handle_request_body`, which the candidate documents do not
  constrain: no occurrence of `tools/call` or of the tool name in the merged
  documentation. A 1.2.17 envelope benchmark is therefore a separate addition,
  deferred until the artifact is declared canonical.
- **D2 — scope of the claim.** `#1988` adds CANDIDATE constraints for Final
  Request Evidence and Applied consumption. The benchmark builds `Memory` and
  `MemoryVersion` directly through the store facade, so it measures the domain
  path, not the payload-trust boundary. The benchmark must not be cited as
  evidence for those constraints; nothing in them invalidates its fixtures.
- **D3 — dependency, not deviation.** `#2001` resolves the `AID-2026-517`
  review evidence refs. That same finding is what makes `Repository hygiene
  (hard gate)` red at `d448fd6f6` and therefore on the carrier PR. It is a
  dependency to wait for, not a defect to repair here.
- **D4 — policy text does not bind a harness.** `#2001` also adds the revocation
  handle, epoch high-water and cache/lease rules to the security policy. They
  constrain protected operations, not a benchmark that constructs its own
  SQLite store; no benchmark change follows.

Conclusion: no interface deviation between this work item and the six Pillar A
candidates as they stand. The branch is rebased-ready but intentionally not
pushed while the candidate baselines are unmerged.

### 8.1 Re-validation after `main` advanced

`main` then merged `#1988`, `#2001`, `#2022`, `#2043` and the 1.2.17 dispatch
code (`#2057`). The branch was merged with `origin/main` at `8492044f7` in a
clean merge (`335123075`) and re-measured:

| Command | Result |
| --- | --- |
| `scripts/ci/check_repository_hygiene.py --base 8492044f7 --head 335123075` | exit 0; `review_contract_violation_count=0`; `manifests=286 ... violations=0` |
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | exit 0 |
| `cargo test --workspace --all-targets --no-fail-fast` | exit 0, no failing suite |
| `cargo bench -p brain-bench --bench core -- --test` | exit 0, `bmcp_server/tools_call` reaches `Success` |

The `AID-2026-517` finding that made `Repository hygiene` red on the base
commit is gone from the merged tree, which confirms D3 was a dependency and not
a defect of this branch. `#2062` and `#1999` were still unmerged at the time of
this measurement; the branch stays local until they land.

## 9. Post-merge measurement and acceptance status

### 9.1. Merge record and current verification head

The implementing pull request was squash-merged to `main`:

| Field | Recorded value |
|---|---|
| Pull request | #2021 |
| Merged title | Add Criterion benchmarks and workspace admission |
| Merge method | SQUASH |
| Merge commit | `291db55df80ddaa1540cf76cc91bca6c683773d8` |
| Previous `main` tip (direct parent) | `5a7e9f969ed4a00acac61fa5103e7c83064fb4a3` |
| Pre-merge head | `35bdd114bc` |
| Pre-merge `BMCP conformance suite (hard gate)` | SUCCESS |
| Pre-merge `GOV-DOC-001 structural checks` | SUCCESS |
| Pre-merge `rust-workspace-test` | SUCCESS |

The earlier internal reference to `1a271c6e1ba8e23e55c02186e3825ae315fde7aa` as the previous `main` tip was incorrect; that commit is an ancestor, not the direct parent.

The implementing PR incorporated 11 files, including the benchmark crate, workspace membership, repository-hygiene admission rule and regression tests, work-item documentation and manifest, and the work-item index entry.

The current verification head is `8edfbc79130b486b98bac1d0cfe667eca3209192`. The base used for the current work-item claim check is `b2c9153067716e989f7751f9e62d867025de45c5`.

The squash merge establishes the merge checkpoint only. It does not establish performance validation, independent review, or Owner acceptance.

### 9.2. Post-merge verification results

The coordinating session measured the following commands in its Windows working tree at head `8edfbc79130b486b98bac1d0cfe667eca3209192`.

| Command | Result |
|---|---|
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | exit 0 |
| `cargo test --workspace` | exit 0, 135 suites, 1951 passed, 0 failed, 3 ignored |
| `cargo test --workspace --all-targets --no-fail-fast` | exit 0, 136 suites, 1951 passed, 0 failed, 3 ignored |
| `cargo test --workspace --doc` | exit 0 |
| `cargo bench -p brain-bench --bench core -- --test` | exit 0, six benchmark targets all reach `Success` |
| `python scripts/ci/check_line_endings.py` | exit 0, 3245 files inspected, 0 binary skipped, 0 violations |
| `python scripts/ci/check_work_item_claims.py --base-ref b2c9153067716e989f7751f9e62d867025de45c5 --head-ref 8edfbc79130b486b98bac1d0cfe667eca3209192 --repository oahcom/AiMemoryBrainArchitecture` | exit 0, WORK ITEM ID CLAIM: PASS; claim_refs=267, checked=0, historical=1, violations=0, mode=changed |
| `python scripts/ci/check_manifest_parse.py` | exit 0, 364 manifests found, 364 parsed, 0 failed |

The work-item claim check also reported:

`NOTE: HISTORICAL_CLAIM 1 merged claim(s) accepted as evidence`

The Criterion command was executed only with `--test`. All six benchmark targets reached `Success`, establishing test-mode execution only. No performance measurement was performed.

These results record the measured formatting, lint, test, doctest, benchmark smoke-test, line-ending, work-item claim and manifest parsing outcomes. They do not establish a performance result or comparative performance conclusion.

### 9.3. Non-green schema and repository-hygiene results; historical review-node finding

Two current checks returned nonzero exit codes. Both findings concern other work items and are recorded without being repaired or attributed to AID-2026-800.

#### Manifest schema check

The following command returned exit 1:

`python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json`

Measured output:

- `new_manifest_noncompliance: 0 across 0 manifests`
- `regressions: 1`

The sole regression was:

`14-ai-development/work-items/AID-2026-044/manifest.yaml: documentation[2].path not in git tree: crates/bmcp-server/tests/protocol_parity.rs`

This is an unrelated pre-existing/other-work-item documentation-path finding. It is recorded but not repaired by AID-2026-800.

#### Repository-hygiene check

The following comparison returned exit 1:

`python scripts/ci/check_repository_hygiene.py --base <origin/main~1> --head <origin/main>`

The reported violation was:

`::error::index membership violation: directory present, no index entry: 14-ai-development/work-items/AID-2026-979`

The checker also reported:

`Work-item index membership version=2026-12-01.1 directories=374 linked=373`

This is an unrelated other-work-item index-membership finding. It is recorded but not repaired by AID-2026-800. The result is non-green and must not be represented as a passing repository-hygiene check.

#### Historical REVIEW_NODE_MISSING finding

The earlier post-merge evidence recorded a separate repository-hygiene result for base `5a7e9f969ed4a00acac61fa5103e7c83064fb4a3` and head `291db55df80ddaa1540cf76cc91bca6c683773d8`.

That historical result returned exit 1 with `REVIEW_NODE_MISSING` findings concerning pre-existing work items in the range `AID-2026-813` through `AID-2026-821`.

The coordinating run observed six findings, covering `AID-2026-813` through `AID-2026-817`. An independent run of the same base/head pair observed eight findings, with affected items within `AID-2026-813` through `AID-2026-821`. The count varied between those two runs: 6 versus 8.

This defect was subsequently eliminated upstream by PR #2178. The `REVIEW_NODE_MISSING` class of violation is not reproduced in the current base/head interval. This work item did not repair that defect and must not claim credit for its elimination.

The current non-green repository-hygiene result concerns the separate `AID-2026-979` index-membership violation, not the historical `REVIEW_NODE_MISSING` finding.

### 9.4. Remaining checkpoints and NOT_RECORDED evidence

The following remain NOT_RECORDED:

| Checkpoint or claim | Evidence status |
|---|---|
| Independent exact-head review of the merged implementation | NOT_RECORDED |
| Reviewer identity and review disposition | NOT_RECORDED |
| Owner acceptance by an assigned acceptance authority | NOT_RECORDED |
| Performance measurement | NOT_RECORDED |
| Performance baseline, threshold, comparison, or performance conclusion | NOT_RECORDED |

The manifest review status remains `PENDING`. The reviewer identity remains `NOT_ASSIGNED`; no review evidence references or reviewed commit SHAs are asserted.

The acceptance authority remains `NOT_ASSIGNED`. No Owner acceptance decision is asserted.

The six Criterion benchmark targets have only been exercised in `--test` mode. No performance measurement has been performed, and no performance claim can be derived from the smoke run.

The implementation remains recorded as `IMPLEMENTED`, and the work-item status remains `MERGED`. The current verification results, including the non-green findings belonging to other work items, do not change the outstanding review and acceptance checkpoints.

**MERGED != ACCEPTED.** Merge, verification, independent review, Owner acceptance, and closeout remain distinct checkpoints. Missing evidence remains NOT_RECORDED.
