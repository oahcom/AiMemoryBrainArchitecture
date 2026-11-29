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
        - "14-ai-development/work-items/AID-2026-381/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Session Evidence structure is aligned to the repository validator; exact-head validation is pending."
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
    canonical_scope: "Implementation-session identity, actual input/output provenance, and validation record for AID-2026-381."
    canonical_scope_id: "ai-development/aid-2026-381-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "merge-group candidate"
      - "session evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

Implementation session for AID-2026-381: close the remaining GAP-03 and GAP-04
clauses that the merged candidate resolver did not yet decide. The session bound
the run environment and every member pull request to the queue record and the
candidate tree.

# Actual AI input

The session received the authoritative specification
(`reply-6b07c97e-081917.md`, lines 11-199) and the nine-point task recorded in
`prompt-v1.md`. It received the current `origin/main` tree, in which
`scripts/governance/merge_group/candidate.py` and `tests/merge_group/` already
exist from the first round, and it was asked for the deltas, the regression
cases, the two workflow integrations and a pull request.

# AI-visible output

- `scripts/governance/merge_group/candidate.py`: branch-scoped
  `mergeQueue(branch: $branch)` reads, `_branch_from_ref`,
  `_require_run_environment`, `_load_members` with state/base/head/body binding,
  and per-member `body_sha256`.
- `scripts/governance/session_evidence/validate.py`: member `base_ref`
  agreement, per-member body digest check, `open` state check, and
  `head_sha`/`body_sha256` on every member verdict line.
- `.github/workflows/session-evidence.yml` and
  `.github/workflows/bilingual-docs.yml`: `MERGE_GROUP_BASE_REF` and
  `MERGE_GROUP_HEAD_REF` passed to the shared resolver.
- `tests/merge_group/`: eight new resolver cases and three new validator cases.

# Scope of this record

This record states what the session was asked and what it produced. It does not
assert that the evidence is authentic, complete, or produced by the model it
names; the session-evidence gate proves only that the declared files exist in the
candidate tree and that their bytes are unchanged.
