# Session evidence — AID-2026-991

## 1. What was observed before anything changed

Deduplication over every open pull request (GraphQL `pullRequests(states:OPEN)`
then `GET /pulls/<n>/files`):

```text
2429, 2433, 2442, 2450, 2451, 2453, 2454, 2460, 2461
```

None of those pull requests touches `.github/workflows/arch-gates.yml` or
`scripts/ci/rt_gates.json`; `#2450` (`feat/rt-harness`) had already merged as
`bc0ff0a742` with six files, none of them a workflow. `#2445` and `#2455` do not
exist in this repository. No open pull request covers the gap, so it was taken
here.

`main` at `ceebbf6cc4`, run `47044409539`, job `rt-gates` = `failure`:

```text
FAIL: test_real_passing_test_is_passed (test_check_rt_gates.RunReportTest.test_real_passing_test_is_passed)
AssertionError: 'FAILED' != 'PASSED'
Ran 18 tests in 0.428s
FAILED (failures=1)
```

The version pin is not invented: `gates.yml` installs `pytest==8.3.5` in two
places ("Install the repository's pinned pytest runner" and the fence-issuer
step), so the same pin is used here.

## 2. What was changed

```diff
   rt-gates:
     runs-on: ubuntu-latest
     steps:
       - name: Checkout
         uses: actions/checkout@v4
+        with:
+          fetch-depth: 0
...
+      - name: Install pytest for rt-gates self-tests
+        run: python -m pip install --quiet --disable-pip-version-check pytest==8.3.5
```

and in `scripts/ci/rt_gates.json`, five `registered_pending` entries deleted
(RT-05, RT-07, RT-15, RT-17, RT-20). No entry was added.

Nothing else changed: no assertion, no `scripts/ci/check_rt_gates.py`, no
`continue-on-error`, no other job, no other workflow.

## 3. Why three changes and not one

The scheduled premise was one missing `pip install`. Fixing only that moved the
job one step further and the job was still red on its own PR head
(`00bd30470a`, run `47048704792`, job `144054835854`):

```text
test_real_passing_test_is_passed ... ok        <- the fix works
Ran 18 tests in 0.898s  OK
...
RT-19   FAILED         ci_parity         scripts/ci/test_rt_19_crate_layering.py
        note: recorded run exited 1
RT SUMMARY: passed=5 failed=1 not_runnable=0 path_missing=0 registered_pending=14
ERRORS
1. E_BASELINE_STALE: RT-05 ... now PASSES; delete the entry (shrink-only).
2. E_BASELINE_STALE: RT-07 ...
3. E_BASELINE_STALE: RT-15 ...
4. E_BASELINE_STALE: RT-17 ...
5. E_BASELINE_STALE: RT-20 ...
```

Both remaining reds are inside the same job:

- **RT-19** runs `scripts/ci/test_rt_19_crate_layering.py`, which reads the base
  branch with `git show origin/main:<path>`. The `rt-gates` job used the default
  shallow checkout, so no `origin/main` ref existed and the test exited 1. The
  `crate-layering` job runs the same file with `fetch-depth: 0` and does not fail
  on it, which is the control. `fetch-depth: 0` was added to the `rt-gates`
  checkout only.
- **The stale entries** are the baseline AID-2026-984 registered for tests that
  did not exist yet. `#2450` landed five of those harnesses, so the entries are
  now stale, and the checker fails on a stale entry by design. Deleting them is
  the shrink-only direction; nothing was registered in exchange.

## 4. What was verified

A clean virtual environment (`python -m venv`, Python 3.12.3) without `pytest`:

```text
...............F..
======================================================================
  ... FAIL: test_real_passing_test_is_passed ...
  AssertionError: 'FAILED' != 'PASSED'
FAILED (failures=1)
exit=1
```

The same interpreter after `pip install pytest==8.3.5`:

```text
..................
----------------------------------------------------------------------
Ran 18 tests in 4.006s
OK
exit=0
```

With the registry shrink in place, full history, `CARGO_TARGET_DIR` set:

```text
RT SUMMARY: passed=6 failed=0 not_runnable=0 path_missing=0 registered_pending=14
RT gate evaluation: PENDING BASELINE (14/20 registered as approved-but-unimplemented); ...
exit=0
```

Other checks:

```text
yaml.safe_load('.github/workflows/arch-gates.yml')  -> jobs: rt-gates, crate-layering, public-api-snapshot
cargo fmt --all -- --check                          -> exit 0
```

## 5. What is not asserted

No gate logic, threshold or exit code changed, no pending entry was added, and
no test result is claimed beyond the runs above. Exact-Head CI, independent
review and Owner acceptance are separate authorizations and are claimed only
after they happen.
