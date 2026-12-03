# AID-2026-870 session evidence

Task: delete the `registered_pending` entries in `scripts/ci/rt_gates.json`
whose RT gates now really pass, on `origin/main` at
`54ccce5eb27220adb2de821f19fd1afc27a2b4ea` (branch
`fix/2026-12-03-drop-stale-rt-registrations`). Data-only change.

## Mechanism (why deleting is mandatory, not cosmetic)

`scripts/ci/check_rt_gates.py` keeps a self-cleaning ratchet. When a gate is
listed in `registered_pending` but its planned test now PASSES, the evaluator
sets `result["stale_registration"] = True`, `main()` prints
`E_BASELINE_STALE` / "delete the entry (shrink-only)" and returns
`EXIT_INVALID_REGISTRY` (1). Left alone, the registry keeps asserting
"approved but unimplemented" for work that is implemented.

## Measured states on the unmodified base (`before.json`, 17 entries)

`python -X utf8 scripts/ci/check_rt_gates.py --run --report before.json`
reported `passed=9 failed=0 not_runnable=0 path_missing=0 registered_pending=11`
plus six `E_BASELINE_STALE` errors: RT-02, RT-05, RT-07, RT-15, RT-19, RT-20.

The task book named RT-05/07/15/19/20. Measurement added **RT-02**: its
`planned_test_path` (`crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs`)
does not need the file to exist under that exact name, because the evaluator
discovers the *cases* a package declares; it executed 5 cases
(`rt02_single_uow_fence::rt02_d_fence_advanced_in_same_tx_fails_closed`,
three `uow_atomicity` cases, `sc12_projection_fail_closed::rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence`)
and therefore reported `PASSED`. Leaving it in would have kept
`E_BASELINE_STALE` alive, so it was deleted on measured evidence, not on the
book's list.

Per-gate results used to decide, straight from the report/console:

| RT | planned_test_path | state | action |
|----|-------------------|-------|--------|
| RT-02 | crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs | PASSED (5 cases) | delete |
| RT-05 | crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs | PASSED (11 cases) | delete |
| RT-07 | crates/memory-runtime/tests/rt_07_watermark_conversion.rs | PASSED (6 cases) | delete |
| RT-15 | crates/bmcp-server/tests/rt_15_transport_identity.rs | PASSED (2 cases) | delete |
| RT-19 | scripts/ci/test_rt_19_crate_layering.py | PASSED (1 case) | delete |
| RT-20 | scripts/ci/test_rt_20_crate_graph.py | PASSED (1 case) | delete |

RT-15 was verified, not assumed: the file exists in the base tree and both
`rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params`
and `rt_15_invalid_transport_credential_never_reaches_memory_port` ran green,
so its entry is genuinely stale.

Nothing else moved: `exclusions` is byte-identical, all 20 `gates` rows are
byte-identical, the remaining 11 `registered_pending` entries (RT-01, RT-03,
RT-08, RT-09, RT-10, RT-11, RT-12, RT-13, RT-14, RT-16, RT-18) are
byte-identical. `registered_pending` went 17 -> 11.

## Commands and real output

Cold-target run of the check (the RT-04 rustc-probe harness stages every rlib
in `target/` and picks the newest per crate; a warm tree that holds several
feature variants of `memory_authorization` makes that harness fail with E0308
"multiple different versions of crate", which is a pre-existing harness
limitation unrelated to this registry edit, so the honest run is the cold one,
as CI does it):

```
$ python -X utf8 scripts/ci/check_rt_gates.py --run --report rt-gates-report.json
RT SUMMARY: passed=9 failed=0 not_runnable=0 path_missing=0 registered_pending=11
RT gate evaluation: PENDING BASELINE (11/20 registered as approved-but-unimplemented); ...
exit=0
```

Before the change the same command ended with six `E_BASELINE_STALE` errors and
`exit=1`; after it there is no `E_BASELINE_STALE` line at all. Exit 0 is
correct here because the checker's exit code ranks FAILED/NOT_RUNNABLE/
PATH_MISSING only and `registered_pending` is not an error state on its own.

```
$ python -X utf8 scripts/ci/check_rt_gates.py --self-test
SELF-TEST OK
exit=0

$ python -X utf8 -m pytest scripts/ci/test_check_rt_gates.py -q
25 passed in 3.47s
exit=0

$ python -X utf8 scripts/ci/check_test_reachability.py
::error::Test reachability: 1 of 139 test files are executed by no workflow. ...
::error::Gate wiring: 1 gate-shaped script(s) are executed by no workflow and are not in scripts/ci/baselines/gate-wiring.txt. ...
scripts/ci/test_check_rt_contract.py
scripts/ci/check_rt_contract.py
exit=1
```

The reachability failure is pre-existing and unrelated: it names
`check_rt_contract.py` / `test_check_rt_contract.py`, files this change does
not touch, and a registry-only diff adds no test file.

```
$ python -X utf8 -c "import json;json.load(open(r'scripts/ci/rt_gates.json',encoding='utf-8'))"
(no output; exit 0)
```

## What this change does not do

It implements no RT test, relaxes no gate row, edits no Rust source, and does
not touch `check_rt_gates.py` or `arch-gates.yml`.
