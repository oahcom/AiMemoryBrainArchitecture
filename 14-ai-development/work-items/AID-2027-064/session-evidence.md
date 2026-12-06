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
      verification_status: Verified
      last_verified_date: "2026-12-06"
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
---

# Session Evidence — AID-2027-064

## Session role / use case

Execute `Remove legacy 2-arg _exec_members compatibility branch and normalize null PR metadata` on `oahcom/AiMemoryBrainArchitecture` (`release/2026-12-06` @ `8f72263e960dc8bb8272cc297d2d6e3567e1c9ea`), enforcing isolated `repo_dir`/`base_sha`/`head_sha` execution in `_exec_members`, normalizing null `PR_NUMBER`/`PR_BODY` metadata, migrating unit tests to 5-arg isolated calls, and registering the work-item evidence.

implementing_ai_session: 718b3042-74e3-463e-9de7-1bd66895e852

## Actual AI input

- Work Item ID: AID-2027-064
- Title: Remove legacy 2-arg _exec_members compatibility branch and normalize null PR metadata
- Repository: oahcom/AiMemoryBrainArchitecture
- Base Branch: release/2026-12-06
- Base Commit SHA: 8f72263e960dc8bb8272cc297d2d6e3567e1c9ea
- Date: 2026-12-06
- Prompt snapshot path: 14-ai-development/work-items/AID-2027-064/prompt-v1.md
- SHA-256: 17996a569c9a6e4588afb3930d4ab4336b704a31de52a9c38322555cea6b7fe1
- Bytes: 2083
- Git blob: 07396ba79998b5c55f4ddbe63c6bf971723b6171
- PR: #2894
- Related Issue: #2903

## AI-visible output

- Implementation and test files modified (2 files):
  - `scripts/governance/merge_group/candidate.py`
  - `tests/merge_group/test_candidate.py`
- Work-item registration files created/updated (4 files):
  - `14-ai-development/work-items/AID-2027-064/prompt-v1.md`
  - `14-ai-development/work-items/AID-2027-064/session-evidence.md`
  - `14-ai-development/work-items/AID-2027-064/manifest.yaml`
  - `14-ai-development/work-items/INDEX.md`
- Governance and test checks:
  - `pytest tests/merge_group/test_candidate.py`
  - `python3 scripts/ci/check_work_item_manifest_schema.py --workspace`
  - `python3 scripts/ci/check_work_item_documentation_links.py`
  - `python3 scripts/ci/render_work_item_index.py --check`
  - `python3 scripts/check_document_management.py --require-changed`
  - `python3 scripts/check_bilingual_docs.py`
  - `tests/merge_group`: 45/45 PASS
  - `v65` 隔离/fail-closed: 11/11 PASS
  - `check_test_reachability.py`: 153/153 reachable
  - `check_work_item_documentation_links.py`: violations=0
  - `render_work_item_index.py --check`: PASS
  - `check_document_management.py --require-changed`: PASS
  - `check_bilingual_docs.py`: PASS
  - 外部阻塞（按仓库所有者指示本轮忽略）：`GOV-DOC-002` 与 `Work-item claim uniqueness` 因既有失效引用 `refs/heads/aid-claims/AID-2027-020` 与 `refs/heads/aid-claims/AID-2027-063` 阻塞
