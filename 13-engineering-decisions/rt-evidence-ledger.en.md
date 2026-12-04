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

## 1. Scope of this ledger

This file records **observed evidence only**. It changes no gate definition and does not replace the V3 contract text.
The normative basis remains §4 of `13-engineering-decisions/architecture-freeze-v3-contract.md` and the `#2180`–`#2186` clauses.

There are four verdicts, and each must be traceable to a command actually run or static evidence quoted here:

| Verdict | Meaning |
|---|---|
| `PROVEN` | A test exists, was actually run, its output is quoted, and it covers every sub-requirement of the V3 text |
| `PARTIAL` | Some requirements have evidence, the rest do not, and each gap is listed |
| `NO-TEST-EXISTS` | No test covers the gate at all |
| `PENDING` | A test exists but was not run / cannot be run (reason given) |

### 1.1 Freshness rules (anti-rot)

The ledger is a snapshot, not a standing fact. These three rules are what make it decidable as stale when nobody is watching.

1. **Every `Last verified` must be a concrete commit sha.** `main`, `HEAD`, a date or "recently" are not accepted.
2. **Any PR touching `crates/memory-*`, `crates/brain-cli` or `scripts/ci/rt_*` whose implementation is referenced by a row
   must refresh that row in the same PR** (evidence + `Last verified`). Not refreshing it means the ledger is stale, and review
   rejects it there and then instead of waiting for the next sync.
3. **Staleness rule**: a row is stale once the number of commits touching the referenced paths since its `Last verified` sha
   reaches N (recommended N=10), even if nobody touched the exact symbol it cites. N and the path set live in the check below
   and change with this rule.

**Check A — one command listing every possibly-stale row** (set `N` to the threshold):

```powershell
$anchor = (Select-String -Path 13-engineering-decisions/rt-evidence-ledger.md -Pattern 'Last verified.*`([0-9a-f]{7,40})`' -AllMatches |
           ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)[0]
$n = (git rev-list --count "$anchor..origin/main" -- crates/memory-* crates/brain-cli scripts/ci/rt_* scripts/ci/check_rt_gates.py)
"anchor=$anchor  commits_since=$n  threshold=10  stale=$($n -ge 10)"
```

**Check B — a script skeleton CI can call** (place it in `scripts/ci/` and wire it into a workflow; this file does not create it):

```python
# scripts/ci/check_rt_ledger_freshness.py  (skeleton)
import re, subprocess, sys, pathlib

LEDGER = pathlib.Path("13-engineering-decisions/rt-evidence-ledger.md")
PATHS = ["crates/memory-domain", "crates/memory-context", "crates/memory-runtime",
         "crates/memory-storage-sqlite", "crates/memory-event-store-sqlite",
         "crates/memory-compiler", "crates/brain-cli", "crates/bmcp-protocol",
         "crates/bmcp-server", "scripts/ci/rt_gates.json", "scripts/ci/rt_contract.json"]
THRESHOLD = 10

text = LEDGER.read_text(encoding="utf-8")
shas = sorted(set(re.findall(r"Last verified.*?`([0-9a-f]{7,40})`", text)))
bad = [s for s in shas if int(subprocess.check_output(
    ["git", "rev-list", "--count", f"{s}..origin/main", "--", *PATHS], text=True).strip()) >= THRESHOLD]
for s in bad:
    print(f"::error::RT ledger anchor {s} is behind >= {THRESHOLD} commits touching referenced paths")
sys.exit(1 if bad else 0)
```

Both checks read only git history and the ledger body; they change no implementation and report *which row to refresh*, not whether a gate passed.

**The machine ledger status has been updated.** At the earlier evidence baseline `d35d47bf53784a91292239d6aa83e6f5c42f10f6`, all `RT-01`–`RT-20` entries in `scripts/ci/rt_gates.json` were `Pending`; the historical output of `python scripts/ci/check_rt_gates.py` (exit code 4) was:

```
RT SUMMARY: passed=0 failed=0 not_runnable=5 path_missing=15
RT gate evaluation: NOT READY (path_missing=15 not_runnable=5); no RT gate has a recorded passing run.
```

On the current baseline `f913cd67c75c5f8b811ac41867babe23a85771ee`, re-verification shows that `RT-01` and `RT-02` are now `Passed`, while the remaining 18 gates are still `Pending`. The current output of `python -X utf8 scripts/ci/check_rt_gates.py` (exit code 4) is:

```
RT SUMMARY: passed=0 failed=0 not_runnable=12 path_missing=8 registered_pending=8
RT gate evaluation: NOT READY (passed=0 failed=0 not_runnable=12 path_missing=8 registered_pending=8); a gate counts as PASSED only after a recorded run exited 0, and a registration never counts as one.
```

This file does not modify that JSON. A machine-ledger `Passed` status is not equivalent to this document's architectural-evidence classification of `PROVEN`. **Only `RT-07` and `RT-15` are classified as `PROVEN`, and both include real test output.**

