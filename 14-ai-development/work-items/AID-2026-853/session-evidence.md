# AID-2026-853 session evidence

Task: make RT-04, RT-06 and RT-17 genuinely evaluable, test-only, on
`origin/main` at `8ebdc7a9b7758191b9fc29683543eb631263c217`.

## What each gate lacked on main before this change

- **RT-04**: the file did not exist. `ForgetFenceEvidence` and
  `CommitEvidence` are private-field types with `mint`/`issue` as the only
  entrances, but nothing outside `memory-runtime`'s own `compile_fail`
  doctests checked that, and those doctests never run under
  `cargo test -p bmcp-protocol`. The two same-named `ForgetFenceEvidence`
  structs (`memory-runtime::evidence` and
  `memory-storage-sqlite::authority`) had no cross-crate impostor check.
- **RT-06**: the file did not exist. `PermissionEpochRegistry` already had
  `authorize_at_current_epoch`, `assess_currency` and `watermark`, but no test
  proved that advancing the epoch turns previously valid evidence into
  `EpochError::Regression` while the un-advanced epoch stays usable.
- **RT-17**: the file existed with five envelope tests. They proved the wire
  format keeps a taint object intact but never exercised Search, Read,
  Compression or Projection, never checked that a clean `TaintSet` stays
  clean, and never checked that a partial taint object is rejected instead of
  defaulting a missing bit to `false`.

## Commands and real output

```
$ cargo test -p bmcp-protocol --test rt_04_evidence_construction
running 10 tests
... test result: ok. 10 passed; 0 failed; 0 ignored
```

```
$ cargo test -p bmcp-protocol --test rt_06_permission_epoch_invalidation
running 6 tests
... test result: ok. 6 passed; 0 failed; 0 ignored
```

```
$ cargo test -p bmcp-protocol --test rt_17_untrusted_taint_propagation
running 13 tests
... test result: ok. 13 passed; 0 failed; 0 ignored
```

```
$ cargo test -p bmcp-protocol -p memory-runtime -p memory-authorization
exit 0; every test binary reported 0 failed
```

```
$ cargo clippy -p bmcp-protocol -p memory-runtime -p memory-authorization --all-targets -- -D warnings
exit 0
```

```
$ cargo fmt --all -- --check
exit 0
```

```
$ python -X utf8 scripts/ci/check_rt_gates.py --run --report rt_evidence.json
RT-04   PASSED   unit_test         crates/bmcp-protocol/tests/rt_04_evidence_construction.rs
RT-06   PASSED   unit_test         crates/bmcp-protocol/tests/rt_06_permission_epoch_invalidation.rs
RT-17   PASSED   integration_test  crates/bmcp-protocol/tests/rt_17_untrusted_taint_propagation.rs
RT SUMMARY: passed=8 failed=0 not_runnable=0 path_missing=0 registered_pending=12
ERRORS
1. E_BASELINE_STALE: RT-05 ... 2. RT-07 ... 3. RT-15 ... 4. RT-19 ... 5. RT-20
exit 1
```

The three `registered_pending` entries for RT-04/06/17 were deleted from
`rt_gates.json` (shrink-only, no other row touched). Five stale entries remain
for RT-05/07/15/19/20; those tracks belong to other lanes, so this change does
not delete them and the command still exits 1. No RT gate is claimed green
beyond the `--run` output above.

## Design choices

- RT-04 uses real `rustc` probes (the `rt_05_cursor_epoch_isolation.rs`
  pattern) instead of doctests because the gate lives in `bmcp-protocol`,
  where `memory-runtime`'s `compile_fail` doctests are not compiled. Every
  probe suite starts with a positive control and a known-broken negative
  control, so a harness that never ran cannot look green.
- Runtime tamper cases assert exact error variants (`EpochExpired`,
  `CommitBehindFence`, `InvalidCommitCursor`, `InvalidReceipt`, `EmptyScope`,
  `FenceBlocked`, `UnknownField`) rather than `is_err()`.
- RT-17's Compression and Projection legs assert `TaintSet::derived_from`
  plus its wire round-trip. No production compression/projection pipeline
  emits a `TaintSet` today, so these legs pin the algebra those producers must
  use; they are not an end-to-end pipeline claim. `TaintSetDto` lives in
  `bmcp-server`; the open `fix/2186-taint-dto-explicit-bits` lane removes its
  `Default` and requires explicit bits, which points the same way as
  `rt17_partial_taint_object_is_rejected_not_defaulted_clean`, and this change
  does not touch that type.

## Relation to #2450

`#2450` (merged as `bc0ff0a742`) supplies the executable contract harness
(`scripts/ci/check_rt_contract.py`, `rt_contract.json`) and the RT-02 test.
`origin/feat/rt-harness` carries no RT-04, RT-06 or RT-17 test; its
`rt_17_untrusted_taint_propagation.rs` is byte-identical to main's five
envelope tests. This PR adds the missing assertions only and does not copy or
replace the harness, the checker or the CI workflow.

## Not claimed

No RT gate is claimed to pass here beyond the `--run` output above. Exact-head
CI, independent review and Owner acceptance are not asserted.
