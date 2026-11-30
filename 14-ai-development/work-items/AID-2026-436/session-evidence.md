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
        - "14-ai-development/work-items/AID-2026-436/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; local tests are recorded in the manifest, CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-436"
      - "claim authority"
      - "half registration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This document records the authoring session for AID-2026-436. It records the
session identity and the requested scope. It does not claim that CI, independent
review or Owner acceptance has happened.

## Actual AI input

The task supplied the two failing verdicts from PR #1685 and PR #1724, the
eight-step shape of the `GOV-DOC-002 metadata checks` job, the fact that the
steward census step runs with `set +e` and tolerates exit 2, the two
registration authorities and their existing writers, and the constraint not to
touch another pull request's branch, baseline or branch protection.

## AI-visible output

- `scripts/ci/claim_authority.py`: `register`, `resume` and `verify`, with exit
  codes 0/1/2/3/4, composing `claim_work_item_id.py` and `claim_work_item.py`
  instead of reimplementing either atomic step.
- `scripts/ci/test_claim_authority.py`: 16 offline tests over the agreement
  matrix, the exit-code mapping and the CLI guards.
- `scripts/ci/precheck_pr_body.py`: the local preflight now reads both
  authorities, so a ledger entry with no claim ref is a local error.
- `scripts/ci/test_precheck_pr_body.py`: the fixture models both authorities and
  a new case proves the half registration fails.

## Nine session identity fields

implementing_ai_session: ses_dd533c5f1ffe02VdOJH9ZzzSXv

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | Empty list; no tracking Issue was created for this work item |
| `implementing_ai_session` | `ses_dd533c5f1ffe02VdOJH9ZzzSXv` |
| `executed_prompt_snapshot_file` | `14-ai-development/work-items/AID-2026-436/prompt-v1.md` |
| `executed_prompt_sha256` | `9596e761afab68384961a2c3f568f1160f309beb803229e5b3a3d4e4c3ee9b2a` |
| `executed_prompt_bytes` | `4381` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `RECORDED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-436/session-evidence.md` |

The digest and the byte count are the mechanically computed values of the
committed prompt snapshot, not estimates.

## Execution boundary

- Repository application: RECORDED (this branch).
- Local tests: PASS for the two suites named in the manifest.
- CI: NOT_RUN.
- Pull request: #1742 at the authoring head.
- Independent review: NOT_ASSIGNED.
- Owner acceptance: NOT_ASSIGNED.
- Merge commit: NOT_RECORDED.