## 2. Evidence environment

### 2.1 This sync (current facts, baseline `d35d47bf`)

- Baseline: `origin/main` = `d35d47bf53784a91292239d6aa83e6f5c42f10f6` (2026-12-03 14:20:06 +0800, `ci(gates): wire the work-item ID availability preflight into the registry job (#2479)`)
- Worktree: `%TEMP%\opencode\ledsync`, a dedicated worktree of `origin/main`; `crates/`, the V3 contract text and `scripts/ci/` checkers were not modified
- Toolchain: `cargo 1.100.0`, `gcc 16.2.0 (MinGW-W64 x86_64-ucrt-posix-seh)`, `CC=gcc`
- Only the targeted cases the ledger directly cites were re-run, plus those touched by `#2431` (RT-02 configuration) and `#2474` (RT-01 write-path consolidation). Full crate suites were **not** re-run (disk headroom, see the note below).

```
cargo test -p brain-cli nt05_                                -> 4 passed  (nt05_config_overrides_merge_by_priority / nt05_zero_budget_is_rejected /
                                                                             nt05_invalid_external_config_fails_closed / nt05_embedded_defaults_are_available)
cargo test -p brain-cli bounded_lexical                       -> 3 passed
cargo test -p memory-storage-sqlite --test rt02_single_uow_fence -> 1 passed (rt02_d_fence_advanced_in_same_tx_fails_closed)
cargo test -p memory-storage-sqlite --test uow_atomicity      -> 6 passed
cargo test -p memory-storage-sqlite --test forget_t1_t2       -> 7 passed
cargo test -p memory-runtime --test rt_07_watermark_conversion   -> 6 passed
cargo test -p memory-runtime --test rt_05_replay_rejection       -> 5 passed
cargo test -p memory-domain --test rt_05_cursor_epoch_isolation  -> 6 passed
cargo test -p bmcp-server --test rt_15_transport_identity        -> 2 passed
cargo test -p bmcp-protocol --test rt_17_untrusted_taint_propagation -> 5 passed
python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py -q -> 8 passed in 0.73s
python -X utf8 -m pytest scripts/ci/test_rt_20_crate_graph.py -q     -> 5 passed in 0.18s
```

Static evidence at the same baseline:

```
git grep -o "transaction_with_behavior" HEAD -- crates/ | wc -l   -> 14
git grep -c "transaction_with_behavior" HEAD -- crates/           -> 7 files; memory-storage-sqlite/src/lib.rs = 4
git grep -o "begin_nested" HEAD -- crates/ | wc -l                -> 0
git grep -c "search_fts5" HEAD -- crates/brain-cli/               -> 0 (no match)
git grep -n "DEFAULT_RECALL_MAX" HEAD -- crates/                  -> only 4 provenance comments in recall-limits.defaults.conf
python -X utf8 -c "…rt_gates.json…"                               -> [historical snapshot at d35d47bf53784a91292239d6aa83e6f5c42f10f6] every gate status == Pending
python -X utf8 -c "…rt_gates.json…"                               -> [current snapshot at f913cd67c75c5f8b811ac41867babe23a85771ee] RT-01=Passed, RT-02=Passed, RT-03..RT-20=Pending
```

**Why the full suites were not re-run**: free space on the evidence machine dropped to 5 GB and
`cargo test -p memory-storage-sqlite` failed with `os error 112` (disk full). After clearing this lane's own `target/`
and switching to a shared `CARGO_TARGET_DIR`, only the targeted cases were run. This file therefore **publishes no
crate-level totals for the current baseline**, so an old total can never masquerade as a new fact.

### 2.2 First survey (historical, baseline `bb8a3b04`, superseded by §2.1)

These numbers reflect the state when `#2455` merged. **They must not be cited as current facts**; they are kept only to
document what this sync changed:

- Baseline: `origin/main` = `bb8a3b048203e3dcd8f42738b4916204f027760e` (2026-12-03 11:40:40 +0800, `test(brain-cli): pin --recall-partition refusal and zero-candidate return (#2419)`)
- Commands and output (all `exit=0`):

```
cargo test -p memory-event-store-sqlite  -> 9 suites  passed=74   failed=0 ignored=2
cargo test -p brain-cli                  -> 21 suites passed=90   failed=0 ignored=0
cargo test -p memory-storage-sqlite      -> 24 suites passed=217  failed=0 ignored=0
cargo test -p memory-compiler            -> 2 suites  passed=139  failed=0 ignored=0
cargo test -p memory-runtime             -> 7 suites  passed=132  failed=0 ignored=0
cargo test -p bmcp-server                -> 8 suites  passed=102  failed=0 ignored=1
cargo test -p bmcp-protocol              -> 17 suites passed=243  failed=0 ignored=0
cargo test -p memory-domain              -> 6 suites  passed=218  failed=0 ignored=0
python -m pytest scripts/ci/test_rt_19_crate_layering.py -q  -> 8 passed in 0.50s
python -m pytest scripts/ci/test_rt_20_crate_graph.py -q     -> 5 passed in 0.14s
```

