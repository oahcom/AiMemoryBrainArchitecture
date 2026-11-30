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
        - "14-ai-development/work-items/AID-2026-449/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Execution measurements are operator-reported; independent reproduction and review are not claimed."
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
    canonical_scope: "Implementation and validation evidence for AID-2026-449."
    canonical_scope_id: "ai-development/aid-2026-449-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-449"
      - "C5_INDEX_PROMPT_PLACEHOLDERS"
      - "INDEX prompt metadata"
      - "candidate Git tree"
      - "regression tests"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Implementation evidence — AID-2026-449

## Identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work Item: `AID-2026-449`
- Related Issue: #1804
- Pull request: NOT_RECORDED
- Branch: `fix/aid-449-index-prompt-placeholders`
- Base branch: `main`
- Base commit: `267733e311cff37c1c852d49343bdabfa1c1b0b0`

## Change summary

The Work Item index contained unresolved prompt metadata placeholders in
the AID-2026-385 and AID-2026-388 rows. The documentation-link checker
did not reject those values.

The correction has two parts:

1. Replace the unresolved INDEX prompt metadata with the measured
   SHA-256 digests and byte counts, and add the corresponding top-level
   `prompt_bytes` fields to the two manifests.
2. Add the candidate-tree-wide checker rule
   `C5_INDEX_PROMPT_PLACEHOLDERS`, with regression coverage.

## Files changed by the implementation

- `14-ai-development/work-items/INDEX.md`
- `14-ai-development/work-items/AID-2026-385/manifest.yaml`
- `14-ai-development/work-items/AID-2026-388/manifest.yaml`
- `scripts/ci/check_work_item_documentation_links.py`
- `scripts/test_check_work_item_documentation_links.py`

The AID-2026-449 registration records are additional documentation for
this change.

## Prompt pin corrections

### AID-2026-385

Operator-supplied measured values:

- SHA-256: `c93589fe20ef5de529c3e0b677d313c288576c9b897de924383d822ef0bbbd4d`
- Git blob: `58de051dbe647259a55099a5d4e6fed01b093f0f`
- Bytes: `5525`

The INDEX row now contains the measured SHA-256 and `5525 bytes`.
The manifest now has top-level `prompt_bytes: 5525`.

### AID-2026-388

Operator-supplied measured values:

- SHA-256: `e3994e46873ea3087646446f77ad5022b698b8fa12f0b0efd50d7c83ca4c0cdb`
- Git blob: `bb40fbe00a0187411c70b7b7fc497ff06a8db3ea`
- Bytes: `9504`

The INDEX row now contains the measured SHA-256 and `9504 bytes`.
The manifest now has top-level `prompt_bytes: 9504`.

## Checker behavior

The checker defines `C5_INDEX_PROMPT_PLACEHOLDERS`.

It scans the candidate Git tree's
`14-ai-development/work-items/INDEX.md` for unresolved values matching
`__PROMPT_[A-Za-z0-9_]+__`.

Each finding reports the INDEX path, line, AID when present, and
placeholder text.

The check is independent of the manifest documentation ratchet. An
unresolved placeholder in an unchanged baseline INDEX is still reported
against the candidate tree and is not grandfathered.

The checker reads INDEX content from the candidate Git tree. It does not
consult the working tree or baseline INDEX content.

A candidate tree without `INDEX.md` returns no C5 findings. This preserves
existing isolated manifest fixtures and treats a tree without the index as
an incomplete fixture or partial repository tree, not as a C5 violation.
Real repository candidate trees are expected to contain the Work Item
index.

## Test evidence — green

The operator reports this execution:
