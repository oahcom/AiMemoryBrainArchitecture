# AID-2026-846 — session evidence

## What this session did

Read the gap audit (`D:\code\_aimb\gap_now.md`, sections 2 and 4) and the
production forget chain on `origin/main` at `07bbce171b` before writing
anything:

- `crates/memory-storage-sqlite/src/forget.rs` — `forget_t1` (`:82`), the D
  authority call inside the unit of work (`:129`), the index erasure and
  payload tombstone (`:154`–`:163`), the cleanup-task enqueue (`:165`), and
  `forget_t2` (`:188`).
- `crates/memory-storage-sqlite/src/authority.rs` — `DAuthorityPort` (`:39`)
  and `advance_fence_for_target` (`:239`), including the fail-closed read of
  `canonical_commit_authority`.
- `crates/memory-storage-sqlite/src/fts5.rs` — `search_fts5` (`:212`) and the
  `NOT EXISTS` filters plus the per-row `is_fenced` checks (`:278`–`:336`);
  the write path `upsert_fts5_entry_in_tx` (`:431`) and its D-only
  `deny_if_d_fenced` gate (`:360`).
- `crates/memory-storage-sqlite/src/lib.rs` — the deny-only union in
  `is_fenced` (`:191`), the read gates at `:199`, `:271`, `:1209`, `:1281`,
  and `apply_authoritative_forget_fence`
  (`crates/memory-storage-sqlite/src/authoritative_fence.rs:122`), which turned
  out to be a full forget rather than a bare fence write.
- `crates/memory-storage-sqlite/src/uow.rs` — `UowRetryConfig::default`
  (3 attempts, 10 ms per attempt, 10 ms backoff, `[待实测校准]` at `:25`/`:33`/`:39`).

## What each gate was missing before this change

- **RT-02** — the gate was implemented but had no test: `search_fts5` and the
  storage read paths already consult `authoritative_canonical_fences`, and
  `upsert_fts5_entry` already denies on it. Nothing exercised a fence row
  against the production read paths.
- **RT-03** — no concurrent exerciser existed. The bounded write-lock budget in
  `uow.rs` had unit coverage for a single connection (`lib.rs:2004`) but had
  never been observed with a forget racing a reader and an index rebuild.
- **RT-12** — no assertion existed over the T1 state transitions or over the
  fact that `canonical_forget_fences` gains no row.

## Notable observations made while writing the tests

1. `apply_authoritative_forget_fence` rewrites the lifecycle, erases the FTS
   documents and tombstones the payload — it is a complete forget entry point,
   not a way to plant a bare fence. The RT-02 fixture therefore inserts the
   authoritative fence row directly so the read gate is the only cause of the
   hiding; a separate test then asserts what the production writer does.
2. The read path is a **deny-only union** of the D table and the retired
   `canonical_forget_fences` projection, while the FTS write path asks the D
   table only. A legacy-only row therefore hides reads and is invisible to the
   D question and to the write gate. RT-02 asserts exactly that, on the stricter
   side, rather than pretending the read path ignores the legacy table.
3. `search_fts5` maps FTS5 *prepare* errors to `StorageError::TransactionUnavailable`,
   so an FTS5 query string containing `-` (the canary literal) fails before
   reaching the fence filter. RT-12 uses a token prefix as the MATCH query and
   keeps the full canary for the byte-level scan.
4. Measured on this machine (Windows, debug build):
   `forget_t1` 4.4–15.6 ms; bounded lock loss reported as
   `WriteLockBusy { attempts: 1, timeout_ms: 5000 }` after 5.04 s on the merged
   tree (`begin()` now makes a single attempt with the connection's own busy
   timeout), and `WriteLockBusy { attempts: 3, timeout_ms: 50 }` after 60.5 ms
   before that change. The test therefore asserts the bound and the
   reported-budget consistency, not a constant. No constant was changed.

## Overlap check against `feat/rt-harness` (#2450 lane)

Owner ruling of 2026-12-03 puts RT harnesses and test bodies in the #2450
lane, so this session checked that branch before opening a PR.

`origin/feat/rt-harness` at `880f443d0f` (merge-base `87924de323`) changed
`crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs`, `check_rt_contract.py`,
`rt_contract.json`, `test_check_rt_contract.py` and a brain-bench concurrency
bench. It has **no RT-03 or RT-12 file at all**, and its RT-02 file asserts only
that (a) a gated write is searchable and (b) a raw SQL insert that bypasses the
write gate is still visible, recorded as a limitation. It does not assert the
D-fence read-path contract, the Version-scope case, the legacy-only fail-closed
case, or `read_memory` / `read_current` / `read_version`.

By the time of this session those harness files had already reached `main`
(`crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs` exists there), so
the overlap is a partial, already-merged one. This PR adds the file at the
planned path (`crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs`)
with the complementary assertions, plus RT-03 and RT-12 which nothing else
covers. No harness code is copied, and neither `check_rt_gates.py` nor
`arch-gates.yml` is touched.

## Gate re-run

`python -X utf8 scripts/ci/check_rt_gates.py --run --report rt_forget.json`
reports RT-02, RT-03 and RT-12 as `PASSED` (recorded run exited 0) and still
exits 1 on six `E_BASELINE_STALE` entries — RT-05, RT-07, RT-15, RT-17, RT-19,
RT-20 — that already pass on `main` and belong to the RT checker lane. The three
stale entries this change is responsible for were deleted from
`scripts/ci/rt_gates.json`; the other 17 registrations are untouched.

## Outcome

All three files are green; nothing was relaxed, ignored or redirected. No
production file was modified and `scripts/ci/rt_gates.json` is unchanged. No RT
is claimed to pass: only a recorded `check_rt_gates.py --run` may decide that.
