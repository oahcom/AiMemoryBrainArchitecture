---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/replay-parity-pr-4216-20261227.md"
    en: "docs/en/14-ai-development/reports/replay-parity-pr-4216-20261227.md"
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
        - "14-ai-development/reports/replay-parity-pr-4216-20261227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "PR #4216（5a000e940b99）零漂移组合重放对齐记录：3 个冲突路径在 origin/main 与 release/2026-12-27 间均具有精确 (mode, blob_oid) 对齐。"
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
    canonical_scope: "PR #4216 相对 origin/main 的零漂移组合重放对齐核验记录。"
    canonical_scope_id: "ai-development/replay-parity-pr-4216-20261227"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-pr"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 零漂移组合重放对齐核验 — PR #4216（2026-12-27）

- **源提交**：PR `#4216`（`5a000e940b99cb4f5c9eb5d5e4807b429bd815b6`，父提交 `c07c3acda79ea395aec0c7f7f6b51e9dc1704f59`）
- **目标 Main 基线**：`origin/main`（`c44baccb30642f1b17e3bf8bd81142e51f2e2375`）
- **发布基线**：`release/2026-12-27`（`23f8733e924451ce7f54b2dfbc985272b63ca115`）
- **组合声明**：`Aimba-Combine-With-Commit: 5a000e940b99cb4f5c9eb5d5e4807b429bd815b6`

## 实测事实

- `git merge-tree --write-tree --merge-base=5a000e940b99cb4f5c9eb5d5e4807b429bd815b6^ origin/main 5a000e940b99cb4f5c9eb5d5e4807b429bd815b6` 退出码 `1`，共 `3` 个内容冲突路径：`05-memory-runtime/working-set-and-cache.md`、`docs/en/05-memory-runtime/working-set-and-cache.md`、`docs/zh-CN/05-memory-runtime/working-set-and-cache.md`。
- 该 3 个路径在 `origin/main` 与 `release/2026-12-27` 间具有精确 `(mode, blob_oid)` 对齐：
  - `05-memory-runtime/working-set-and-cache.md`：`a8044f2f8bca6a0bc4ac730002b24833362d5f93`
  - `docs/en/05-memory-runtime/working-set-and-cache.md`：`c0f506f4a06256508d8dc67a819b4e601a93645f`
  - `docs/zh-CN/05-memory-runtime/working-set-and-cache.md`：`f77ec6913fdd0eef34fbc4385a8eba2153de0f2d`
- `git diff --quiet origin/main origin/release/2026-12-27 -- <上述 3 路径>` 退出码 `0`。
- 因此对齐回退可将全部冲突路径解析为 main 侧 blob，源内容的组合净差异为零漂移。
