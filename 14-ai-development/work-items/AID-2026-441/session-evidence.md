---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-441/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record. Local application and test results are operator-reported; CI, independent review, merge and Owner acceptance are not established by this document."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-441"
      - "Issue #1702"
      - "work-item claim uniqueness"
      - "candidate pull request identity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This document records the AI-assisted authoring of AID-2026-441, which tracks the workflow integration repair for the Work-item claim uniqueness gate and Issue #1702.

The task is to ensure that the workflow passes the candidate pull request's actual identity to `scripts/ci/check_work_item_uniqueness.py`, allowing the checker's existing own-claim exemption to distinguish the candidate's own claim from another PR's claim.

The implementing AI session UUID was not supplied in the task evidence available for this record. It is therefore recorded as `NOT_RECORDED`, not inferred from the account, author, or coordinator.

## Actual AI input

The task input included:

- The measured `Work-item claim uniqueness` failure on PR #1733.
- The exact job name, run/job evidence, event type, candidate SHA and ledger diagnostic supplied by the user.
- The executed `run_checker` invocation, which passed `--base`, `--head`, `--registry-ref` and `--remote origin`, but omitted `--pull-request` and `--repository`.
- The checker behavior that its own-claim exemption requires candidate PR number and repository identity.
- The request to repair the workflow wiring rather than change the checker's own-claim semantics.
- The requested pull-request, merge-group and push event handling.
- The requirement to fail closed when merge-group candidate identity is unresolved or ambiguous.
- The requirement for regression tests covering workflow arguments and identity-resolution failure cases.
- The operator's report that the corrected workflow parsed successfully, `git diff --check` was clean, and the uniqueness test suite ran 30 tests successfully.
- The requirement to produce the AID-2026-441 prompt snapshot, manifest, session evidence and INDEX row.

## AI-visible output

The authored work-item deliverables are:

- `14-ai-development/work-items/AID-2026-441/prompt-v1.md`: the task snapshot and acceptance contract.
- `14-ai-development/work-items/AID-2026-441/manifest.yaml`: the work-item scope, evidence, attribution and lifecycle record.
- `14-ai-development/work-items/AID-2026-441/session-evidence.md`: this session evidence record.
- An AID-2026-441 INDEX row.
- A final PR description declaring AID-2026-441, Issue #1702, AI-assisted work and the session-evidence path.

The implementation proposal preserves the checker's own-claim logic and changes the workflow's invocation so the checker receives the candidate identity.

## Nine session identity fields

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | Empty list; Issue #1702 is recorded as `LEGACY_UNDECLARED` because it predates the effective declaration boundary |
| `implementing_ai_session` | `NOT_RECORDED` |
| `executed_prompt_snapshot_file` | `14-ai-development/work-items/AID-2026-441/prompt-v1.md` |
| `executed_prompt_sha256` | `b94a5d282b432c17b26cb040a153d841782166d78c8e8415ad7645982d3a3e2d` |
| `executed_prompt_bytes` | `6972` |
| `executed_prompt_provenance` | `RECONSTRUCTED_SESSION_DESCRIPTION` |
| `session_reference_status` | `RECORDED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-441/session-evidence.md` |

The prompt digest and byte count must be calculated from the exact committed `prompt-v1.md` bytes. They are intentionally not fabricated in this record.

The implementing AI session identifier is not present in the supplied claim record. The claim's `principal` and `actor` values identify the GitHub account that performed the claim operation; they do not establish a ChatGPT session UUID.

## Claim evidence

The applying operator supplied the following successful claim response from `scripts/ci/claim_work_item_id.py claim`:

```json
{
  "candidate_cleanup_status": 204,
  "candidate_ref": "refs/heads/aid-claim-candidates/AID-2026-441-a0f649a926dd",
  "candidate_sha": "575287bb67b5af7ff9f7d20479e67743b4a4f799",
  "claim_commit": "575287bb67b5af7ff9f7d20479e67743b4a4f799",
  "claim_ref": "refs/heads/aid-claims/AID-2026-441",
  "create_status": 201,
  "expires_at": "2026-12-14T07:58:53Z",
  "principal": "oahcom",
  "result": "CLAIMED",
  "work_item_id": "AID-2026-441"
}
```

The supplied claim record binds:

- Work Item ID: `AID-2026-441`
- Tracking Issue: `#1702`
- Source branch: `fix/work-item-uniqueness-claim-identity-20261130`
- Claim ref: `refs/heads/aid-claims/AID-2026-441`
- Claim commit: `575287bb67b5af7ff9f7d20479e67743b4a4f799`
- Claim expiry: `2026-12-14T07:58:53Z`

These claim facts are operator-supplied evidence. This document does not independently assert a live re-read of the remote ref.

## Verification evidence

The applying operator reports:

| Check | Reported result |
|---|---|
| `yaml.safe_load` on `.github/workflows/document-management.yml` | PASS |
| Parsed workflow jobs | `document-management`, `work-item-uniqueness` |
| `work-item-uniqueness` step count | 4 |
| `git diff --check` | Clean |
| `python scripts/ci/test_work_item_uniqueness.py` | 30 tests, OK; exit code 0 |

The reported test result is local operator evidence. It does not establish a successful GitHub Actions run on the eventual PR head or a merge-group candidate.

## Execution boundary

- Work-item claim: REPORTED CLAIMED by the applying operator.
- Workflow and test application: REPORTED APPLIED by the applying operator.
- YAML parse: REPORTED PASS.
- `git diff --check`: REPORTED PASS.
- Uniqueness test suite: REPORTED PASS, 30 tests.
- Exact PR head SHA: NOT_RECORDED.
- GitHub Actions exact-head result: NOT_RECORDED.
- Merge-group execution result: NOT_RECORDED.
- Independent exact-head review: NOT_ASSIGNED.
- Owner acceptance: NOT_ASSIGNED.
- Merge commit: NOT_RECORDED.
