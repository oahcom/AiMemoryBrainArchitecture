# AID-2026-803 — Session evidence

Work item: `AID-2026-803`
Base: `c423ba1821e923c707a7309668cb7c899a6eee18` (`origin/main` at authoring time)

## What was built

- `scripts/ci/test_rt_19_crate_layering.py` — RT-19 strict ratchet:
  `test_layer_matrix_covers_the_workspace_exactly_once`,
  `test_every_exemption_still_reproduces`,
  `test_no_reverse_edge_outside_the_exemption_list`,
  `test_all_features_really_activates_feature_gated_dependencies`,
  `test_actual_banned_edges_equal_the_registered_baseline`,
  `test_head_baseline_is_subset_of_base_branch_baseline`,
  `test_empty_baseline_turns_a_banned_edge_into_a_hard_failure`,
  `test_expanding_the_baseline_fails_even_if_actual_matches_it`.
- `scripts/ci/rt19_pending_removal.json` — the finite removal baseline:
  `memory-compiler -> rusqlite`, `memory-compiler -> memory-event-store-sqlite`.
- `scripts/ci/test_rt_20_crate_graph.py` — RT-20 graph half: membership, crate
  mapping, layer order, reverse edges, acyclicity.
- `scripts/ci/rt_gates.json` — RT-19/RT-20 `planned_test_path` only.
- `.github/workflows/arch-gates.yml` — the modules run in the crate-layering
  job with `fetch-depth: 0` and `RT19_BASE_SHA` from the PR/merge-group base.

## Honest state

RT-19 is green **only because both live V3 bans are registered**: the test
asserts live set == baseline in both directions, so a new edge fails, a stale
registration fails, and an expanded baseline fails against the base branch
(this PR bootstraps by comparing against the base commit's compiler manifest,
since the baseline file does not exist there yet). Once #2295/#2300 remove the
two dependencies the baseline empties and the same test becomes a hard gate:
any reappearing edge fails with no exemption. RT-20's graph half is green.
Neither gate is claimed as passed acceptance.

## Recorded runs

```
$ python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py scripts/ci/test_rt_20_crate_graph.py -q
13 passed
```

```
$ python -X utf8 scripts/ci/check_rt_gates.py
RT-19   Pending  ci_parity         scripts/ci/test_rt_19_crate_layering.py
RT-20   Pending  benchmark         scripts/ci/test_rt_20_crate_graph.py

Pending=20 Passed=0 Failed=0

RT gate registry validation: PASS
```

```
$ python -X utf8 scripts/ci/check_test_reachability.py
scripts/ci/test_red_required_merges_debt.py
scripts/ci/test_roadmap_crate_topology.py
::error::Test reachability: 2 of 132 test files are executed by no workflow.
exit 1
```

Both listed files were already unreachable on `origin/main`; the new modules
are reached by the two `discover -s scripts/ci` steps.

```
$ python -X utf8 scripts/ci/check_crate_layering.py
[VIOLATIONS]
[BASELINE_DRIFT]
UNEXPECTED_NORMAL_EDGES
  memory-runtime -> memory-store
RESULT: FAIL
exit 1
```

Pre-existing baseline drift, unrelated to RT-19; recorded, not masked.