1215 tests passed, 0 failed, 3 explicitly `ignored` (SC-16, SC-17 and one in bmcp-server, all with reasons).

**Defect `#2455` fixed at the time**: on `origin/main`,
`python -m pytest scripts/ci/test_rt_19_crate_layering.py` was **red**
(`registered edges no longer exist: [('memory-compiler','rusqlite')]`) because `#2410` had already removed `rusqlite`
from `memory-compiler/Cargo.toml` while `scripts/ci/rt19_pending_removal.json` still registered that edge. `#2455`
dropped the stale baseline entry and the test went back to 8 passed. The test was already referenced by a workflow when the ledger entry for `#2455` was written; it was not absent from CI integration. The step named `Run RT-19 and RT-20 graph tests` in `.github/workflows/arch-gates.yml` had already been added in `#2342` (commit `774653cdcf`, 2026-12-02 23:06:39 +0800, `test(ci): make RT-19 and RT-20 (graph half) genuinely evaluable (AID-2026-803)`). It passes the PR base SHA, merge-group base SHA, or `github.event.before` through the `RT19_BASE_SHA` environment variable. The step runs:

- `python3 -m unittest discover -s scripts/ci -p "test_rt_19_*.py" -v`
- `python3 -m unittest discover -s scripts/ci -p "test_rt_20_*.py" -v`

Therefore, the original statement that no workflow referenced this test was already incorrect when written. This document makes no conclusion about why the red light on `main` before `#2455` was not surfaced by CI; the available measured evidence does not establish the cause.

## 3. Gate-by-gate verdicts

### RT-01 — `D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof`

**Status**: `PARTIAL`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| D Fence + Storage Projection in the same UoW | `crates/memory-storage-sqlite/tests/uow_atomicity.rs` `uow_atomicity_rolls_back_fence_and_index_together` ran ok | Met (single test) |
| 7 Ports in single UoW | `planned_test_path` in `scripts/ci/rt_gates.json` is `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`; the file still does not exist (`PATH_MISSING`). `#2474` added `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs` `rt02_d_fence_advanced_in_same_tx_fails_closed` (1 passed), proving an FTS write runs inside the caller's single `ActiveWriteTx` and is gated by `DAuthorityPort` | Partial (one FTS write path, not all seven Ports) |
| `no 2nd conn` | No test asserts connection count | `NO-EVIDENCE` |
| `nested tx` | `git grep -o "begin_nested" HEAD -- crates/` → 0 hits | Partial (API surface closed, no "does not nest" assertion) |
| `no … commit independently` | `git grep -o "transaction_with_behavior" HEAD -- crates/` → **14** occurrences / 7 files (`memory-event-store-sqlite/src/{admission_ledger.rs 1, authoritative_fence.rs 3, payload.rs 1}`, `memory-storage-sqlite/src/{authoritative_fence.rs 1, conflict_store.rs 3, context_version_store.rs 1, lib.rs 4}`); `memory-event-store-sqlite/src/lib.rs` is now zero | Not met (production code still opens 14 of its own `BEGIN IMMEDIATE`) |
| `full rollback proof` | The same test only covers fence+index; no full-table rollback case | Partial |
| Lock-timeout / Busy-retry | `uow_begin_retries_and_succeeds_after_lock_release`, `uow_begin_returns_lock_busy_after_retry_exhaustion`, `uow_begin_does_not_retry_non_busy_sqlite_errors` ran ok | Met (UoW layer) |
| WAL initialization / Migration write-lock | No test file or assertion | `NO-EVIDENCE` |

**Gap**: the seven-Ports-single-UoW case still does not exist (`rt_01_single_uow.rs` is missing); `#2474` brought only the FTS write path into the caller's transaction; production code still opens 14 transactions of its own (`memory-storage-sqlite/src/lib.rs` alone has 4), and no test asserts "does not nest / does not commit independently / does not open a second connection"; WAL init and migration write-lock are unverified. Count history: 28 (before `bb8a3b04`) → 19 (`bb8a3b04`) → **14 (`d35d47bf`)**.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-02 — `FTS writes gated by current D Authority; no local projection self-decision`

