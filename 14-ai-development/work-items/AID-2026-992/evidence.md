# AID-2026-992 - Evidence

| Claim | Command | Result |
| --- | --- | --- |
| crate-layering fails on base | `python -X utf8 scripts/ci/check_crate_layering.py` | exit 1, `UNEXPECTED_NORMAL_EDGES memory-event-store-sqlite -> memory-storage-sqlite` |
| reachability fails on base | `python -X utf8 scripts/ci/check_test_reachability.py` | exit 1, 2 of 138 unreachable, 2 gates unwired |
| the edge is real and downward | `git blame -L 1,25 crates/memory-event-store-sqlite/Cargo.toml` | `7c2c66a3ff` moved the pair into `[dependencies]`; L3 -> L2 |
| crate-layering after the change | same script | exit 0, `RESULT: PASS`, `REMOVED_DEV_EDGES: 0` |
| reachability after the change | same script | exit 0, `138/138 reachable`, `4 unwired / 4 baselined` |
| reachability self-test | `python -X utf8 -m unittest scripts/ci/test_check_test_reachability.py` | 27 tests OK |
| crate-layering self-tests | `python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py scripts/ci/test_rt_20_crate_graph.py -q` | 13 passed |
| topology self-test | `python -X utf8 -m unittest scripts/ci/test_roadmap_crate_topology.py` | 4 tests OK |
| newly wired rt-contract test | `python -X utf8 -m unittest discover -s scripts/ci -p "test_check_rt_contract.py"` | 14 tests OK |
| newly wired AID guard test | `python -X utf8 -m unittest scripts/test_check_work_item_id_available.py` | 9 tests OK |
| formatting | `cargo fmt --all -- --check` | exit 0 |
