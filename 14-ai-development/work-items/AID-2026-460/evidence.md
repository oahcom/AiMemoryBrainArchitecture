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
        - "14-ai-development/work-items/AID-2026-460/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Evidence record derived from supplied measurements; post-fix results are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-460"
      - "Issue #1237"
      - "governance traceability evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence inventory

## Repository facts

- The AID-2026-082 owner namespace checker and governance operation traceability checker are out of scope.
- Thirty decision-record documents contain structured approval metadata.
- Four physical decision-record files have no identified tree-internal consumers, representing three canonical identities after mirror deduplication.
- The PR #1325 merge authorization is the supplied positive decision-to-consumer example.
- The steward census is not a consumption record.
- Thirty-nine nonempty approver values use seventeen writing forms.
- Existing metadata validation requires a steward but does not constrain its value.
- New checkers must be invoked from a workflow `run:` step to satisfy test reachability.
- An advisory workflow is permitted without changing the required-context set.

## Second-round measured failures

The first implementation's tests produced four failures because the fixture generator used flat frontmatter. The trusted parser returns metadata only from a nested `document_metadata:` block. Fixtures must use the nested form, and flat-frontmatter exclusion must be tested explicitly.

Document-management validation identified invalid metadata values and shapes. The corrected work-item documents use the supplied schema's actual enums and mapping/sequence structures, including:

- `role: work-record`
- `usage_status: Active`
- `modification_status: Modified`
- `canonical_status: Non-Canonical`
- `canonical_conflict_status: None`
- `normative_status: Informative`
- Mapping-valued `evidence_verification`
- Sequence-valued `evidence_reference`
- Sequence-valued `supersession.supersedes`

Manifest validation identified missing `implementation.files_changed` and `implementation.tests`. Both are included in the corrected manifest.

Repository hygiene requires `review.status: PENDING`, with all nine review fields present.

## Three finding definitions

| Code | Detects | Does not establish |
|---|---|---|
| DECISION_UNCONSUMED | Approved decision-record without a recognized in-tree consumer | Decision correctness |
| APPROVAL_AUTHORITY_UNRESOLVED | Approved record whose approver is not a canonical proxy or an in-tree decision-record reference | Whether external Issue/PR authority was substantively valid |
| STEWARD_UNAUTHORIZED | Duplicate or noncanonical actual frontmatter steward | Whether a document is required to declare a steward |

Numbered external Issue/PR references must remain findings with detail `external authority not verifiable offline`. Their paths are registered in the exact-set baseline.

## Performance requirement

Decision consumers are selected and read once per scan. A path-to-text cache is shared across all decision groups. Decision checking must not recursively enumerate or reread all consumer files for each decision.

## Baseline semantics

The baseline is the exact set of `CODE<TAB>path` findings. New findings and stale baseline entries both fail. `--write-baseline` writes a sorted set and must be byte-idempotent when run repeatedly without tree changes.

The baseline and advisory workflow are existing files and are not replaced by this correction.

## Validation status

Post-fix tests and repository gates have not been executed in this response. No CI pass, merge, independent exact-head review, or Owner acceptance is claimed.
