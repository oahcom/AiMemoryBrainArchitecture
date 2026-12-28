---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/replay-parity-pr-4919-20261228.md"
    en: "docs/en/14-ai-development/reports/replay-parity-pr-4919-20261228.md"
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
        - "14-ai-development/reports/replay-parity-pr-4919-20261228.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-28"
      last_verification_note: "PR #4919（d65ce750ac62）零漂移组合重放对齐记录：唯一冲突路径 .github/PULL_REQUEST_TEMPLATE.md 已恢复为 #4919 之前的 blob，使组合净差异可干净合入 origin/main。"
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
    canonical_scope: "PR #4919 相对 origin/main 的零漂移组合重放对齐核验记录。"
    canonical_scope_id: "ai-development/replay-parity-pr-4919-20261228"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-4919"
      - "release-2026-12-28"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# 零漂移组合重放对齐核验 — PR #4919（2026-12-28）

- **源提交**：PR `#4919`（`d65ce750ac62494c2b76748b61048cbd9a7b00f9`，父提交 `7817b495f9527c6686ce0b511bc63b18cc5af3cf`）
- **目标 Main 基线**：`origin/main`（`557d1ed4f17c56a993722c3954a088a8f7f6d6ca`）
- **发布基线**：`release/2026-12-28`（`0c130bd062746690b8c3f95b6c992508071657be`）
- **组合声明**：`Aimba-Combine-With-Commit: d65ce750ac62494c2b76748b61048cbd9a7b00f9`

## 实测事实

- `git merge-base --is-ancestor d65ce750ac62494c2b76748b61048cbd9a7b00f9 origin/main` 退出码 `1`（未按 SHA 落在 main 上）；对 `origin/release/2026-12-28` 的同一检查退出码 `0`。
- `git merge-tree --write-tree --merge-base=7817b495f9527c6686ce0b511bc63b18cc5af3cf origin/main d65ce750ac62494c2b76748b61048cbd9a7b00f9` 退出码 `1`，唯一内容冲突路径为 `.github/PULL_REQUEST_TEMPLATE.md`（base `43f28467ba289cacf588d4a63a14e621a0e5876c`，main `f0a1d8c97794e70f2c57f24ac924bcb2c031a486`，源 `5a062951422b7ad367b87388d6665c33042c983e`）。
- 源提交对该文件为 3 行新增 / 3 行删除；main 的模板尚未包含 #4900 的审查证据段，故无法干净重放。
- 归并载体将该文件恢复为 #4919 之前的 blob `43f28467ba289cacf588d4a63a14e621a0e5876c`；组合净差异不再包含模板改动，合入 main 时保留 main 的 blob `f0a1d8c97794e70f2c57f24ac924bcb2c031a486`（对源内容零漂移）。
- 变更仅限三份重放对齐核验记录镜像；不涉及规范契约、源码或 CI。
