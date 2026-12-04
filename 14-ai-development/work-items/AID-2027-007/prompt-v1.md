---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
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
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-04"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-007 Prompt v1 - Re-pin the DM-14 historical-archive baseline

## Task given to the executing session

Repository: `oahcom/AiMemoryBrainArchitecture`. Base branch `main`, base commit
`1e65bf10be90943bad25baf724d43ee896d08634`.

Goal: clear the `GOV-DOC-002 metadata checks` failure that main carries
(`DM-14 categorized_scopes 'historical-archive' baseline is stale: 2
document(s) now match`), register this repair as a governed work item, and
leave the two governance registers that the repair touches
(`00-governance/document-scope-registry.yaml` and, only if the hook is due,
`scripts/ci/config/base-health-allowlist.yaml`) in a state the repository's own
gates accept.

Constraints stated to the session:

- Do not change any checker's decision logic. The only permitted edits are the
  pin values in `00-governance/document-scope-registry.yaml` (produced by the
  repository's own `--pin` path) and, when a context is genuinely green again,
  the expiry of its dated exemption in
  `scripts/ci/config/base-health-allowlist.yaml`.
- Do not add a new exemption and do not widen an existing one.
- Re-pin through the shipped tool
  (`python -X utf8 scripts/check_document_management.py --list-missing --json
  --pin HEAD`) and run it twice; the second run must report no failure.
- Register the work item with the canonical three files (`manifest.yaml`,
  `prompt-v1.md`, `session-evidence.md`) and one `INDEX.md` row, using the
  field names the newest committed manifest actually carries.
- Report measured results only. A red that is not caused by this change is
  reported, not papered over.

## What the session was told about the red

Measured on `main` before the change:

- `GOV-DOC-002`: `FAIL: 1 error(s)` with exactly one error, the stale
  `historical-archive` membership.
- `Repository hygiene (hard gate)`: the index-membership defect named in the
  earlier triage (`directory present, no index entry:
  14-ai-development/work-items/AID-2026-967`) is already repaired on the
  current base; `directories=412 linked=412`. The job still fails for two other
  reasons that this change does not touch (measured, see
  `session-evidence.md`).
