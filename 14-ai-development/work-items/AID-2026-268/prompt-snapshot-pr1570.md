---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-268/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "Reconstructed public-facing snapshot of the corrected PR #1570 prompt. It is not the original prompt file or a byte-for-byte transport export."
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
    canonical_scope: "Reconstructed prompt snapshot for the PR #1570 evidence review"
    canonical_scope_id: "ai-development/aid-2026-268-pr1570-prompt-snapshot"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "sentinel"
      - "ledger"
      - "PR-1570"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Reconstructed prompt snapshot — PR #1570

## Provenance notice

This file is a reconstructed, public-facing representation of the corrected prompt submitted as `298-1570-corrected.md`.

It is not the original prompt file, not a byte-for-byte copy, and not a transport capture. The original corrected prompt was reported by the operator as 3699 bytes. This reconstruction must not be represented as having that original byte length or original SHA-256.

The earlier prompt `297-1570-wrong-workitem.md` and its response are excluded from this snapshot because the work-item attribution in that exchange relied on a stale diff and was withdrawn.

## Reconstructed task

Review PR #1570 and issue a corrected governance ruling based on the current PR facts.

PR title:

`fix(ci): recognise the AID-2026-261 absent-prompt sentinel and repair the ledger sha`

The PR concerns manifest blob-pin verification. Its reported substantive changes are:

1. Add recognition for the AID-2026-261 absent-prompt sentinel, whose representation is an all-zero SHA-256 value with a zero byte count.
2. Correct the ledger `repin_commit` from `6045af65`, which is present only on an unmerged branch, to `2ab66153`, the commit that actually introduced the transition through PR #1512.
3. Add 18 tests.

Determine the truthful work-item attribution for this PR using the AID-2026-268 blob-pin verification scope. Do not reuse evidence whose own scope explicitly excludes the sentinel repair.

The relevant contract issue is #1350. The PR should declare its relationship to that issue without adding a closing keyword unless closing the issue is an intended and separately authorized outcome.

## Required governance decisions

- Select AID-2026-268 as the work-item attribution for the blob-pin sentinel and ledger repair.
- Associate the PR with Issue #1350.
- Do not add `Closes #1350`, `Fixes #1350`, or `Resolves #1350`.
- Require a new session-evidence record for this PR-specific AI session.
- Require a corresponding manifest `session_evidence` entry that points to the new evidence file and prompt snapshot.
- Keep the record bounded to PR #1570; do not claim coverage of unrelated repository changes.
- Do not claim that all 22 CI checks passed or that Issue #1350 is closed.

## Evidence and execution boundary

The execution side, not the AI session, performs Git fetches, diff inspection, repository writes, commits, CI runs, and GraphQL queries. The AI may assess facts supplied by the operator and author governance/evidence text, but must not claim to have executed those mechanical actions.

The checker result supplied for this task is:

`manifests=178 pins=322 ok=322 mismatch=0 path_missing=0`

with reported exit status `0`, for:

`python scripts/ci/check_manifest_blob_pins.py --commit 262def8f`

Treat this as an operator-reported measurement, not an independently reproduced result.

The final evidence must distinguish that measurement from exact-head CI acceptance, independent review, merge, and post-merge verification.
