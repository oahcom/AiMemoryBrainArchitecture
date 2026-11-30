---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-469/manifest.yaml"
        - "#1851"
        - "#1856"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "本文件记录 AID-2026-469 六轮投递的任务约束、修正要求、最终实现事实及交付边界；字节数、SHA-256 与 Git blob SHA 使用占位符，须在最终落盘后机械计算。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "本文件记录 AID-2026-469 六轮投递的任务约束、修正要求、实测事实及最终交付边界。"
    canonical_scope_id: "ai-development/aid-2026-469-prompt-v1-snapshot"
    canonical_scope_keywords:
      - "AID-2026-469"
      - "merge-group-payload"
      - "prompt"
      - "session"
      - "merge_group-fallback"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Prompt snapshot — AID-2026-469

## Task objective

Add a fail-closed CI checker to `oahcom/AiMemoryBrainArchitecture` that detects workflow dependencies on pull-request-only payload fields when the workflow is also scheduled for GitHub `merge_group` events.

The `merge_group` event payload does not contain a `pull_request` object. A workflow that reads pull-request-only fields may therefore fail or behave incorrectly when run for a merge-group candidate. The checker must identify such dependencies for platform-required status contexts, report actionable source locations, and support narrowly scoped suppressions and a time-bounded YAML allowlist.

- Work item: `AID-2026-469`
- Tracking Issue: `#1851`
- Pull request: `#1856`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `3d39fdedb59f06a4d7568d8849ee3bcc98b0317f`
- Implementation branch: `feat/2026-12-01-merge-group-payload`
- Implementing session: `6b0da661-934c-83ec-9f35-2c3d6033353c`
- `session_reference_status`: `RECORDED`
- Session role: `IMPLEMENTER`

## Work-item identifier history

The work was initially drafted as `AID-2026-467`. That identifier was already claimed by another session, and the claim was `REFUSED`.

The work item was then advanced to `AID-2026-468`. Its claim was created with an empty `pull_request` value, so it could not be bound to the implementation PR. The claim reference is protected by create-only rules and cannot be deleted or rewritten.

The work item was therefore advanced again and finally adopted as `AID-2026-469`. The final claim is bound to PR #1856. The index must contain only the final AID-2026-469 row and must not retain duplicate rows for AID-2026-467 or AID-2026-468.

## Platform facts and constraints

1. The platform branch protection payload initially measured 19 required status contexts.
2. The current platform branch protection payload contains 22 required status contexts.
3. The three contexts added to the original 19 are `Required context drift`, `Merge group coverage`, and `Claim authority drift`.
4. The current 22 contexts are:
   - GOV-DOC-001 structural checks
   - Branch freshness vs base
   - audit
   - GOV-DOC-002 metadata checks
   - BMCP protocol index (hard gate)
   - BMCP conformance suite (hard gate)
   - Schema non-empty audit (hard gate)
   - Bilingual docs coverage (ratchet)
   - Rust clippy (hard gate)
   - Repository hygiene (hard gate)
   - Rust format (hard gate)
   - Rust doctests (hard gate)
   - Session Evidence
   - Session Evidence self-test (base)
   - Session Evidence self-test (head)
   - rust-workspace-test
   - Session identity ratchet
   - Work-item claim uniqueness
   - Session identity preflight
   - Required context drift
   - Merge group coverage
   - Claim authority drift
5. The new workflow job's visible name is `Merge group payload dependencies`.
6. The new job is not a platform-required context.
7. This work does not add a required context, modify branch protection, or enable merge queue.
8. The work must not modify any existing workflow, `PR-GOVERNANCE-001.md`, or any existing checker.
9. The governance declaration block is not an authoritative substitute for platform branch protection data.
10. Local validation was performed on Windows with Python 3.12.
11. The final local unit-test command is `python -m unittest discover -s scripts/ci -p 'test_check_merge_group_payload_dependencies.py' -v`.
12. The final local test result is `Ran 32 tests ... OK`.
13. The checker `scripts/ci/check_merge_group_payload_dependencies.py` is finalized at 934 lines.
14. The test file `scripts/ci/test_check_merge_group_payload_dependencies.py` is finalized at 918 lines.

## Six delivery rounds

