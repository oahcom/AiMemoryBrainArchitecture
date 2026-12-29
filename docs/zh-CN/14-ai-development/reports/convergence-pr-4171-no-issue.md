---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4171-no-issue.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4171-no-issue.md"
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
        - "14-ai-development/reports/convergence-pr-4171-no-issue.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Non-retroactive Schema V2 combine convergence verification for PR #4171 (b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf) onto origin/main (35c6b4349110): REAL_ORI=0; 5 conflicted paths (2 retired workflows absent on origin/main; 3 paths superseded on origin/main by 7048588207 and d6a93da9b1); 21 non-conflicted paths cleanly replayable."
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
    canonical_scope: "Combine replay convergence verification record for PR #4171 (no-issue-required) onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-4171-no-issue"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4171"
      - "no-issue-required"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #4171（no-issue-required）

- **目标历史 PR**：`#4171`（`b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf`）——`ci(security): pin 25 legacy workflow_dispatch workflows to 40-char SHAs (PR-2) (#4171)`
- **关联 Issue**：`NONE（no-issue-required）`
- **解除下游 missing_ancestor 阻塞 PR**：`#3972`
- **核验基线**：`origin/main` @ `35c6b4349110`，`origin/release/2026-12-29` @ `1c03425c2fdd`
- **真实隔离核查**：`REAL_ORI=0`（仅因历史 `cherry_pick_conflict_after_main_hotfix` 被逐出，零 `aimba-owner-reject-isolation` 标记）
- **冲突与覆盖审计**：5 个冲突路径（2 个已退役工作流在 origin/main 上已移除；其余 3 个路径已由 origin/main 上更新提交 7048588207 与 d6a93da9b1 覆盖）；其余 21 个非冲突路径可干净回放。
- **改动范围**：仅新增三语核验记录文档（`0` 业务/CI/生产代码改动，`0` `crates/**` 变更）。
