# AID-2026-796 — Session evidence

Work item: `AID-2026-796`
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
