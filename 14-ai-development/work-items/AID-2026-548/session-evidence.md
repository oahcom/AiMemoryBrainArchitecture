---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "The prompt snapshot is committed in the work-item directory with its LF-normalized measurements. The raw reply remains local; original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-548 Session Evidence

## Session role / use case

IMPLEMENTER and ADJUDICATOR-CHANNEL — repair the class defect where an
advisory checker is red on 100% of pull requests regardless of their content.

This work was performed for repository `oahcom/AiMemoryBrainArchitecture`, on
branch `fix/aid-advisory-const-red`, against base
`main @ fbf3b5076438861f20771a2022d7e5f226f276b2`.

## Actual AI input

The ChatGPT session identifier is:

- `conv_id`: `6b0e60ef-fd80-83ec-8ed0-a6a993b39aa7`
- Account: `acct1`
- Channel: direct session connection, PoW channel

The executed prompt is committed to the repository as
`14-ai-development/work-items/AID-2026-548/prompt-v1.md`.

Committed snapshot measurements, after LF normalization under the
repository's `.gitattributes` rules:

- Size: 6082 bytes
- SHA-256: `30910bf982fe9250d0f34b8f9ea3051a0a889a40d19931f580c4aecd7c6f7f96`
- Git blob: `5826c48374021a51cff58fb83abe7fc1a64ebbbb`

## Evidence that the defect was real before the change

Measured on a clean worktree at `origin/main = 7dd452452` (2026-12-01), the
checker failed on the whole tree with no pull-request context whatsoever:

```text
NEW	STEWARD_UNAUTHORIZED	14-ai-development/reports/262-ac6-b-group-c11-disposition.en.md
NEW	STEWARD_UNAUTHORIZED	14-ai-development/reports/262-ac6-priority-and-exhaustiveness-status.en.md
NEW	STEWARD_UNAUTHORIZED	14-ai-development/reports/262-ac6-r29-c3-c4-correction.en.md
NEW	STEWARD_UNAUTHORIZED	14-ai-development/work-items/AID-2026-490/evidence.md
NEW	STEWARD_UNAUTHORIZED	14-ai-development/work-items/AID-2026-490/prompt-v1.md
NEW	STEWARD_UNAUTHORIZED	14-ai-development/work-items/AID-2026-490/session-evidence.md
EXIT=1
```

The CI job on PR #1877 (job `142201228517`, head `752b7268a`) printed the
same six lines verbatim. Six of six open pull requests carried the red.

## What changed

1. `scripts/ci/check_owner_governance_traceability.py` — the incremental mode
   now scopes **both** sides of the exact-set comparison. `--require-changed`
   filters the findings (as before) and now also restricts the baseline entries
   to the same changed paths, so an untouched backlog can neither fail an
   unrelated pull request nor be reported as stale by it.
2. `.github/workflows/owner-governance-traceability.yml` — pull requests run
   the incremental check against `github.event.pull_request.base.sha`; `push`
   to `main` and `workflow_dispatch` run the full-tree exact-set ratchet.
   No `continue-on-error`, no `paths` filter, no `merge_group` context.
3. `tests/session_evidence/test_check_owner_governance_traceability.py` — three
   offline tests: a new unauthorised steward inside the delta fails, untouched
   existing debt does not, and the full-tree ratchet still reports untouched
   debt.

The baseline file was not modified. Nothing was added to `ALLOWED_STEWARDS`.

## Verification actually performed

- `python -m unittest -v tests/session_evidence/test_check_owner_governance_traceability.py` -> `Ran 25 tests ... OK`, exit 0
- full tree, after the merge with `origin/main`: `PASS 0 findings added, 0 stale`, exit 0
- incremental against `origin/main` on this branch: `PASS 0 findings added, 0 stale`, exit 0
- negative control A: a new governed document carrying
  `steward: "NEG PROBE UNAUTHORIZED DELEGATED OWNER"` in the delta ->
  `NEW	STEWARD_UNAUTHORIZED	14-ai-development/reports/neg-advisory-red-probe.md`, exit 1
- negative control B: repairing a baselined violation
  (`AID-2026-013/evidence.md`) in the delta ->
  `STALE	STEWARD_UNAUTHORIZED	14-ai-development/work-items/AID-2026-013/evidence.md`, exit 1

The negative probe file was never committed to this branch.

## AI-visible output and adjudication

The ChatGPT session adjudicated the four candidate repairs. Verbatim
conclusions:

- `(b)` — scope the pull-request check to the delta and keep the full-tree
  ratchet on `main` pushes. Options `(a)`, `(c)` and `(d)` were rejected.
- Extending the baseline to absorb the six findings is
  `security-through-no-signal` and was refused.
- The two observed steward values (`R29 Authority Maintainer (delegated)`,
  `B-group authority owner (delegated)`) must not enter `ALLOWED_STEWARDS`.
  `(delegated)` is a self-declaration, not authority evidence.
- Do not build an automatic downgrade. Build a mechanically verifiable alarm:
  the same workflow and job failing in five consecutive completed
  `pull_request` runs produces an issue; it never changes a verdict, a
  baseline or a gate level.
- `--require-changed` must not be wired without trimming the baseline scope;
  otherwise every untouched baseline entry becomes `STALE` and the checker
  moves from one constant-red to another.

## Residual risk not removed by this change

- An incremental check is a changed-path check, not a semantic base/head diff:
  touching a file that already carries a baselined violation still reports it.
  That is conservative blocking, not silent tolerance.
- The generic five-consecutive-failure alarm is not implemented here.
- `required-context-audit` is out of scope for this work item; it is being
  repaired separately by AID-2026-542 (#1891).
