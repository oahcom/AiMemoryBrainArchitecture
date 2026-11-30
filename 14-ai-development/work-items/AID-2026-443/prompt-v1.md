---
document_metadata:
  domain: ai-development
  role: reference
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
        - "14-ai-development/work-items/AID-2026-443/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This file preserves the implementation task text. Adding this document_metadata front-matter changes the file bytes; the corresponding manifest digest, byte count, and Git blob identity must be measured again after the final file is written."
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
    canonical_scope: "Reference snapshot of the Owner-authorized implementation prompt for the AID-2026-443 repair of Issue #1655."
    canonical_scope_id: "ai-development/aid-2026-438-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-443"
      - "executed prompt snapshot"
      - "Issue #1655 repair instructions"
      - "canonical evidence path rules"
      - "path-only validation requirements"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-443 — executed prompt snapshot

Repair Issue #1655 in `scripts/ci/check_manifest_blob_pins.py`.

A declared `session_evidence[*].executed_prompt_snapshot_file` must not escape validation merely because both `executed_prompt_sha256` and `executed_prompt_bytes` are absent.

Apply the repository's canonical evidence-path rules: reject absolute paths, URL schemes, backslashes, percent encoding, empty segments, `.` and `..` segments, and noncanonical paths. Resolve accepted paths against the audited commit's tree with exact Git path casing.

A missing snapshot is permitted only when the record explicitly declares `executed_prompt_provenance` as `NOT_VERIFIED` or `NOT_AVAILABLE` and `session_reference_status` as `NOT_RECORDED`. A missing path with absent provenance/status, `VERIFIED` provenance, or `RECORDED` session status must fail closed. An existing path without digest metadata remains valid and must be checked for existence, not content equality.

Preserve `is_absent_prompt_snapshot_sentinel` and its exact AID-2026-261 manifest/path/digest/byte-count predicate unchanged. Do not modify AID-2026-261, the manifest blob-pin baseline, or the manifest pin ledger.

Add real temporary-Git-repository regression tests for an ordinary dangling path without digest fields, `../` traversal, an absolute path, a missing path outside work-items, case mismatch, an existing path without digest fields, and missing paths with VERIFIED, RECORDED, or absent provenance. Ensure each new finding is represented by a stable `Finding` that `failure_set_diff` can normalize. Verify base-relative behavior: the existing AID-2026-261 declaration is tolerated on the base side, while new unsafe candidate declarations are reported.

Do not claim execution, independent review, or Owner acceptance that has not occurred.
