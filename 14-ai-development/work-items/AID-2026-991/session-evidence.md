# Session evidence — AID-2026-991

## 1. What was observed before anything changed

Deduplication over every open pull request (GraphQL `pullRequests(states:OPEN)`
then `GET /pulls/<n>/files`):

```text
2429, 2433, 2442, 2450, 2451, 2453, 2454, 2460, 2461
```

None of those pull requests touches `.github/workflows/arch-gates.yml`; `#2450`
(`feat/rt-harness`) had already merged as `bc0ff0a742` with six files, none of
them a workflow. `#2445` and `#2455` do not exist in this repository. No open
pull request covers the `pytest` install, so the fix was made here.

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

- `.github/workflows/arch-gates.yml`, in the `rt-gates` job only: one step,
  inserted after "Set up stable Rust" and before "Run four-state gate tests":

  ```yaml
        - name: Install pytest for rt-gates self-tests
          run: python -m pip install --quiet --disable-pip-version-check pytest==8.3.5
  ```

Nothing else changed: no assertion, no `scripts/ci/check_rt_gates.py`, no
`continue-on-error`, no other job, no other workflow.

## 3. What was verified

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

Other checks:

```text
yaml.safe_load('.github/workflows/arch-gates.yml')  -> jobs: rt-gates, crate-layering, public-api-snapshot
rt-gates steps -> [Checkout, Set up Python, Set up stable Rust, Run checker self-tests,
                   Install pytest for rt-gates self-tests, Run four-state gate tests,
                   Run RT-01..RT-20 gate registry, Upload RT gate report]
cargo fmt --all -- --check                          -> exit 0
```

## 4. What is not asserted

No gate logic, threshold or exit code changed, and no test result is claimed
beyond the two runs above. Exact-Head CI, independent review and Owner
acceptance are separate authorizations and are claimed only after they happen.
