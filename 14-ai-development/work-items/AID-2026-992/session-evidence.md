# AID-2026-992 - Session evidence

Role: coordination-assigned CI repair session (`lane-ci/layering-reach`).
Attribution: user-authorized operator, delegated by the account owner.
Implementing AI session identity: NOT_RECORDED for this subagent session; the coordination
session that dispatched the assignment is recorded in the pull request body.

## Base

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `c994ac5c4961c4d801002e80456ec4af96c02713`
- Worktree: `git worktree add D:\code\_aimb_lr -b lane-ci/layering-reach origin/main`
- Platform: Windows PowerShell; no WSL. `CARGO_TARGET_DIR=D:\code\_aimb_lr\target`.

## What was measured before any change

`python -X utf8 scripts/ci/check_crate_layering.py` - exit 1:

```
[BASELINE_DRIFT]
UNEXPECTED_NORMAL_EDGES
  memory-event-store-sqlite -> memory-storage-sqlite
RESULT: FAIL
```

The dev-edge section of the same run reported `REMOVED_DEV_EDGES: 1` for the same pair, which is the
same fact from the other side: the dependency moved from `[dev-dependencies]` to `[dependencies]`.

`python -X utf8 scripts/ci/check_test_reachability.py` - exit 1:

```
::error::Test reachability: 2 of 138 test files are executed by no workflow.
scripts/ci/test_check_rt_contract.py
scripts/test_check_work_item_id_available.py

::error::Gate wiring: 2 gate-shaped script(s) are executed by no workflow
scripts/ci/check_rt_contract.py
scripts/ci/check_work_item_id_available.py
```

## Adjudication

- `memory-event-store-sqlite` is L3 and `memory-storage-sqlite` is L2, so the edge is downward. No
  `FORBIDDEN_EDGE` and no cycle was reported; the failure was baseline drift only.
- `git log -S"memory-storage-sqlite" --oneline -3 -- crates/memory-event-store-sqlite/Cargo.toml`
  returns a single commit, and `git blame` puts the `[dependencies]` line at `7c2c66a3ff`
  (`feat(event-store-sqlite): participate in the shared ActiveWriteTx (OD-01) (#2457)`).
- The two unwired test files were added by `bc0ff0a742` (#2450) and `3ec6d4bbdd` (#2422) without a
  workflow reference. Their gate scripts cannot exit 0 on this tree: `check_rt_contract.py` exits 2
  with 18 of 20 gates UNVERIFIED, and `check_work_item_id_available.py` requires `--work-item-id` and
  `--repository` and exits 2 without them.

## What was changed

1. `scripts/ci/crate_layers.json` - added the measured normal edge and removed the pair from
   `declared_dev_edges`, because that dependency is no longer a dev dependency. No other baseline edge
   was touched.
2. `.github/workflows/arch-gates.yml` - added `unittest discover -s scripts/ci -p
   "test_check_rt_contract.py"`, the only invocation that resolves the test's sibling import.
3. `.github/workflows/repository-hygiene.yml` - added `scripts/test_check_work_item_id_available.py`
   to the existing list of tests that discovery cannot reach.
4. `scripts/ci/baselines/gate-wiring.txt` - recorded both gate scripts with the reason each has no
   green invocation, following the existing two entries' form.

## Measured after the change

- `check_crate_layering.py` exit 0, `RESULT: PASS`, `REMOVED_DEV_EDGES: 0`, no violations, no cycles.
- `check_test_reachability.py` exit 0, `138 test files, 138 reachable, 0 unreachable`, gate wiring
  `47 gate scripts, 4 unwired, 4 baselined`.
- Self-tests: 27 OK (`test_check_test_reachability.py`), 13 passed (`test_rt_19_crate_layering.py`,
  `test_rt_20_crate_graph.py`), 4 OK (`test_roadmap_crate_topology.py`), 14 OK
  (`test_check_rt_contract.py` via discovery), 9 OK (`test_check_work_item_id_available.py`).
- `cargo fmt --all -- --check` exit 0.