**Status**: `PARTIAL`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| FTS writes gated by current D Authority | `uow_fts_write_path_requires_active_write_tx` ran ok; `rt02_stale_when_cursor_advances_without_generation_change` ran ok | Met (write path + stale check) |
| no local projection self-decision | `git grep -c "search_fts5" origin/main -- crates/brain-cli/` → 0; `git grep -c "fts5" origin/main -- crates/brain-cli/src/` → 0 | Met (static, 0 hits) |
| ALL production search paths MUST use Lexical Fallback (§5.3.5) | Same 0 hits; `crates/memory-storage-sqlite/tests/forget_t1_t2.rs` `default_retrieval_is_the_bounded_fail_closed_lexical_fallback` ran ok | Met |
| FTS5 must never participate in admission decisions | 0 static hits; no assertion | Partial |
| Bounded: max scan bytes / versions / tokens / candidates / execution time | `#2431` made it configuration-driven: `crates/brain-cli/src/main.rs:56` `const NT05_DEFAULTS: &str = include_str!("../recall-limits.defaults.conf");`; `load_recall_configuration` (`main.rs:1629`) merges **CLI > env > file > embedded**; env keys `BRAIN_RECALL_MAX_SCAN_BYTES`/`_VERSIONS`/`_TOKENS`/`_CANDIDATES`/`BRAIN_RECALL_TIMEOUT_MS` (`main.rs:1571-1576`); defaults file `crates/brain-cli/recall-limits.defaults.conf` (`max_scan_bytes=8388608`, `max_versions=10000`, `max_tokens=32`, `max_candidates=256`, `timeout_ms=100`); `nt05_config_overrides_merge_by_priority` / `nt05_zero_budget_is_rejected` / `nt05_invalid_external_config_fails_closed` / `nt05_embedded_defaults_are_available` ran ok (4 passed), zero new dependencies | Partial: **configuration is done, the five values are still not empirically calibrated** (the `.conf` says `Calibration status: [待实测校准]` and "values are migrated from origin/main c98d1d9c63 … historical engineering starting points, not measured production capacity limits") |
| Deterministic truncation when a budget trips | `bounded_lexical_scan_truncates_on_max_versions`, `bounded_lexical_truncation_reaches_the_gate_as_an_index_gap`, `bounded_lexical_order_is_deterministic` ran ok (3 passed) | Partial: only `max_versions` is exercised; `max_scan_bytes` / `max_tokens` / `max_candidates` / `timeout` have no dedicated truncation case |
| Re-verify the authority snapshot before returning | `legacy_version_forget_is_detected_by_cli_authority_snapshot_and_revalidation` ran ok | Met |

**Gap**: configuration is done (CLI > env > file > embedded, zero new dependencies) and the five budgets are no longer hard-coded; but **the five values are still not empirically calibrated** — the numbers in `.conf` are historical starting points migrated from `c98d1d9c63`, the file itself says `[待实测校准]` and is not a measured capacity limit; only `max_versions` has a truncation case; "FTS5 must never participate in admission decisions" still has only 0 static hits.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-03 — `Concurrent Forget/Read/Index fails closed with zero split-brain`

**Status**: `PARTIAL`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| Concurrent Forget + Read | `crates/memory-storage-sqlite/tests/context_version_persistence.rs` `concurrent_forget_fence_and_read_snapshot_stay_consistent` ran ok | Partial (two parties, not three) |
| Concurrent Index | No case involving Index | `NO-EVIDENCE` |
| fails closed | No assertion that a concurrent conflict must fail closed | `NO-EVIDENCE` |
| zero split-brain | No split-brain assertion | `NO-EVIDENCE` |

**Gap**: only a two-party Forget/Read consistency case; no three-way Forget/Read/Index case, no fail-closed assertion, no split-brain assertion.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-04 — `Evidence structs reject `serde` deserialization & unchecked construction`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| reject `serde` deserialization | `git grep -l "AuthorizationEvidence\|ForgetFenceEvidence\|CommitEvidence" origin/main -- crates/*/tests/` → NONE; `Deserialize` in `crates/bmcp-protocol/tests/` → NONE | `NO-EVIDENCE` |
| reject unchecked construction | No rejection case for `new_unchecked` / `From<u64>` | `NO-EVIDENCE` |
| Planned test file | `crates/bmcp-protocol/tests/rt_04_evidence_construction.rs` does not exist (`PATH_MISSING`) | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist and no test directory references the three Evidence types; this gate has no coverage at all.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-05 — `Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected`

**Status**: `PARTIAL`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| Four cursor/epoch domains isolated | `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs`, all 6 ran ok: `four_domains_are_pairwise_incomparable_unaddable_and_unconvertible`, `no_cursor_or_epoch_is_default_constructible`, `no_cross_domain_max_or_min_synthesis`, `same_domain_operations_remain_available`, `index_generation_is_not_a_canonical_commit_cursor`, `harness_rejects_a_broken_snippet_and_accepts_a_valid_one` | Met |
| cross-principal replay rejected | No principal-dimension case in that file | `NO-EVIDENCE` |
| cross-tenant replay rejected | No tenant-dimension case | `NO-EVIDENCE` |
| cross-scope replay rejected | No scope-dimension case | `NO-EVIDENCE` |

**Gap**: domain non-interchangeability is pinned by a compile-time harness; "cross-principal/tenant/scope replay must be rejected" has no case at all.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-06 — `PermissionEpoch advance invalidates stale Evidence`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| PermissionEpoch advance invalidates stale Evidence | `git grep -l "PermissionEpoch" origin/main -- crates/bmcp-protocol/tests/` → NONE; planned file `crates/bmcp-protocol/tests/rt_06_permission_epoch_invalidation.rs` does not exist | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist and the `bmcp-protocol` test directory never references `PermissionEpoch`; no coverage.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-07 — `IndexWatermark -> DerivedIndexWatermark` single auditable conversion preserving gaps/unknowns