### p1 — Initial checker and test draft

**Delivered files**

- `scripts/ci/check_merge_group_payload_dependencies.py`
- `scripts/ci/test_check_merge_group_payload_dependencies.py`

**Requirements delivered**

- Define a checker for merge-group payload dependencies.
- Accept the CLI arguments `--repo`, `--branch`, `--workflow-dir`, `--contexts-file`, `--protection-file`, `--offline`, and `--allowlist`.
- Inspect workflow declarations and relevant job/step content for pull-request-only payload dependencies.
- Detect direct PR payload expressions, PR-related GitHub context values, direct pull-request reads, and environment assignments.
- Report the required context, source file, line number, and dependency token.
- Support same-line and same-job `# merge-group: not-supported (<reason>)` suppressions.
- Validate allowlist entries and distinguish expired and stale entries.
- Distinguish `PASS`, `VIOLATION`, and `INCOMPLETE`, with exit codes 0, 1, and 2.
- Reuse the existing protection retrieval retry implementation rather than creating a separate retry policy.
- Provide unit tests for dependency detection, suppression, allowlist behavior, CLI handling, and protection retrieval outcomes.

**Output**

The first checker and test draft was produced. The initial local test run identified three failing test cases. Those failures were carried into the next correction round rather than represented as passing evidence.

### p2 — Correction round after three local test failures

**Delivered files**

- `scripts/ci/check_merge_group_payload_dependencies.py`
- `scripts/ci/test_check_merge_group_payload_dependencies.py`

**Requirements delivered**

- Correct the three failing cases identified by the local Windows test run.
- Preserve the behavior covered by the 23 tests that had already passed.
- Ensure environment assignment detection takes precedence over expression-level detection on the same line.
- Ensure the environment variable token is reported without duplicating the embedded expression token for the same assignment.
- Correct the test's source-line expectation so it is derived from the actual fixture content rather than relying on an incorrect hard-coded line number.
- Retain the existing CLI, fail-closed behavior, suppression rules, allowlist validation, and retry integration.

**Output**

The checker and test files were corrected. The subsequent local run completed with all 26 tests passing:

`Ran 26 tests ... OK`

### p3 — Workflow, allowlist, work-item records, Issue, and PR delivery

**Delivered files**

- `.github/workflows/merge-group-payload-dependencies.yml`
- `scripts/ci/baselines/merge-group-payload-allowlist.txt`
- `14-ai-development/work-items/AID-2026-469/manifest.yaml`
- `14-ai-development/work-items/AID-2026-469/evidence.md`
- `14-ai-development/work-items/AID-2026-469/session-evidence.md`
- `14-ai-development/work-items/AID-2026-469/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md` (one final row only)

**Additional delivery content**

- Tracking Issue title and full body.
- Pull request title and full body.
- Required-check result table placeholder for later exact-Head verification.
- Base SHA, Head SHA, Issue number, PR number, prompt digest, prompt byte count, prompt blob, and required-check table placeholders for mechanical replacement.

**Requirements delivered**

- Add a workflow that runs for the specified PR activity types and `merge_group` `checks_requested`.
- Use `contents: read`, one job named `Merge group payload dependencies`, and a 15-minute timeout.
- Install `PyYAML==6.0.2` before running the unit tests.
- Run the unit-test suite and the live checker.
- Supply `secrets.PROTECTION_FINGERPRINT_TOKEN` through `GITHUB_TOKEN`.
- Capture output in a temporary log, clean it with `trap`, append the summary line to `GITHUB_STEP_SUMMARY`, and propagate the checker exit code through `PIPESTATUS`.
- Keep the allowlist empty and document its required fields, expiry, and stale-entry semantics.
- Record the repository-hygiene path admission deviation without modifying an existing checker.
- Record the platform required contexts and explicitly state that the new job is not a required context.
- Keep GitHub Actions CI, independent review, and Owner acceptance as outstanding rather than claiming completion.

**Output**

The workflow, allowlist, work-item records, index row, Issue content, and PR content were authored for mechanical application by the user-authorized operator. PR #1856 and Issue #1851 are the tracking identifiers. Exact Head SHA and prompt integrity values remain placeholders until mechanically filled and verified.

### p4 — Documentation relationship enumeration correction

