# Session evidence — AID-2026-997

## 1. What was observed before anything changed

`#2483` merged as `b2c6667ab5` with one change: the pinned pytest install in the
`rt-gates` job. The job's own four-state tests went from FAILED to OK, and the
gate then reported six stale baseline entries instead.

`main` at `ca5d965a91`, run `47053100228`, job `144069809685`:

```text
Ran 25 tests in 0.799s
Ran 14 tests in 1.060s
RT SUMMARY: passed=9 failed=0 not_runnable=0 path_missing=0 registered_pending=11
ERRORS
1. E_BASELINE_STALE: RT-02 is registered in registered_pending but its planned test now PASSES; delete the entry (shrink-only).
2. E_BASELINE_STALE: RT-05 ...
3. E_BASELINE_STALE: RT-07 ...
4. E_BASELINE_STALE: RT-15 ...
5. E_BASELINE_STALE: RT-19 ...
6. E_BASELINE_STALE: RT-20 ...
```

No gate is FAILED and nothing is unrunnable. The only remaining red is the
baseline that AID-2026-984 registered for tests that did not exist yet: those
tests now exist and pass, and the checker treats a stale entry as an error so
the baseline can only shrink.

## 2. What was changed

```diff
   rt-gates:
     steps:
       - name: Checkout
         uses: actions/checkout@v4
+        with:
+          fetch-depth: 0
```

- `scripts/ci/rt_gates.json`: the six stale `registered_pending` entries
  (RT-02, RT-05, RT-07, RT-15, RT-19, RT-20) deleted. Nothing added.

The `fetch-depth: 0` is a false-red repair, not a gate change:
`scripts/ci/test_rt_19_crate_layering.py` reads the base branch with
`git show origin/main:<path>`, so on a pull request head the default shallow
checkout has no such ref and RT-19 reported `FAILED ci_parity` while passing on
`main`. That is exactly what made `#2483`'s own `rt-gates` red after its pytest
fix worked.

Nothing else changed: no assertion, no `scripts/ci/check_rt_gates.py`, no
`continue-on-error`, no other job.

## 3. What was verified

```text
python -X utf8 scripts/ci/check_rt_gates.py --run
        note: executed 1 discovered case(s)
        matched: scripts/ci/test_rt_20_crate_graph.py :: <whole file>
RT SUMMARY: passed=9 failed=0 not_runnable=0 path_missing=0 registered_pending=11
RT gate evaluation: PENDING BASELINE (11/20 registered as approved-but-unimplemented); ...
exit=0
```

```text
yaml.safe_load('.github/workflows/arch-gates.yml')  -> jobs: rt-gates, crate-layering, public-api-snapshot
cargo fmt --all -- --check                          -> exit 0
```

## 4. What is not asserted

No gate logic, threshold or exit code changed and no pending entry was added.
Exact-Head CI, independent review and Owner acceptance are separate
authorizations and are claimed only after they happen.