**Status**: `PROVEN`

Run: `cargo test -p memory-runtime --test rt_07_watermark_conversion` → `6 passed; 0 failed; 0 ignored; exit=0`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| `IndexWatermark -> DerivedIndexWatermark` | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` `conversion_is_pure_and_deterministic` ran ok (asserts partition_id / applied_through / fence / epoch / generation are carried verbatim) | Met |
| single conversion | `exactly_one_conversion_exists_in_the_workspace` ran ok: scans `crates/**/*.rs` and asserts `impl From<IndexWatermark> for DerivedIndexWatermark` exists only in `memory-runtime/src/verified_read.rs` | Met |
| auditable | `conversion_is_pure_and_deterministic` ran ok (same input converts to an equal value twice) | Met (auditability = pure function + single definition; not a persisted audit log) |
| preserving gaps | `a_reported_gap_is_carried_over_untouched` ran ok (`has_gap` preserved; a gapped partition must have no verified generation) | Met |
| preserving unknowns | `an_unreported_fence_leaves_the_generation_unknown`, `a_zero_generation_stays_unknown_instead_of_becoming_generation_zero`, `an_imbalanced_partition_is_not_silently_max_merged` all ran ok (unknown is never materialised as generation 0, never a max() of two cursors) | Met |

**Gap**: no functional gap. Limitation: this verdict covers "pure function + single conversion definition + gap/unknown fidelity" only, not a persisted audit-log form.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-08 — `Multi-turn User/Assistant history ordering intact across Region Stage changes`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| Multi-turn ordering intact | The 8 files in `crates/memory-context/tests/` (budget_vector, content_hash_integrity, delivery_attempt_ledger, delivery_determinism, delivery_lifecycle, marginal_coverage_selection, observability, sufficiency_report) have no ordering case; planned `rt_08_history_ordering.rs` does not exist | `NO-EVIDENCE` |
| across Region Stage changes | `git grep -l "RegionStage\|Stage0Full\|Stage3Offloaded" origin/main -- crates/*/tests/` → NONE | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist; the test directories never reference the Region Stage enum.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-09 — `Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| Thinking Read-Back isolated | `git grep -l "thinking" origin/main -- crates/memory-context/tests/` → NONE; planned `rt_09_thinking_readback_isolation.rs` does not exist | `NO-EVIDENCE` |
| digest invalidation sound | `git grep -l "RegionDigest" origin/main -- crates/*/tests/` → NONE | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist; `thinking` and `RegionDigest` are never referenced in test directories.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-10 — `High-Cache` / `Balanced` / `Low-Cache` satisfy 5 semantic-equivalence invariants

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| The 5 semantic-equivalence invariants across three Cache Policies | `git grep -l "CachePolicy\|CacheBreakpoint" origin/main -- crates/*/tests/` → NONE; planned `rt_10_cache_policy_equivalence.rs` does not exist | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist; the CachePolicy type is never referenced in test directories and none of the 5 invariants has an assertion.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-11 — `High-Cache` tail rotation rotates whole `ConversationTurn`s preserving `ToolCall`/`ToolResult`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| tail rotation works in whole `ConversationTurn` units | `git grep -l "ConversationTurn" origin/main -- crates/*/tests/` → NONE; planned `rt_11_conversation_turn_rotation.rs` does not exist | `NO-EVIDENCE` |
| `ToolCall`/`ToolResult` pairing preserved | No case | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist; `ConversationTurn` is never referenced in test directories.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-12 — `T1 online Forget completes without waiting for `VACUUM` or global connection close`

**Status**: `PARTIAL`

Run: `cargo test -p memory-storage-sqlite --test forget_t1_t2` → `7 passed; 0 failed; exit=0`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| T1 completes online | `t1_fences_projects_and_enqueues_without_reclaiming` ran ok (`read_current` already returns `None` after T1) | Met |
| Does not wait for `VACUUM` / no physical reclaim | Same case ran ok: the canary bytes are still on disk after T1 (`after > 0`) and cleanup is only enqueued as `pending` | Met |
| Does not wait for global connection close | Same case returns while the connection is still open; no concurrent long-reader case asserts this explicitly | Partial |
| T1 latency | `t1_median_latency_is_millisecond_scale` ran ok | Met |
| T1 derives from D Authority, not legacy max+1 | `t1_uses_d_authority_values_not_legacy_max_plus_one`, `t1_without_d_authority_singleton_fails_closed_and_writes_nothing` ran ok | Met |

**Gap**: "does not wait for global connection close" is only implied by returning on an open connection; there is no explicit concurrent long-reader assertion.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-13 — `T2 maintenance retries cleanly when blocked by long-running readers`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| blocked by a long-running reader | `git grep -l "retry" origin/main -- crates/memory-storage-sqlite/tests/` hits only `uow_atomicity.rs` (UoW busy-retry, not T2 maintenance) | `NO-EVIDENCE` |
| T2 retries cleanly | Planned `rt_13_maintenance_reader_contention.rs` does not exist | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist; existing retry cases cover only `BEGIN IMMEDIATE` lock contention in the UoW, not a T2 maintenance task blocked by a long reader.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-14 — `WAL / SHM / Journal / Backup purge state independently auditable`

**Status**: `PARTIAL`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| WAL / SHM reclaim | `t2_reclaims_canary_across_db_wal_and_shm` ran ok (`forget_t1_t2.rs`) | Partial (DB+WAL+SHM only) |
| Journal reclaim | No Journal-specific assertion | `NO-EVIDENCE` |
| Backup reclaim | No Backup-specific assertion | `NO-EVIDENCE` |
| Each state independently auditable | `git grep -l "PurgeState\|purge_state" origin/main -- crates/*/tests/` → NONE; planned `rt_14_purge_state_audit.rs` does not exist | `NO-EVIDENCE` |

**Gap**: only a DB/WAL/SHM canary-reclaim case; Journal and Backup are uncovered, and no independently auditable purge-state assertion exists.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-15 — `BMCP rejects/ignores untrusted `params.principal_id`; uses `TransportContext` identity`

**Status**: `PROVEN`

Run: `cargo test -p bmcp-server --test rt_15_transport_identity` → `2 passed; 0 failed; exit=0`
(also `cargo test -p bmcp-server --test tool_dispatch principal_id` → `1 passed`)

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| rejects/ignores untrusted `params.principal_id` | `rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params` ran ok: the request carries `params.principal_id:"attacker-principal"` and `params.tenant_id:"attacker-tenant"`, yet the injected memory port receives `transport-principal` / `transport-tenant` | Met |
| uses `TransportContext` identity | Same case ran ok: identity comes from the `AuthenticatedTransportIdentity` returned by `TransportAuthenticator::authenticate(credential)` (out-of-band transport identity), not from JSON-RPC params | Met (implementation names it `AuthenticatedTransportIdentity`) |
| an invalid transport credential must fail closed | `rt_15_invalid_transport_credential_never_reaches_memory_port` ran ok: `error == "Unauthenticated"` and the memory port is never invoked | Met |

**Gap**: no functional gap. Limitation: V3 spells the types `TransportContext` / `CallerAuthenticator` / `AuthenticatedCaller`, while the implementation uses `TransportAuthenticator` / `AuthenticatedTransportIdentity`; this verdict is by semantics.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-16 — `Unauthorized principal blocked from cross-tenant search/read (fail-closed)`

**Status**: `NO-TEST-EXISTS`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| cross-tenant search/read blocked | `git grep -l "cross_tenant\|cross-tenant" origin/main -- crates/bmcp-server/tests/` → NONE; `-- crates/bmcp-server/src/` → NONE | `NO-EVIDENCE` |
| fail-closed | Planned `rt_16_cross_tenant_authorization.rs` does not exist | `NO-EVIDENCE` |

**Gap**: the planned test file does not exist and neither src nor tests in `bmcp-server` mention cross-tenant; no coverage.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-17 — `Untrusted` Taint persists across Search, Read, Compression, Projection

**Status**: `PARTIAL`

Run: `cargo test -p bmcp-protocol --test rt_17_untrusted_taint_propagation` → `5 passed; 0 failed; exit=0`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| Taint fidelity at the protocol envelope | 5 cases ran ok: `rt17_protocol_envelope_preserves_direct_untrusted_taint`, `..._preserves_derived_taint`, `..._preserves_both_taint_bits`, `..._does_not_accept_duplicate_taint_keys`, `..._rejects_trailing_data_after_taint_payload` | Met (envelope layer) |
| persists across Search | No Search-stage taint case | `NO-EVIDENCE` |
| persists across Read | No Read-stage taint case | `NO-EVIDENCE` |
| persists across Compression | `git grep -l "TaintSet" origin/main -- crates/*/tests/` → NONE; `memory-context/tests/` has no taint case | `NO-EVIDENCE` |
| persists across Projection | Same | `NO-EVIDENCE` |

**Gap**: only protocol-envelope encode/decode fidelity is covered; the propagation chain through Search, Read, Compression and Projection has no case.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-18 — `BMCP `Schema<->Dispatch<->Authz`, `OutputSchema<->Return`, and unknown-tool deny CI parity`

**Status**: `PARTIAL`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| `Schema<->Dispatch` parity | `crates/bmcp-protocol/tests/dispatch_unified_1_2_17.rs`, `message_type_inventory_parity.rs`, `unified_1_2_17_schema_drift.rs` exist and passed with the crate run | Partial (parity tests exist; whether they cover Schema↔Dispatch was not itemised) |
| `Dispatch<->Authz` parity | No Authz-side parity case | `NO-EVIDENCE` |
| `OutputSchema<->Return` parity | No dedicated case | `NO-EVIDENCE` |
| unknown-tool deny CI parity | `git grep -l "unknown_tool\|unknown.tool" origin/main -- crates/*/tests/` → NONE; planned `rt_18_catalog_parity.rs` does not exist | `NO-EVIDENCE` |

**Gap**: schema-drift / inventory parity tests exist, but `Dispatch<->Authz`, `OutputSchema<->Return` and unknown-tool deny have no cases, and the planned test file does not exist.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-19 — `memory-compiler` removes `rusqlite` & `default = ["sqlite"]`

**Status**: `PARTIAL`

Historical test run: `python -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → `8 passed in 0.27s`; the original record does not identify the individual commit SHA for this run, so it is not treated as the current-baseline result.

Current-baseline run at `f913cd67c75c5f8b811ac41867babe23a85771ee`: `python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → `8 passed in 0.50s`, exit 0.

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| removes `default = ["sqlite"]` | `crates/memory-compiler/Cargo.toml`: `[features] default = []` | Met |
| removes `rusqlite` | `crates/memory-compiler/Cargo.toml` no longer has `rusqlite` (`#2410` landed); `git grep -n "rusqlite" -- crates/memory-compiler/` only hits the historical log `VERIFICATION.txt` | Met |
| removes `memory-event-store-sqlite` | The same file still has `memory-event-store-sqlite = { path = "...", optional = true }`; the `sqlite` feature lists `dep:memory-event-store-sqlite` | Not met |
| Moves the eight `AdmissionStore` DDL to `memory-event-store-sqlite` | `CREATE TABLE` in `crates/memory-compiler/src/admission.rs` → 0 hits; the 8 admission tables live in `memory-event-store-sqlite/src/` | Met |
| retaining `final_publication_gate` through Ports | `AdmissionLedgerPort` / `AdmissionTx` in `crates/memory-event-store/src/admission.rs`; implemented by `memory-event-store-sqlite/src/admission_ledger.rs` | Met |
| Does the gate test prove "removed" | `#2455` already dropped the stale `memory-compiler -> rusqlite` entry; another earlier record of `python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → `8 passed in 0.73s` exists (the original record does not identify its own commit sha, so it is not treated as the current-baseline result); on the current baseline `f913cd67c75c5f8b811ac41867babe23a85771ee` the same command gives `8 passed in 0.50s`, exit 0; the only remaining baseline edge is `memory-compiler -> memory-event-store-sqlite` | Partial (the rusqlite side is checkable; the other edge is still pending removal) |

**Gap**: `memory-event-store-sqlite` remains an optional direct dependency of `memory-compiler`; `rusqlite` is removed and the baseline is aligned. The gate test is still a `head ⊆ base` ratchet over the pending-removal baseline.

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-20 — `Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI`

**Status**: `PARTIAL`

Run: `python -m pytest scripts/ci/test_rt_20_crate_graph.py -q` → `5 passed in 0.13s`

| Sub-requirement (V3 text fragment) | Evidence | Verdict |
|---|---|---|
| Full 14-crate (+ `brain-bench`) dependency graph | 5 passed; asserts `len(members) == EXPECTED_LAYERED_PACKAGES + 1` and `out_of_scope == {"brain-bench"}` | Met (graph and membership) |
| Dependency-matrix reconciliation: `DEP-UP-04` narrowed to a single-edge exception | `scripts/ci/crate_layers.json`: `rules_version 4`; `DEP-UP-04` is `kind: layer`, `L3 -> L4`, with exactly one `exceptions` entry `agent-integration -> memory-runtime` ("This single edge is permitted by ruling; every other L3 -> L4 edge stays forbidden.") | Met (single-edge exception landed) |
| concurrent stress checks pass CI | Added `.github/workflows/bench.yml` with job `brain-bench`, triggered on `pull_request` (`branches: [main]`) and `push` (`branches: [main]`) for changes under `benchmarks/**`, `crates/**`, `Cargo.toml`, `Cargo.lock`, and the workflow file itself. The job runs `cargo bench -p brain-bench --no-run` to compile every bench target, then `cargo bench -p brain-bench --bench core -- --test` as the smoke, and uploads the `target/criterion/` artifact. Locally, `cargo bench -p brain-bench --no-run` → `exit 0` (3m26s) and `cargo bench -p brain-bench --bench core -- --test` → `exit 0` (15.0s; six benchmarks each reported `Success`, with no measurements collected) | Partial (CI compilation and smoke-execution evidence now exists; this is not concurrent stress-testing evidence and not performance-calibration evidence) |

**Gap**: The 14-crate + `brain-bench` membership and the `DEP-UP-04` single-edge exception already have test evidence; the `brain-bench` job in `bench.yml` adds the two CI facts that were missing — bench targets compile (`--no-run` covers every target) and bench functions actually execute (Criterion `--test` mode ran the six `core` benchmarks and each reported `Success`). This does not establish that concurrent stress checks pass: stress validation of concurrent Forget/Read/Index, multi-tenant scans, oversized scopes, long-reader WAL growth, T1/T2 latency, crash recovery, and idempotent retries is still unsupported by evidence, and performance calibration has not started. The requirement therefore remains `PARTIAL`.

The job sets no performance budget and gates no measured value: CPU, I/O, and resource contention on shared runners fluctuate, so gating on raw measurements would only produce flaky failures. To introduce a budget later, first accumulate N Criterion runs on the `main` branch in a stable, comparable environment, verify environment-fingerprint consistency and result distributions, establish a baseline and tolerance band, and only then introduce a numerical gate after independent review of the thresholds.

`brain-bench` is a non-required job; it is not added to the six existing required contexts and requires no branch-protection change.

**Last verified**: `fa3028e3c11b38b3c8d87709e00ef35f1b64fd73` @ 2026-12-04

## 4. Summary

| Gate | Before | Now | Basis |
|---|---|---|---|
| `RT-01` | `Pending` (no evidence) | `PARTIAL` | Single-UoW rollback + busy-retry cases exist; `#2474` brought one FTS write path into the caller's transaction; no seven-Ports-single-UoW test; 14 self-opened transactions remain (`begin_nested` is 0) |
| `RT-02` | `Pending` (no evidence) | `PARTIAL` | No FTS5 on production paths + D Authority write gating, truncation, determinism, authority re-validation all have cases; `#2431` completed the configuration plumbing (CLI > env > file > embedded), the five values are still uncalibrated and four have no truncation case |
| `RT-03` | `Pending` (no evidence) | `PARTIAL` | Only two-party Forget/Read consistency; no Index, no fail-closed, no split-brain assertion |
| `RT-04` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; the three Evidence types are never referenced in tests |
| `RT-05` | `Pending` (no evidence) | `PARTIAL` | Four-domain non-interchangeability is pinned by a compile-time harness; no cross-principal/tenant/scope replay case |
| `RT-06` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; `PermissionEpoch` never referenced |
| `RT-07` | `Pending` (no evidence) | `PROVEN` | 6 cases ran ok, covering single conversion, purity, gap preservation, unknown preservation |
| `RT-08` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; Region Stage never referenced |
| `RT-09` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; `thinking`/`RegionDigest` never referenced |
| `RT-10` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; `CachePolicy` never referenced |
| `RT-11` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; `ConversationTurn` never referenced |
| `RT-12` | `Pending` (no evidence) | `PARTIAL` | T1 non-reclaim + latency + D Authority dependency have cases; "does not wait for connection close" has no explicit assertion |
| `RT-13` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; retry cases exist only at the UoW layer |
| `RT-14` | `Pending` (no evidence) | `PARTIAL` | DB/WAL/SHM reclaim has a case; Journal/Backup and purge-state audit have none |
| `RT-15` | `Pending` (no evidence) | `PROVEN` | 2 cases ran ok: transport identity overrides forged params, and an invalid credential fails closed without reaching the memory port |
| `RT-16` | `Pending` (no evidence) | `NO-TEST-EXISTS` | Planned file missing; src and tests never mention cross-tenant |
| `RT-17` | `Pending` (no evidence) | `PARTIAL` | 5 envelope-fidelity cases ran ok; Search/Read/Compression/Projection propagation has none |
| `RT-18` | `Pending` (no evidence) | `PARTIAL` | Schema-drift / inventory parity tests exist; Dispatch↔Authz, OutputSchema↔Return, unknown-tool deny have none |
| `RT-19` | `Pending` (no evidence) | `PARTIAL` | `default = []`, `rusqlite` removal and the 8-table DDL move are done; `memory-event-store-sqlite` is not removed |
| `RT-20` | `Pending` (no evidence) | `PARTIAL` | 14+1 graph test passes and the `DEP-UP-04` single-edge exception landed; CI now has `brain-bench` compilation and `core` smoke evidence, but concurrent stress testing and performance calibration remain unsupported |

- `PROVEN`: 2 (RT-07, RT-15, both with quoted test output)
- `PARTIAL`: 10 (RT-01, 02, 03, 05, 12, 14, 17, 18, 19, 20)
- `NO-TEST-EXISTS`: 8 (RT-04, 06, 08, 09, 10, 11, 13, 16)
- `PENDING`: 0
- Conclusion: **only RT-07 and RT-15 are `PROVEN`, and both quote real runs** (RT-07: `cargo test -p memory-runtime --test rt_07_watermark_conversion` 6 passed; RT-15: `cargo test -p bmcp-server --test rt_15_transport_identity` 2 passed). Nothing else is `PROVEN`; every `PARTIAL` lists its gaps and sub-requirements without evidence are marked `NO-EVIDENCE`.