**Delivered content**

The documentation relationship enumeration was corrected to use the supported relationship values:

- `implementation`
- `evidence`
- `schema`
- `reference`

No change to the checker behavior or implementation scope was implied by this documentation correction.

### p5 — `||` / ternary merge_group fallback rules and six new tests

**Delivered files**

- `scripts/ci/check_merge_group_payload_dependencies.py`
- `scripts/ci/test_check_merge_group_payload_dependencies.py`
- Updated work-item records describing the finalized rule.

**Requirements delivered**

- Treat a `github.event.pull_request.*` reference as SAFE when it is followed within the same expression by `||` fallback to `github.event.merge_group.*`.
- Treat a ternary expression `condition ? github.event.pull_request.* : github.event.merge_group.*` as SAFE.
- Apply the same-expression fallback behavior to recognized `HEAD_SHA` and `BASE_SHA` environment assignments.
- Exempt only the PR-only token protected by the fallback.
- Continue reporting a separate unprotected PR-only reference even when it appears on the same line as a protected fallback expression.
- Add six tests covering the new fallback behavior and its boundaries.
- Ensure the safe expressions in `required-context-drift.yml` and `claim-authority-drift.yml` do not produce false-positive findings.

**Output**

The checker and tests were updated with the same-expression fallback behavior and six additional tests. The rule was based on the observed expressions in the two named workflows, which are safe under `merge_group`.

### p6 — Invalid YAML fixture correction for ternary fallback test

**Delivered file**

- `scripts/ci/test_check_merge_group_payload_dependencies.py`

**Correction**

The ternary expression contained `: `, which made the test fixture invalid when represented as a YAML plain scalar. The fixture was changed to a YAML block scalar. The expression itself and the intended test assertions were preserved.

**Output**

The fixture parses as valid YAML, and the final local test suite completed with all 32 tests passing.

## Checker contract

1. The CLI accepts `--repo`, `--branch`, `--workflow-dir`, `--contexts-file`, `--protection-file`, `--offline`, and `--allowlist`.
2. The default allowlist path is `scripts/ci/baselines/merge-group-payload-allowlist.txt`.
3. The default allowlist file uses YAML content; the `.txt` extension is required by the existing repository-hygiene new-file admission policy.
4. The checker inspects the workflow/job/step content associated with required contexts for dependencies on payload fields unavailable in `merge_group`.
5. The dependency surface includes `github.event.pull_request`, `github.event.number`, `github.head_ref`, `github.base_ref`, direct pull-request reads, and recognized environment assignments.
6. `PR_BODY`, `PR_NUMBER`, and `PR_TITLE` environment assignments are unsafe.
7. `HEAD_SHA` and `BASE_SHA` environment assignments are unsafe when their expressions depend on PR-specific fields, subject to the recognized same-expression merge_group fallback rule.
8. Environment assignment detection takes precedence over expression matches on the same line.
9. A PR-only `github.event.pull_request.*` reference followed by `||` fallback to `github.event.merge_group.*` within the same expression is SAFE.
10. A ternary expression whose PR-only branch is protected by a `github.event.merge_group.*` alternative is SAFE.
11. Only the PR-only token protected by the recognized fallback is exempt. A separate unprotected PR-only reference on the same line remains a VIOLATION.
12. The same-expression fallback treatment applies to recognized `HEAD_SHA` and `BASE_SHA` assignments.
13. Same-line and same-job suppressions use `# merge-group: not-supported (<reason>)`; the reason must be non-empty.
14. Allowlist entries require `job`, `token`, `reason`, `work_item_id`, and `expires_on`.
15. The expiry date itself remains valid; an entry is expired only after its UTC expiry date.
16. Expired and stale allowlist entries are violations.
17. PASS exits 0, VIOLATION exits 1, and INCOMPLETE exits 2.
18. HTTP 403 with a body containing `rate limit` is retried with 5-second, 15-second, and 45-second backoff; exhaustion is INCOMPLETE.
19. HTTP 401 and HTTP 404 fail immediately with INCOMPLETE.
20. Protection retrieval reuses `check_merge_group_coverage.fetch_with_retry`.
21. Summary output uses the `MERGE GROUP PAYLOAD DEPENDENCIES:` prefix.

