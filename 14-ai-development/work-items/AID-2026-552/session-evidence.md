# AID-2026-552 session evidence

Authoring session for work item AID-2026-552, "Make branch-protection changes
provably recorded", in `oahcom/AiMemoryBrainArchitecture`, based on `main`
commit `224630c34c334beae3882bd6ff9f2ee85c3e0fda`.

## What was observed

- `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`
  returned HTTP 200 with `strict: true`, `enforce_admins: true`, 23 required
  contexts, and 23 checks all attributed to `app_id 15368`.
- The fingerprint baseline on `main` also recorded 23 contexts, so the live and
  approved states agreed at the time of observation. They agreed only because
  the baseline had been reconciled after the fact.
- `GET /orgs/oahcom/audit-log` returns HTTP 404 on this personal account. The
  actor of any protection mutation is therefore unknowable from the platform.
- `scripts/ci/check_protection_fingerprint.py` on `main` still returned
  `1 if loosened else 0`, so a tightening (including the three contexts added
  in the 19 → 22 transition) exited 0. `git log -S "return 1 if loosened else 0"`
  showed the line had never been removed; PR #1840, which would have changed it,
  was closed unmerged at 2026-11-30T19:10:01Z.

## What this work item changed

1. `scripts/ci/check_protection_fingerprint.py`: both the REST and GraphQL full
   paths now return `1` when any field changed and `0` only when nothing
   changed. Added `report_context_drift()` printing `ONLY_BASE`, `ONLY_LIVE`,
   `BASE_COUNT`, `LIVE_COUNT` and `RESULT: PASS|FAIL`. `compare()` classification
   is untouched and the summary branch still returns `2`.
2. `scripts/ci/check_protection_change_records.py`: new checker enforcing schema
   validity, unique record ids, append-only history against a base ref,
   AID-backed new records, honest unattributable records, and the rule that a
   fingerprint baseline edit requires a matching new record.
3. `14-ai-development/governance/protection-change-records/`: README (including
   the explicit statement of what the mechanism cannot do), `schema.json`, and
   four retrospective records for the drift that had no record.
4. `.github/workflows/protection-change-records.yml`: runs the new checker on
   `pull_request`, `merge_group`, `push: main` and `workflow_dispatch`.
5. Tests for both the tightened-exit rule (including the GraphQL path) and the
   record checker's negative cases.

## Verification performed

- `python -m unittest test_check_protection_change_records test_check_protection_fingerprint`
  → 84 tests, OK.
- Negative fixture: baseline 22 contexts against a live payload with one context
  missing still exits 1 with `ONLY_BASE (1)` and `RESULT: FAIL`.
- Negative fixture: a baseline JSON edit without a new record is rejected with
  `BASELINE_EDIT`.
- No branch protection write, no ruleset write, no merge API call.

## Not asserted

- No actor attribution for any historical change is claimed.
- No Owner acceptance of the implementation is claimed.
- The `declared-check-contexts` prose in `PR-GOVERNANCE-001.md` (still says
  22/21) is out of scope here and belongs to DECLARATION-SYNC.
