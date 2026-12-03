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
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-566 — Work Item manifest schema workflow identity regression guard

## Objective

Add a static regression test that protects the identity and event-trigger coverage of the existing `work-item-manifest-schema` job in `.github/workflows/gates.yml`.

The target job's display name is:

`Work Item manifest schema (read-only baseline)`

The regression test must protect the workflow structure, not change the policy status of the check.

## Required implementation

1. Add `scripts/ci/test_work_item_manifest_schema_workflow.py`.
2. Parse `.github/workflows/gates.yml` as YAML. Use a loader that preserves the GitHub Actions `on` key as a string.
3. Assert that the `work-item-manifest-schema` job exists and retains the exact display name above.
4. Assert that the workflow retains:
   - `pull_request` targeting `main`;
   - `push` targeting `main`;
   - `merge_group` with `checks_requested`.
5. Assert that these workflow triggers do not acquire `paths` or `paths-ignore` filters.
6. Include mutation/regression cases proving the test rejects a missing or renamed job, a changed display name, removed event coverage, and introduced path filters.
7. Insert the test step in `.github/workflows/gates.yml` after `Test the stage-2 proposal applier` and before `Enforce manifest schema and legacy ratchet`.

## Boundaries

- Do not promote this check to a required status context.
- Do not modify branch protection, required-context inventories, protection fingerprints, or PR-GOVERNANCE-001.
- Do not modify AID-2026-550 or AID-2026-545.
- Do not change the manifest schema checker, its baseline, or its ratchet behavior.
- Do not claim that the current main schema check is green. PR #1924 must merge first, and the main check must pass before this hardening PR is merged.
- Keep the target check non-required. A separate future promotion decision requires ten consecutive successful main push runs spanning at least 24 hours, with no missing, cancelled, skipped, or failed target check.

## Verification

Run:

`python3 scripts/ci/test_work_item_manifest_schema_workflow.py -v`

Also run the existing manifest schema validation and applicable repository CI checks against the exact PR head. Record exact base/head revisions and actual results. Do not report unrun commands as passing.

## Completion constraints

The change is limited to the workflow insertion, the new static test, and the AID-2026-566 work-item records. Preserve the existing workflow job and check identity. The PR must be reviewed against its exact head before merge.
