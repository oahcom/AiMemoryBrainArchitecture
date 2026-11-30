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
        - "14-ai-development/work-items/AID-2026-419/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot assembled from the task declaration supplied for AID-2026-419. Complete-file digest, byte count and Git blob identity require local computation."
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
    canonical_scope: "AID-2026-419 prompt snapshot containing the task declaration supplied for PR #1677."
    canonical_scope_id: "ai-development/aid-2026-419-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-419"
      - "prompt snapshot"
      - "PR #1677"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

AID-2026-419 registers the work item and session evidence for PR #1677, which corrects path claim extraction in scripts/ci/check_pr_body_path_claims.py so that Markdown backticks, full-width punctuation and HTML line-break separators no longer merge several repository paths into one claim. The change replaces a permissive path-component blacklist with an explicit filename character allowlist and adds six regression tests to scripts/ci/test_check_pr_body_path_claims.py. Local verification in scripts/ci reported Ran 19 tests and OK.

The deliverables are: the AID-2026-419 manifest, its session-evidence record, its evidence record, the prompt snapshot, one INDEX registration row, and the corrected PR #1677 body. The PR body must declare Work Item ID AID-2026-419, AI-assisted work YES, a PR-level Session evidence reference to the session-evidence record, and a per-Issue row that records Issue #1674 as LEGACY_UNDECLARED with N/A because that Issue was created before the session-evidence effective time and carries no declaration.

The record must not assert CI success, independent review, Owner acceptance or merge. Every prompt pin is emitted as a placeholder and filled locally after the snapshot bytes exist.
