---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# AI-STD-001 Status Migration Map (EN)

**Work item:** P1-T2 — Process Governance Improvement  
**Source:** AI-STD-001 §4.1, the actual 12 canonical states  
**Target:** Six operational phases; source status remains immutable evidence.

| Exact source state | Target phase | Independent evidence retained |
|---|---|---|
| PROPOSED, ANALYZED, PROMPT_READY | INTAKE | sponsor/Owner; impact analysis; frozen prompt identity, version, hash and base |
| READY | READY | dependencies/contracts and explicit Owner readiness |
| IN_PROGRESS, IMPLEMENTED | ACTIVE | branch/progress; commit, changed-file list and self-check |
| VERIFIED, REVIEWED, INTEGRATION_READY | VALIDATION | exact test evidence; independent review report/dispositions; integration compatibility evidence |
| ACCEPTED | ACCEPTANCE | explicit authorized acceptance decision |
| MERGED, CLOSED | COMPLETE | merge target/SHA and separate closeout/index evidence |

## Non-loss and safety rules

1. Preserve the exact original status string, including suffixes, in source_status. Keep the original status field unchanged during compatibility migration.
2. lifecycle.phase is only a grouping. lifecycle.gates independently records verified, independent_review, integration, owner_acceptance, merge and closeout. A phase never implies a gate passed.
3. VERIFIED, REVIEWED, INTEGRATION_READY, ACCEPTED, MERGED and CLOSED remain distinct checkpoints.
4. BLOCKED and REJECTED are orthogonal markers, not phases. Preserve their reason, responsible party, known timestamp and resolution/disposition evidence. Never infer them.
5. Architecture-decision lifecycle/status remains independent and is out of scope. Owner role definitions, including Owner G's charter, are unchanged.
6. Unknown, missing, ambiguous or unrecognized decorated statuses fail closed and remain unchanged.
7. Migration is additive, idempotent, dry-run by default, backup-first and reversible. Backups are byte-for-byte; rollback restores exact bytes.
8. Never infer missing review, acceptance, integration, merge or closeout evidence. Missing evidence remains NOT RECORDED.

## Six phases

- INTAKE: proposal, analysis and prompt preparation.
- READY: execution prerequisites satisfied.
- ACTIVE: implementation underway or submitted.
- VALIDATION: verification, independent review and integration-readiness checkpoints.
- ACCEPTANCE: authorized acceptance decision.
- COMPLETE: merge and closeout checkpoints.

The migration tool adds lifecycle.phase, lifecycle.source_status, lifecycle.gates and lifecycle.markers without deleting or rewriting historical evidence. The original status remains intact until a separately authorized consumer inventory and cutover.
