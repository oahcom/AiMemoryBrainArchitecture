# Session evidence — AID-2026-990

## What was observed before anything changed

`python -m unittest discover -s scripts/ci -p "test_rt_19_*.py" -v` on `main` at
`87924de3233a5be4db89cf4563627f9bec24a9c7`:

```text
FAIL: test_actual_banned_edges_equal_the_registered_baseline
(test_rt_19_crate_layering.Rt19CompilerDependencyParityTests.test_actual_banned_edges_equal_the_registered_baseline)
AssertionError: Lists differ: ["registered edges no longer exist: [('memory-compiler', 'rusqlite')]"] != []
First list contains 1 additional elements.
First extra element 0:
"registered edges no longer exist: [('memory-compiler', 'rusqlite')]"
- ["registered edges no longer exist: [('memory-compiler', 'rusqlite')]"]
+ [] : the live banned set and the registered removal baseline differ

Ran 8 tests in 0.572s
FAILED (failures=1)
exit=1
```

The per-edge measurement that explains it, taken with the same
`declared` / `resolved` definitions the test uses:

```text
memory-compiler -> rusqlite                  declared=False resolved=False  STALE
memory-compiler -> memory-event-store-sqlite declared=True  resolved=True   ok
```

`crates/memory-compiler/Cargo.toml` already carries `default = []` and no
`rusqlite` entry (#2410); the registration file had not followed.

## What was changed

Exactly one object was deleted from `scripts/ci/rt19_pending_removal.json`:

```json
{
  "from": "memory-compiler",
  "to": "rusqlite",
  "rule_id": "V3-COMPILER-RUSQLITE"
}
```

Everything else in the file is byte-identical: `schema_version`,
`remove_by: "#2295/#2300"`, and the live
`memory-compiler -> memory-event-store-sqlite` entry with its
`DEP-ADAPTER-02` rule id. A JSON parse check (`python -m json.tool`) exits 0.

No file under `crates/**` was touched. The other half of RT-19 — the
`memory-event-store-sqlite` dependency and the `sqlite` feature surface — is
the blocking surface of the follow-up change and is declared as such in the PR
body.

## What was verified

```text
python -m unittest discover -s scripts/ci -p "test_rt_19_*.py" -v
Ran 8 tests in 0.560s
OK
exit=0

python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=0 registered_pending=20
exit=0

python -m json.tool scripts/ci/rt19_pending_removal.json
exit=0
```

## What is not asserted

No RT gate is PASSED; the checker still reports `PENDING BASELINE (20/20
registered as approved-but-unimplemented)`. The unregistered-direction half of
the ratchet was not exercised or changed. Exact-Head CI, independent review
and Owner acceptance are separate authorizations and are not claimed here.
