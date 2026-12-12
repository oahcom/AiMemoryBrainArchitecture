---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1227/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #4067 (AID-2027-1227)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4067 (AID-2027-1227)."
    canonical_scope_id: "ai-development/aid-2027-1227-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "repository-hygiene"
      - "push-before"
      - "issue-4067"
      - "aid-2027-1227"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1227 (Issue #4067)

## Executed Instruction

Fix the P0 release-train blocker in `.github/workflows/repository-hygiene.yml` lines 35–55 (`Resolve effective push before SHA`, `id: push-before`): inject `EVENT_FORCED`, `REF_NAME`, and `HEAD_SHA` so that `release-staging/*` pushes with `github.event.forced == true` or an unreachable `EVENT_BEFORE` fall back to `git merge-base "$TARGET_HEAD" origin/main` (failing closed with `exit 2` if merge-base fails or is empty), while preserving strict fail-closed `exit 2` on `main` and `release/*` when `BEFORE_SHA` is missing or unreachable. Keep all other lines of `.github/workflows/repository-hygiene.yml` untouched to avoid conflicts with PR #4052, add independent regression unit tests in `scripts/ci/test_repository_hygiene_push_before.py`, claim and register Work Item `AID-2027-1227`, and verify all relevant local governance tests pass with zero edits to `crates/**`, `benchmarks/**`, `*.rs`, or `Cargo.*`.
