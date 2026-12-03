# AID-2026-998 — session evidence

## 1. Trigger

Two push-triggered gates were red on `main` at `fee7bfbdb9`:

| Check | Run job id | Verdict line |
| --- | --- | --- |
| `Protection fingerprint` | `144131934202` | `POLICY_VIOLATION: live contexts mismatch; missing=[], extra=['Test reachability']` |
| `Required context drift baseline` | `144131934884` | `UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Test reachability` |

Both were reproduced locally with the exact workflow arguments before any edit:

```
python -X utf8 scripts\ci\check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture \
  --branch main --required-contexts scripts/ci/config/main-required-contexts.json   -> exit 1
  POLICY_VIOLATION: live contexts mismatch; missing=[], extra=['Test reachability']
python -X utf8 scripts\ci\check_required_context_drift.py --require-clean           -> exit 1
  missing_from_snapshot: Test reachability
  UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Test reachability
```

The first local run without `--required-contexts` exited 0, which is why the flag matters: the
inventory argument is what turns the live/recorded comparison into a set equality.

## 2. Classification

Real bit drift, one field, not quota. `GET /repos/.../branches/main/protection` returned
`required_status_checks.contexts` with four entries; every recorded copy held three. The
fourth context `Test reachability` is the standalone job added by #2436 (commit
`0aac829172`, merged `2026-12-03T04:24:04Z`) in `.github/workflows/repository-hygiene.yml`,
which is scheduled on `pull_request`, `merge_group` and pushes to `main`. It is therefore a
real, schedulable required context and not a phantom: the platform tightened by one context
and the records were not synchronized in the same change.

The query path was not rate limited: `source=protection` in every local run, no `429`, no
`HTTP 403`, and no `DEGRADED:` line. The `github_api` 1s/4s/16s retry ladder and the GraphQL
fallback from #2375 were never reached, so no transport change is part of this work item.

## 3. from -> to

| File | Field | from | to |
| --- | --- | --- | --- |
| `scripts/ci/config/main-required-contexts.json` | inventories | 1 interval (3 contexts) | 2 intervals: `[2026-12-01T00:00Z, 2026-12-03T04:24:04Z)` with 3, and the open interval from `2026-12-03T04:24:04Z` with 4 |
| `14-ai-development/PR-GOVERNANCE-001.md` | declared fenced block | `BMCP`, `GOV-DOC-001`, `rust-workspace-test` | same plus `Test reachability` |
| `scripts/ci/baselines/protection-fingerprint.json` | `fingerprint.contexts`, `summary_fingerprint.contexts` | 3 contexts | 4 contexts, `Test reachability` added |
| `scripts/ci/config/base-health-allowlist.yaml` | entry `Test reachability` | active exemption | deleted; a required context may not be exempted, and the context is green on every main commit observed after #2436 |
| `scripts/ci/test_check_protection_fingerprint.py` | `test_current_*_inventory_matches_full_baseline` | pins 3 | pins 4; renamed from the stale `test_current_23_context_...` |

`REQUIRED_POLICY_BOOLEANS` is untouched: `strict` stays out of it and `enforce_admins: true`
remains the only required boolean. No invariant was loosened.

The inventory gained an interval instead of rewriting the existing one because
`check_red_required_merges.py` judges each merge against the inventory effective at merge
time over a window that starts at `2026-11-29T10:57:57Z`. Adding the context retroactively to
the `2026-12-01` interval would accuse merges that landed before the job existed of skipping a
check that did not exist. The new interval starts at the commit that introduced the job.

## 4. Verification

```
python -X utf8 scripts\ci\check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture \
  --branch main --required-contexts scripts/ci/config/main-required-contexts.json   -> exit 0
  PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened
python -X utf8 scripts\ci\check_required_context_drift.py --require-clean           -> exit 0
  REQUIRED CONTEXT DRIFT: PASS
python -X utf8 scripts\ci\check_required_context_drift.py --diff-base origin/main   -> exit 0
  NEW set empty; PASS
python -X utf8 scripts\ci\check_required_context_drift.py --offline                 -> exit 0
python -X utf8 scripts\check_declared_check_contexts.py                             -> exit 0
  CONTEXT COUNTS: declared=4 required=4 produced=83 / DECLARED CHECK CONTEXTS: PASS
```

Self-tests:

```
scripts/ci python -m unittest test_check_protection_fingerprint test_check_required_context_drift
                     test_check_required_context_execution   -> 171 tests, 1 failure
scripts/ci python -m unittest test_check_red_required_merges  -> 94 tests, OK
scripts/ci python -m unittest test_check_base_branch_health   -> 29 tests, OK
scripts     python test_check_declared_check_contexts.py      -> 19 tests, OK
```

The single failure is `test_require_app_id_loads_config_and_passes_it_to_evaluate_pr`, which
fails identically with the inventory change stashed (verified by `git stash push` on
`scripts/ci/config/main-required-contexts.json` and a re-run), so it is pre-existing on
`main` and outside this work item.

`cargo fmt --all -- --check` is not run: this work item touches no Rust file.
