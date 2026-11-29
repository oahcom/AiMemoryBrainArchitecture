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
        - "14-ai-development/work-items/AID-2026-382/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every number below was produced in this working tree by the quoted command; no CI result or merge SHA is claimed."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Execution and audit evidence for the AID-2026-382 merge-group member binding."
    canonical_scope_id: "ai-development/aid-2026-382-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "merge-group candidate"
      - "GAP-03"
      - "GAP-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# What this work item closes

`reply-6b07c97e-081917.md` lines 11-199 (GAP-03 / GAP-04). The first round
(PR #1519) landed the shared resolver, the candidate tree and the per-member
verdict path. Three clauses were still open and are closed here:

| Clause | Line | Gap before this work | Change |
|---|---:|---|---|
| Queue read is branch-scoped | 130 | `mergeQueue { … }` read the default branch's queue | `mergeQueue(branch: $branch)` with the branch taken from `merge_group.base_ref` |
| Run environment equals the event | 114-117 | no check | `GITHUB_SHA == merge_group.head_sha` and `GITHUB_REF == merge_group.head_ref`, else INCOMPLETE |
| Each member PR is re-read and bound | 172-179 | body only | state must be `open`, `base.ref` must equal `merge_group.base_ref` (else VIOLATION), `head.sha` must equal the queue `headRefOid`, unreadable body is INCOMPLETE |
| Per-PR record | 179 | number + status | `head_sha` and `body_sha256` on every member line; digest re-checked by the validator |

# Files changed

- `scripts/governance/merge_group/candidate.py` — `_QUERY` branch variable,
  `_queue_snapshot`/`_stable_queue_snapshot` take the branch, new
  `_branch_from_ref` and `_require_run_environment`, `_load_member_bodies`
  replaced by `_load_members`, `VIOLATION:`/`INCOMPLETE:` stderr prefixes.
- `scripts/governance/session_evidence/validate.py` — `base_ref` agreement,
  per-member body digest check, `open` state check, `_member_fingerprint`, and
  `head=`/`body_sha256=` on every member summary line.
- `.github/workflows/session-evidence.yml`, `.github/workflows/bilingual-docs.yml`
  — `MERGE_GROUP_BASE_REF` and `MERGE_GROUP_HEAD_REF` exported to the resolver.
- `tests/merge_group/test_candidate.py` — 8 new cases (branch-scoped read, both
  environment mismatches, missing `base_ref`, closed member, base mismatch,
  moved head, unreadable body, per-member digest record).
- `tests/merge_group/test_validate_integration.py` — 3 new cases (body digest
  mismatch, `base_ref` mismatch, summary records head and digest) plus `state`
  and `base` on the fake PR responses.

# Case table (input → expected → actual)

| # | Input | Expected | Actual |
|---:|---|---|---|
| 1 | two members, environment consistent | exit 0, document records `base_ref`, per-member `head_sha`/`body_sha256` | pass |
| 2 | `GITHUB_SHA` = member head | exit 2, `GITHUB_SHA does not equal` | pass |
| 3 | `GITHUB_REF` = another queue ref | exit 2, `GITHUB_REF does not equal` | pass |
| 4 | `MERGE_GROUP_BASE_REF` empty | exit 2, no GraphQL call | pass |
| 5 | member PR `state: closed` | exit 2, `is no longer open` | pass |
| 6 | member PR `base.ref: release/1.x` | exit 1, `VIOLATION: PR_BASE_MISMATCH` | pass |
| 7 | member PR head = `HEAD_3`, queue head = `HEAD_2` | exit 2, `head changed after the queue snapshot` | pass |
| 8 | member PR `body: null` | exit 2, `body is unreadable` | pass |
| 9 | member JSON `body_sha256` wrong | exit 2, `does not match the resolved body digest`, zero member checks | pass |
| 10 | member JSON `base_ref: release/1.x`, event `refs/heads/main` | exit 2, `base_ref does not match` | pass |
| 11 | valid two-member candidate | exit 0, `PR #101: PRESENT: head=… body_sha256=…` | pass |

The pre-existing 30 cases (relations, pagination, empty set, tail membership,
duplicate PR, single-body failure → VIOLATION, single-PR path) stay green.

# Test output

```
python -m unittest discover -s tests/merge_group -p "test_*.py" -v
...
Ran 41 tests in 0.095s

OK
```

# Validation run in this working tree

| Command | Result |
|---|---|
| `python -m unittest discover -s tests/session_evidence -p "test_*.py"` | exit 0 |
| `python scripts/check_session_evidence_workflow_shape.py` | `SESSION EVIDENCE WORKFLOW SHAPE: PASS` |
| `python scripts/ci/check_test_reachability.py` | 87/87 reachable, 28 gate scripts, 2 baselined |
| `python scripts/ci/check_line_endings.py` | 2152 files, 0 violations |

# Not claimed

No CI result, merge SHA, Owner acceptance or independent review is asserted.
`implementing_ai_session` is `NOT_RECORDED`. The `gates.yml` and
`document-management.yml` workflows are untouched, as are branch protection,
required contexts and the merge-queue configuration.
