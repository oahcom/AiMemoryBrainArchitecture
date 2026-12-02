# AID-2026-942 Prompt Snapshot (v1)

Remediate Issue #1890 ("Required Context Audit reports success without auditing: INCOMPLETE becomes a notice and --all-open always exits 0"):

1. `scripts/ci/config/main-required-contexts.json`: add `"expected_app_id": 15368` (GitHub Actions canonical App ID) to the active inventory entry (`effective_until: null`).
2. `scripts/ci/check_required_context_execution.py`:
   - Add `load_expected_app_id()` reading the active inventory's `expected_app_id` with strict positive-int validation (rejecting booleans/missing/malformed).
   - Add `--require-app-id` CLI flag failing closed with exit 2 on missing/malformed config or contradiction with `--expected-app-id`.
   - Update `--all-open` to return `worst` instead of unconditionally returning `0`.
3. `.github/workflows/required-context-audit.yml`:
   - Pass `--require-app-id` on both `pull_request` and `schedule`/`workflow_dispatch` steps.
   - Classify `INCOMPLETE` (exit 2) by reason on `pull_request`: bounded 3-attempt retry ONLY for `not-yet-scheduled|pending|unknown-state`, fail closed with exit 2 immediately on `api-error`/other reasons and after 3 attempts (never exit 0 on `INCOMPLETE`).
4. `scripts/ci/test_check_required_context_execution.py`:
   - Update `test_cli_all_open_exits_with_worst_verdict` to assert exit 2.
   - Add `AllOpenAggregationTests` covering 0/1/2 aggregation and `--require-app-id` fail-closed behavior.
