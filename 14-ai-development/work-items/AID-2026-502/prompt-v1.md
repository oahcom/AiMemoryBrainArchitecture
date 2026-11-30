---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Implementation-task prompt snapshot authored for local coordinator application. Original platform-transmitted bytes and prompt provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-502 — Centralize the red-required-merges activation boundary

## Assignment

Centralize the red-required-merges audit lower-bound timestamp.

Repository: `oahcom/AiMemoryBrainArchitecture`.

Base: `main`, `BASE_COMMIT_PLACEHOLDER`.

Related Issue: #1845.

## Observed facts

- Main tip is `2b308d158`, commit message `fix(ci): anchor red merge audit to gate activation (#1839)`.
- Branch protection is strict=true, administrator-enforced, with nineteen required contexts matching the repository configuration.
- Shared REST core quota is periodically exhausted by concurrent processes.
- GraphQL has a separate available rate-limit bucket.
- `required-context-audit` exit 2 means INCOMPLETE due to failed REST protection reads.
- PR #1839 has already changed the workflow's `--since` value to `2026-11-29T10:57:57Z`.
- That timestamp is the author time of gate activation commit `675708b13`, introduced through PR #1666.

## Scope

Modify only:

- `scripts/ci/check_red_required_merges.py`
- `.github/workflows/red-required-merges.yml`
- `tests/session_evidence/test_red_merge_window_anchor.py`

Do not repeat the PR #1839 correction. Do not modify any baseline, threshold, classification rule, exit-code behavior or unrelated workflow.

## Implementation contract

Immediately after `VIOLATION_TYPE`, add:

`GATE_ACTIVATION_UTC = "2026-11-29T10:57:57Z"`

Include the specified explanatory comment identifying PR #1666, commit `675708b13`, and the author timestamp.

Add the pure function:

`effective_since(requested: str | None, until: dt.datetime, days: int) -> dt.datetime`

Its behavior:

1. Parse requested when provided.
2. Otherwise calculate `until - dt.timedelta(days=days)`.
3. Parse the activation constant.
4. Return the maximum of the requested/default lower bound and the activation instant.

Change `main()` to call `effective_since(args.since, until, args.days)`.

Remove the workflow's duplicated `--since "2026-11-29T10:57:57Z" \` argument. Preserve every other workflow argument.

## Required offline tests

Create `tests/session_evidence/test_red_merge_window_anchor.py`.

Test:

- Exact value of `GATE_ACTIVATION_UTC`.
- Earlier explicit requested timestamp clamps to activation.
- Later explicit requested timestamp is preserved.
- Default rolling window clamps to activation.
- Workflow text no longer contains `--since`.

Tests must be offline.

## Non-goals

Do not:

- Change the activation timestamp.
- Change the PR #1839 implementation again.
- Change baseline contents.
- Change required contexts or thresholds.
- Change API calls, retries or pagination.
- Change finding or supersession semantics.
- Change exit codes.
- Modify `check_required_context_drift.py`.
- Modify unrelated PRs.

## Completion boundary

Do not claim passing tests until execution on the corrected repository head. Keep implementing AI session identity NOT_RECORDED. Prompt digest, byte count and Git blob pin are assigned to the local coordinator.
