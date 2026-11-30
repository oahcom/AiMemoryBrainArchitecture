---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Reconstructed implementation-task snapshot. The original platform-transmitted prompt bytes and provenance are not independently verified. Implementation and test measurements are operator-reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-426 — Restore temporal Issue declaration semantics and record #1341 evidence

## Reconstruction and provenance

This file is a reconstructed, publishable representation of the implementation task. It is not the original platform-transmitted prompt bytes, a raw conversation export, or proof of the exact bytes delivered to the implementing session.

The recorded SHA-256 and Git blob SHA identify this reconstructed file after registration. The original prompt transmission provenance remains `NOT_VERIFIED`. The manifest's `executed_prompt_bytes: 0` means that the original executed-prompt byte count was not captured; it does not mean this reconstructed file is empty.

## Repository and work item

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-426`
- Primary tracking Issue: #1626
- Related evidence Issue: #1341
- Branch: `fix/1626-issue-declaration-time-semantics`
- Base branch: `main`
- Base commit: `430cd6f730f2c92f1afc5ccfa794f13992f27a54`

The work-item ID is reported as secured. The PR number is intentionally left for post-creation registration in the legacy ledger and work-item records.

## Objective

Repair the temporal semantics of Session Evidence Issue declaration validation.

The validator must not infer what an Issue declared at the time a PR first referenced it from the Issue's current body. GitHub REST Issue timeline events do not provide a reliable complete body-edit history, and GraphQL `userContentEdits` exposes edit timestamps and diffs rather than complete historical body snapshots. The implementation must therefore use a fail-closed temporal gate rather than attempt to reconstruct historical bodies by reversing diffs.

For a PR created on or after the configured Session Evidence effective boundary:

1. Determine the earliest matching `cross-referenced` event for that PR in the Issue timeline.
2. Retrieve the Issue's GraphQL `userContentEdits` timestamps through all pages.
3. Verify pagination completeness and the reported `totalCount`.
4. If any Issue body edit occurred at or after the PR's first reference time, including an edit at exactly the same timestamp, return an incomplete-validation result. Do not use the current Issue body to claim that the declaration at reference time was valid.
5. If the timeline reference event or complete edit history cannot be established, fail closed as incomplete.
6. Only when the temporal history is complete and there is no edit at or after the first reference time may the existing Issue declaration status comparison proceed.

For PRs created before the effective boundary, preserve the pre-existing historical validation path. Do not retroactively impose the new temporal metadata requirement on those PRs.

## Required implementation

### A. GraphQL access and temporal metadata

In `scripts/governance/session_evidence/validate.py`:

1. Add `gh_graphql(query, variables)` using the repository's existing API authentication and error-handling conventions.
2. Add `_issue_first_cross_reference_at(repo, issue_number, pr_number)`:
   - Read the Issue timeline.
   - Select matching `cross-referenced` events whose source identifies the requested PR.
   - Return the earliest matching server timestamp.
   - Treat a missing event, malformed event, incomplete response, or API failure as incomplete validation.
3. Add `_issue_user_content_edit_times(repo, issue_number)`:
   - Query GraphQL `repository.issue.userContentEdits`.
   - Read `editedAt` values and `pageInfo`.
   - Follow every page.
   - Validate cursor progression, required fields, and the final number of returned nodes against `totalCount`.
   - Treat GraphQL errors, malformed data, pagination failures, or a count mismatch as incomplete validation.
4. Add `_load_issue_temporal_metadata(...)`:
   - Combine the first-reference timestamp and complete edit timestamps.
   - Identify the earliest edit whose timestamp is greater than or equal to the first-reference timestamp.
   - Return the reference timestamp and the first post-reference edit timestamp, while preserving an explicit completeness signal and source metadata.

Do not attempt to reconstruct prior Issue bodies from GraphQL diffs. Do not treat the current Issue body as a historical snapshot.

### B. Context and record fields

1. Extend `IssueRecord` with:
   - `reference_at`
   - `post_reference_edit_at`
   - `temporal_check_complete`
   - `temporal_check_source`
2. Extend `ValidationContext` with `pr_created_at`.
3. In `_load_context`:
   - Parse the PR creation timestamp.
   - For PRs at or after the effective boundary, load temporal metadata for each related Issue.
   - Preserve the existing historical path for PRs before the effective boundary.
   - Reject a non-text Issue body with fail-closed behavior.
4. Keep timestamps timezone-aware and use the existing timestamp parsing conventions.

### C. Declaration-policy gate

Update `check_03_issue_policy_declarations` so that:

1. When `ctx.pr_created_at >= ctx.effective_at`, every related Issue must have a complete temporal check.
2. An Issue edit at or after its first cross-reference time causes incomplete validation.
3. Missing or incomplete temporal metadata causes incomplete validation.
4. When the temporal gate passes, retain the existing declaration parsing and mapping-status comparison.
5. Do not introduce a new comparison between mapping evidence references and Issue declaration references unless an independently approved policy requires it.
6. Do not let the legacy historical exception bypass the temporal gate for a new PR.

### D. Regression fixtures and tests

Update the Session Evidence test support and tests:

- Extend `make_context` and `install_world` to carry the PR creation timestamp and fake GraphQL behavior.
- Extend `support.make_valid_world` with `pr_reference_at` and `issue_edits` fixture inputs.
- For a new PR, make the fake Issue timeline return a matching `cross-referenced` event.
- Make the fake GraphQL response expose `userContentEdits`, `totalCount`, and pagination metadata.
- Keep the default fixture PR historical so existing historical-path tests do not unexpectedly invoke temporal APIs.
- Update `test_gate_stability` context construction with `pr_number`, `effective_at`, and `pr_created_at`.

The focused temporal regression cases must cover:

1. An edit after the PR's first reference causes incomplete validation.
2. An edit before the PR's first reference does not block the declaration check.
3. A historical PR follows the old path and does not require the new temporal lookup.
4. A GraphQL pagination count mismatch fails closed.
5. A GraphQL error fails closed.

The post-policy missing-declaration regression must continue to reach the ordinary missing-declaration failure when its temporal history is complete and contains no post-reference edit. Its expected failure remains the missing AI-assisted work declaration, not an unrelated temporal failure.

### E. #1341 evidence carrier

Record the Work-item claim uniqueness evidence associated with #1341 without expanding this work item into a new implementation of the uniqueness gate.

The evidence record must distinguish:

- A real PR-event check-run on the PR head SHA, as reported by the operator.
- The operator-reported local results of 28 tests in `scripts/ci/test_work_item_uniqueness.py` and 13 tests in `scripts/ci/test_work_item_claims.py`.
- The absence of a real `merge_group` workflow run/check-run in the repository environment.
- The fact that the merge queue is not enabled.

Because no real merge-group candidate exists in this environment, the merge-group check-run disposition is `NOT_APPLICABLE_ENVIRONMENT`. It is not a passing merge-group check, a synthetic check-run, or proof that merge-group execution occurred.

Do not invent a merge-group SHA, workflow run, check-run ID, or hosted result.

## Acceptance criteria

- AC1: A new PR's Issue declaration is evaluated only after the first matching cross-reference time and complete Issue edit history have been established.
- AC2: An Issue edit at or after the first cross-reference time causes incomplete validation.
- AC3: Missing timeline evidence, GraphQL errors, incomplete pagination, malformed timestamps, and `totalCount` mismatches fail closed.
- AC4: A complete history with no edit at or after the first reference time permits the existing declaration-status comparison to run.
- AC5: Historical PRs before the effective boundary retain the previous validation path.
- AC6: A post-policy PR with complete temporal metadata and no post-reference edit still reaches the normal missing-declaration check when its Issue declaration is absent.
- AC7: The Session Evidence local suite reports 158 tests passing, as operator-reported.
- AC8: The merge-group local suite reports 43 tests passing, as operator-reported.
- AC9: The #1341 evidence carrier records the PR-event check-run and the 28/13 local test results as operator-reported evidence, without claiming an actual merge-group run.
- AC10: The #1341 merge-group check-run is explicitly classified `NOT_APPLICABLE_ENVIRONMENT` because the merge queue is not enabled and the repository has zero merge-group workflow runs.
- AC11: No workflow topology, blob-pin semantics, or unrelated Session Evidence validation behavior is changed.

## Scope boundary

### In scope

- `scripts/governance/session_evidence/validate.py` temporal Issue metadata access and fail-closed gate.
- `tests/session_evidence/test_validate.py` temporal regression coverage and fixture integration.
- `tests/session_evidence/support.py` timeline and GraphQL fake behavior.
- `tests/session_evidence/test_gate_stability.py` context compatibility.
- The AID-2026-426 work-item prompt, manifest, session evidence, and INDEX registration.
- Recording the #1341 PR-event and local test evidence, with the merge-group environment limitation stated explicitly.

### Out of scope

- Any workflow topology, trigger, job, or required-check change.
- Any branch-protection or ruleset change.
- Any blob-pin checker, baseline, declaration, or semantic change.
- Any implementation rewrite of the Work-item claim uniqueness gate.
- Any synthetic merge-group event, check-run, candidate SHA, or fabricated hosted evidence.
- Reconstructing historical Issue bodies by reversing GraphQL diffs.
- Changing Issue declaration syntax or broadening the historical exception.
- Changing unrelated Session Evidence checks.
- Claiming independent review, CI success, merge, or Owner acceptance without evidence.

## Supplied implementation and execution facts

The operator reports that the implementation is present in the local working tree:

- `gh_graphql(query, variables)` is implemented.
- REST timeline lookup identifies the earliest matching `cross-referenced` event.
- GraphQL `userContentEdits` is fully paginated and its `totalCount` is checked.
- `IssueRecord` and `ValidationContext` carry the temporal fields described above.
- New PRs require complete temporal metadata; an edit at or after the first reference time fails closed.
- Historical PRs retain the old path.
- Non-text Issue bodies fail closed.
- The test fixtures provide timeline and GraphQL fakes.
- Five temporal regression tests were added.
- The test stability fixture now supplies the additional context fields.

Operator-reported local test results:
