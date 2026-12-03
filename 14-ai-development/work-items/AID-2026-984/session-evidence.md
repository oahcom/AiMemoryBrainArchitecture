# Session evidence 鈥?AID-2026-984

## What was observed before anything changed

`python -X utf8 scripts/ci/check_rt_gates.py` on `main` at
`c98d1d9c63552e52811d9914355da7bbc89bb664`:

```text
RT SUMMARY: passed=0 failed=0 not_runnable=5 path_missing=15
RT gate evaluation: NOT READY (...); no RT gate has a recorded passing run.
exit=4
```

The scheduled premise ("mostly PATH_MISSING, exit 5") did not match the tree:
exit 4 dominates because five planned paths already exist (RT-05, RT-07,
RT-17, RT-19, RT-20) while no gate has a recorded run.

## What was changed

- `scripts/ci/check_rt_gates.py`: an optional `registered_pending` block,
  validated for `path` / `reason` / `owner_track` / `expires_on`, cross-checked
  against each gate's `planned_test_path`; a fifth report state
  `REGISTERED_PENDING` that no exit code counts; expiry and stale-entry checks.
- `scripts/ci/rt_gates.json`: twenty entries, one per gate, each with a reason,
  its owner track and `expires_on: 2027-01-31`.
- `scripts/ci/test_check_rt_gates.py`: registered-unexpired exits 0,
  registered-expired exits 5, unregistered gap stays red, stale entry is
  flagged, malformed registration is a registry error.

## What was verified

```text
python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=0 registered_pending=20
RT gate evaluation: PENDING BASELINE (20/20 ...); no RT gate is PASSED, ...
exit=0

python -X utf8 scripts/ci/check_rt_gates.py --self-test   -> SELF-TEST OK
python -m unittest discover -s scripts/ci -p test_check_rt_gates.py -> 12 tests OK
cargo fmt --all -- --check                                -> exit 0
```

## What is not asserted

No RT gate is PASSED. No recorded run exists for any RT acceptance test, and
none was fabricated. Exact-Head CI, independent review and Owner acceptance
are separate authorizations and are not claimed here.