## Observed fallback cases and scan result

The fallback rule addresses two observed expressions:

`required-context-drift.yml`:

```text
group: ... github.event.pull_request.head.sha || github.event.merge_group.head_sha
```

`claim-authority-drift.yml`:

```text
group: claim-authority-drift-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha || github.sha }}
```

Both expressions are safe under `merge_group`. The finalized checker produced no finding for either workflow's protected fallback expression.

The platform required-context count is now 22. An offline scan using the 22-context list against the repository's actual workflow files produced:

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 22 violation(s) across 21 context(s)
```

This output is the real checker result under the implemented contract. It is not a defect this work item is tasked to fix. The two fallback workflows above had no finding. The `Merge group payload dependencies` job is not a platform-required context.

## Repository hygiene admission deviation

The originally specified allowlist path was:

`scripts/ci/config/merge-group-payload-allowlist.yaml`

The repository hygiene checker rejected a new file at that path with:

```text
::error::new-file admission violation: no allowlist rule for ...
```

The work-item constraint prohibits modifying existing checkers. The allowlist default was therefore changed to:

`scripts/ci/baselines/merge-group-payload-allowlist.txt`

The `.txt` extension satisfies the existing `scripts/ci/baselines/<name>.txt` admission rule. The file content remains YAML, and the `--allowlist` argument permits an explicit alternative path. This is a path-only deviation; the allowlist schema and validation behavior remain unchanged.

## Files in scope

- `.github/workflows/merge-group-payload-dependencies.yml`
- `scripts/ci/check_merge_group_payload_dependencies.py`
- `scripts/ci/test_check_merge_group_payload_dependencies.py`
- `scripts/ci/baselines/merge-group-payload-allowlist.txt`
- `14-ai-development/work-items/AID-2026-469/manifest.yaml`
- `14-ai-development/work-items/AID-2026-469/evidence.md`
- `14-ai-development/work-items/AID-2026-469/session-evidence.md`
- `14-ai-development/work-items/AID-2026-469/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md` (one final row only)

## Boundaries

- Do not modify any existing workflow.
- Do not modify `14-ai-development/PR-GOVERNANCE-001.md`.
- Do not modify any existing checker.
- Do not add a required status context.
- Do not modify branch protection or rulesets.
- Do not enable or configure merge queue.
- Do not treat the governance declaration block as platform branch protection truth.
- Do not describe local unit tests as GitHub Actions CI success.
- Do not describe the implementing session as independent review or Owner acceptance.
- Do not claim that the PR has merged.
- Do not exempt an entire source line merely because one expression on it has a safe fallback.
- Do not exempt an unprotected PR-only token that appears alongside a protected fallback token.

## Final implementation and verification status

- Checker: `scripts/ci/check_merge_group_payload_dependencies.py`, finalized at 934 lines.
- Tests: `scripts/ci/test_check_merge_group_payload_dependencies.py`, finalized at 918 lines.
- Local test environment: Windows, Python 3.12.
- Local test command: `python -m unittest discover -s scripts/ci -p 'test_check_merge_group_payload_dependencies.py' -v`.
- Local test result: `Ran 32 tests ... OK`.
- Platform required contexts: 22.
- Offline scan with 22 contexts: `VIOLATION 22 violation(s) across 21 context(s)`.
- `required-context-drift.yml`: no finding for its protected fallback expression.
- `claim-authority-drift.yml`: no finding for its protected fallback expression.
- GitHub Actions CI: `NOT_RUN`.
- Exact-Head required checks: `NOT_RUN`; pending exact-Head verification.
- Independent review: `NOT_ASSIGNED`.
- Owner acceptance authority: `NOT_ASSIGNED`.
- Merge status: not claimed.

## Prompt snapshot integrity fields

The following values are intentionally placeholders until the final prompt snapshot is written and mechanically measured:

- Prompt SHA-256: `b0bac924f19da1bb8d2ee2a62ab49102ec9e77842125fdcbb63289dc2166ec37`
- Prompt Git blob SHA: `e256c1ba107f77d68f49ce2e7b8efd5dc82fa5e2`
- Executed prompt byte count: `18924`

Prompt provenance remains `NOT_VERIFIED`.
