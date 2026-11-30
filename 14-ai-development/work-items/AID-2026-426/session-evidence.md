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
        - "14-ai-development/work-items/AID-2026-426/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; repository application and execution are pending."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-426"
      - "manifest base-pointer checker"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This document records the authoring and implementation instructions for AID-2026-426.

The task addresses a repository-identity comparison defect in the manifest base-pointer checker.

## Actual AI input

The supplied task included:

- Exact base commit 430cd6f730f2c92f1afc5ccfa794f13992f27a54.
- Measured case-sensitive normalization behavior.
- End-to-end missing-object and non-ancestor bypass reproductions.
- The complete-object-database workflow context.
- The existing AID attribution constraints.
- The requirement to preserve baseline, exit-code, and external-repository semantics.

## AI-visible output

The authored design includes:

- A case-insensitive self-repository predicate.
- Idempotent repeated `.git` suffix removal.
- Two comparison-site substitutions.
- Regression tests for case variants, mapping declarations, URLs, doubled suffixes, base-tree declarations, baseline behavior, and external repository controls.
- A new AID-2026-426 work-item record.

## Nine session identity fields

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | Empty list; no tracking issue was supplied |
| `implementing_ai_session` | `NOT_RECORDED` |
| `executed_prompt_snapshot_file` | `14-ai-development/work-items/AID-2026-426/prompt-v1.md` |
| `executed_prompt_sha256` | `9211b2b97095caa5ee1f41326ccc05569d69368ce6dab202b9ccf46f56c9f8da` |
| `executed_prompt_bytes` | `4561` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `NOT_RECORDED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-426/session-evidence.md` |

## Execution boundary

- Repository application: NOT_RECORDED.
- Local tests: NOT_RUN.
- CI: NOT_RUN.
- Pull request: PENDING.
- Independent review: NOT_ASSIGNED.
- Owner acceptance: NOT_ASSIGNED.
- Merge commit: NOT_RECORDED.
