---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-837/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Provenance is recorded as supplied by the dispatching session; no independent third-party verification is claimed."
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
    canonical_scope: "Session evidence for work item AID-2026-837 (fence authority convergence, phase 1)."
    canonical_scope_id: "ai-development/aid-2026-837-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-837"
      - "ai-development/aid-2026-837-session-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---
work_item_id: AID-2026-837
title: "fix(storage): stop writing the D fence authority from the storage layer"

# AID-2026-837 — Session Evidence

Owner ruling source: `D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-184405.md`
Q3 = **C** — phase the authority convergence, do not migrate the six fence
tables in one PR.

Task book: `14-ai-development/work-items/AID-2026-837/prompt-v1.md`
(the task book actually dispatched to this subagent; the ChatGPT-side original
ruling *request* is `NOT_AVAILABLE` in this session).

Base: `944ee462afcff2e0ce99478c78d65c74e14194c2` (`origin/main` at dispatch).
Base moved during the work: `origin/main` advanced 12 commits and added
`DAuthorityPort` (`6e5cd212b6`, #2277). It was merged into this branch with a
merge commit (`96d22baf73`) — no force push, no rebase after publish. After the
merge, `authority::SqliteDAuthority::advance_fence` is the only sanctioned
surface that can write `authoritative_canonical_fences`, and it is called only
by ```crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs```; no
production caller reaches it.
Branch: `fix/2026-12-02-fence-authority-convergence`.
AID: `AID-2026-837` (double-checked with `git ls-remote origin
"refs/heads/aid-claims/AID-2026-83*"` → only 830/833/834 existed, and
`git grep "AID-2026-837" origin/main` → 0 matches).

## 1. Inventory on the base commit (before this change)

`git grep -n "authoritative_canonical_fences" -- crates/` returned 13 matches
in 5 files.

### Write points (2, plus schema)

| # | Location | What it did |
|---|----------|-------------|
| W1 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:219` | `INSERT INTO authoritative_canonical_fences` — the only production writer, inside the Immediate transaction of `apply_authoritative_forget_fence`. |
| W2 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:241` | `UPDATE canonical_authority_watermarks` — the D/I watermark mirror advanced in the same transaction. |
| W3 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:41`, `crates/memory-storage-sqlite/src/lib.rs:141` | `CREATE TABLE IF NOT EXISTS` for the table and the mirror (schema only). |

### Read points (8, plus one test assertion)

| # | Location | What it decided |
|---|----------|-----------------|
| R1 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:101` | `is_canonical_target_fenced` — answered "is this Memory/Version fenced?" from the local mirror. |
| R2 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:117` | `max_canonical_commit_cursor` — exposed the mirror's max D cursor as the authority cursor. |
| R3 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:189` | Idempotency read inside the writer (`IdempotencyConflict` on a differing reason). |
| R4 | `crates/memory-storage-sqlite/src/lib.rs:183` | Read gate `is_fenced` — `EXISTS(... canonical_forget_fences UNION ALL authoritative_canonical_fences)`. |
| R5 | `crates/memory-storage-sqlite/src/lib.rs:258` | `read_version_row` — `NOT EXISTS` filter excluded versions fenced by the mirror. |
| R6 | `crates/memory-storage-sqlite/src/lib.rs:1244` | Change feed `list_changes` — `NOT EXISTS` filter over the mirror. |
| R7 | `crates/memory-storage-sqlite/src/lib.rs:1315` | `resolve_idempotency` — `NOT EXISTS` filter over the mirror. |
| R8 | `crates/memory-storage-sqlite/src/fts5.rs:594` | FTS5 `search_fts5` — `NOT EXISTS` filter over the mirror. |
| R9 | `crates/memory-storage-sqlite/src/projection_gate.rs:227` | `rebuild_projection_from_authority` — raised the required D commit cursor to the mirror's max. |
| T1 | `crates/memory-storage-sqlite/tests/sc_physical_evidence.rs:747` | Test assertion `COUNT(*)` proving a mirror row had been written. |

Production caller of the whole path: `crates/brain-cli/src/main.rs:1239`
(`run_forget`), `:1554` / `:1558` / `:1623` / `:1635`
(`read_cli_authority_snapshot` merges the storage mirror with the event store).

### The six fence tables

| # | Table | Side | Write points | Read points |
|---|-------|------|--------------|-------------|
| 1 | `canonical_forget_fences` | storage (local projection) | `lib.rs:1114` (`forget_memory`), `lib.rs:1201` (`forget_version`) | `lib.rs:182`, `:256`, `:1239`, `:1311`, `fts5.rs:585` |
| 2 | `authoritative_canonical_fences` | storage (D mirror, **the subject of this PR**) | `authoritative_fence.rs:219` | `authoritative_fence.rs:101`, `:117`, `:189`, `lib.rs:183`, `:258`, `:1244`, `:1315`, `fts5.rs:594`, `projection_gate.rs:227` |
| 3 | `canonical_authority_watermarks` | storage (D/I watermark mirror) | `authoritative_fence.rs:241` | `authoritative_fence.rs:67`, `projection_gate.rs:213`, `restore_gate.rs:101`, `:215`, `replica_visibility.rs:141` |
| 4 | `context_forget_fences` | storage (context versions) | `context_version_store.rs:364` | `context_version_store.rs:512` |
| 5 | `vector_forget_fences` | storage (vector index) | `vector_index.rs:631` | `vector_index.rs:431`, `:582`, `:755` |
| 6 | `authoritative_target_fences` / `authoritative_forget_projections` | event store (**D**, the authority) | `memory-event-store-sqlite/src/authoritative_fence.rs:534` / `:366`, `:343` | `:399`, `:458`, `:657`, `:712` / `:186`, `:211`, `:234`, `:283`, `:591` |

Note: `memory-event-store-sqlite` also keeps the older `forget_fence` /
`fence_meta` pair (`forget_fence.rs:64`, `:70`). It is a D-side table and is not
one of the six; it is listed here so phase 2 does not miss it.

## 2. What this PR changed

Write path:

- `apply_authoritative_forget_fence` validates its arguments and then returns
  `fence_authority_unavailable()` (`StorageError::TransactionUnavailable`,
  documented as `FenceAuthorityUnavailable`). It writes nothing. No
  `INSERT INTO authoritative_canonical_fences` and no watermark `UPDATE`
  remains on any production path.
- `StorageError` is owned by `crates/memory-storage`, which is outside this
  PR's boundary, so the dedicated variant is carried by the existing
  `TransactionUnavailable` and named by the exported helper
  `fence_authority_unavailable()`.

Authority questions (fail closed):

- `is_canonical_target_fenced` → `Err(fence_authority_unavailable())`
  (an `Ok(true)`/`Ok(false)` from the mirror would both be a claim D did not
  make).
- `max_canonical_commit_cursor` → the same error.
- `canonical_authority_watermarks` → the same error.
- `authoritative_serving_position` → the same error; the old body is now
  `legacy_serving_position` (`#[doc(hidden)]`).

Deny-only floors (kept deliberately, annotated "phase 2 removes it"):

- R4, R5, R6, R7, R8, R9 keep consulting the frozen mirror. Removing them now
  would resurrect rows that a pre-phase-1 build already fenced, i.e. it would be
  the fail-open direction. A row in the mirror can therefore still suppress a
  read; it can never permit one, and it can never be created again.
- `projection_gate::rebuild_projection_from_authority` additionally refuses when
  `max_d_fence_generation == 0`: with no D watermark there is no D evidence at
  all, so the rebuild fails closed instead of trusting caller numbers alone.

Migration-only surface:

- `import_legacy_fence_projection_from_d` (`#[doc(hidden)]`) records a D-issued
  fence in the legacy `canonical_forget_fences` projection and advances the
  frozen mirror. It is idempotent on an exact replay and returns
  `IdempotencyConflict` for a different reason on an already-projected target;
  a stale `d_fence_generation` / `i_permission_epoch` is refused before any
  write. It never writes `authoritative_canonical_fences`.
- `legacy_fence_mirror_watermarks` and `legacy_serving_position` expose the
  frozen mirror to tests and to phase-2 migration tooling.

Schema marker:

- Both tables keep their DDL and gain a `NON-AUTHORITATIVE-MIRROR (phase 1,
  AID-2026-837)` comment inside the statement, so `sqlite_master.sql` returns
  it. `sc_11` asserts the marker. No storage-side write path targets them; the
  only sanctioned writer is `authority::DAuthorityPort::advance_fence`, which
  only its own test calls today.

## 3. Tests

New (`crates/memory-storage-sqlite/tests/fence_authority_phase1.rs`, 4 tests):

1. `write_path_is_refused_and_the_frozen_mirror_stays_empty` — the public writer
   returns `Err(fence_authority_unavailable())`, `COUNT(*)` on the mirror is 0,
   and the memory is still readable (no partial side effect).
2. `authority_queries_fail_closed_when_only_the_old_table_has_a_row` — a row is
   inserted directly into the mirror (legacy database), D has no record; the
   three authority questions return the error instead of `Ok(false)` (permit) or
   `Ok(true)` (a claim the storage may not make), and `read_current` is `None`:
   closed, not permissive.
3. `frozen_mirror_and_legacy_projection_stay_readable_for_migration` — the
   importer records the legacy projection, the mirror accessor reads it back,
   `COUNT(*)` on the mirror stays 0, and the imported fence suppresses without
   becoming an authority answer.
4. `ordinary_commit_and_read_path_is_unaffected` — create/commit/read/read_version
   unchanged; an ordinary commit invents no fence authority; a refused write
   leaves the normal path intact.

Adjusted for the new contract (behaviour changed, not relaxed):

- `sc_11_storage_persists_d_issued_fence_without_advancing_it` →
  `sc_11_storage_refuses_d_issued_fence_and_never_writes_the_mirror` (the old
  premise was the reverse write itself; `sc_checkpoint_registry.rs` SC-11
  evidence pointer updated to the new name).
- `sc12` rebuild test: the D commit-cursor floor now comes from the local log
  plus the frozen mirror, so the "stale cursor" case moved to a below-floor
  generation; the refusal assertions are unchanged in kind.
- `sc10*`, `sc13`, `sc17`, `sc18`, `sc_physical_evidence`: fixture calls renamed
  to the importer / legacy accessors. No assertion was weakened.

## 4. Verification (real output)

```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree C:\Users\Administrator\AppData\Local\Temp\opencode\aimb-837 --test -p memory-storage-sqlite
cargo test exit=0 (cwd=C:\Users\Administrator\AppData\Local\Temp\opencode\aimb-837)

cargo test -p memory-storage-sqlite
20 test targets, 194 passed, 0 failed  (post-merge with #2277)

cargo test -p memory-event-store-sqlite
8 test targets, 64 passed, 0 failed

cargo clippy -p memory-storage-sqlite -p memory-event-store-sqlite --all-targets -- -D warnings
CLIPPY_EXIT=0

cargo fmt -p memory-storage-sqlite -p memory-event-store-sqlite -- --check
FMT_EXIT=0
```

## 5. Expected red outside this PR's boundary

Per the task book, a fail-closed change must not be relaxed to keep the suite
green. These callers still use the removed write path; their crates are outside
the allowed edit list (`crates/memory-storage-sqlite/`,
`crates/memory-event-store-sqlite/`), so they are reported, not edited:

| Crate / target | Tests | Failure |
|---|---|---|
| `memory-context` `authoritative_fence_context_suppression` | 2 (`d_authoritative_fence_suppresses_fenced_memory_from_compiled_context`, `restored_pre_forget_backup_cannot_resurrect_fenced_memory_in_context`) | panic `apply authoritative fence to memory storage: TransactionUnavailable` at `:230` |
| `brain-cli` `f_tc_contract_matrix` | 3 (`f_tc_01_02_03_authoritative_fence_rejects_regression_and_conflict`, `f_tc_04_version_level_authoritative_forget_isolates_sibling_version`, `f_tc_05_post_forget_commit_against_forgotten_memory_fails_closed`) | panic on the removed write path |
| `brain-cli` `e2e_vs_01_vertical_slice` | 2 (`e2e_vs_01_canonical_context_delivery_and_authoritative_forget_suppression`, `e2e_vs_01_cli_forget_authoritative_is_reachable_and_fails_closed_on_regression`) | `authoritative forget failed: brain: authoritative forget failed: TransactionUnavailable` |
| `brain-cli` `e2e_vs_01_five_layer_vertical_slice` | 1 (`e2e_vs_01_five_layer_write_compile_deliver_forget_revoke_and_restore_anti_resurrection`) | same |
| `brain-cli` unit test `authoritative_storage_forget_fence_is_enforced_by_compile_gate` (`src/main.rs:2365`) | 1 | same call site (`:2386`) |

These are the call sites phase 1b must move to D (`DAuthorityPort` does not
exist yet — this PR adds the refusing boundary, not the port). They are "old
behaviour assumptions", not regressions of the intended contract.

## 6. Required-check attribution (first CI run on head `d18583311e`)

| Check | Result | Attribution |
|---|---|---|
| `rust-workspace-test` | FAILURE | **By design.** The 9 callers in section 5 still call the removed writer and are outside this PR's edit boundary. |
| `public-api-snapshot` | FAILURE | **Pre-existing on main.** ```scripts/ci/api-snapshot/``` contains only `README.txt`, so `--mode check` reports "API golden snapshots are missing" on any branch. |
| `crate-layering` | FAILURE | **Not this PR.** It reported `UNEXPECTED_NORMAL_EDGES memory-runtime -> memory-store`; `origin/main` fixed that in `9df3268874`, which is merged here — the same command now prints `RESULT: PASS` locally. |
| `Session identity preflight` | FAILURE | **Was mine, fixed.** `session_reference_status: NOT_AVAILABLE` is not in the checker's `VALID_STATUSES`; changed to `NOT_RECORDED`. Local re-run: `PASS`. |
| `Session identity ratchet` | FAILURE | **One of two was mine, fixed.** The remaining new violation is `AID-2026-930` (`RECORDED` with the `NOT_RECORDED` sentinel), another item. |
| `GOV-DOC-002 metadata checks` | FAILURE | **My two DM-01 errors fixed** (document_metadata blocks added). The four remaining errors are `08-bmcp-protocol/protocol-index.md` and its three mirrors with `modification_status: 'Pending-Approval'`, another change. |
| `Repository hygiene (hard gate)` | FAILURE | **Not this PR:** unreachable `scripts/ci/test_red_required_merges_debt.py` and `scripts/ci/test_roadmap_crate_topology.py`; `check_traceability` errors on `AID-2026-919/manifest.yaml`. The PR-body path-claim step is fixed: local run `19/19 claims verified, 0 violations`. |
| `Session Evidence` | FAILURE | **Was mine, fixed.** The three trailer lines were inside a fenced block; they are plain lines now. |
| `Work item ID claim` / `Work-item claim uniqueness` | FAILURE | Ran before the claim existed. `claim_work_item.py --id AID-2026-837 --pull-request 2301` then returned `CLAIMED AID-2026-837; A authority; B projection updated` and `refs/heads/aid-claims/AID-2026-837` exists. |
| `rt-gates`, `GOV-DOC-001`, `Branch freshness`, `Module documentation map`, `BMCP conformance`, `Schema non-empty audit`, `Bilingual docs`, `Work Item manifest schema`, `Work Item registry validator`, `Prompt-to-commit trace` | SUCCESS | — |

The newest head (`37067a1d86`) was still `QUEUED` for its check suite when this record was written, so the table above is from `d18583311e` plus local re-runs of the fixed gates.

## 7. Not claimed

- No single UoW.
- No RT gate is claimed to pass.
- No physical migration, no data rewrite, no table drop, no count or
  equivalence proof: that is phase 2 by the Owner ruling.
- No independent review, no Owner acceptance, no exact-head CI result recorded
  here.
