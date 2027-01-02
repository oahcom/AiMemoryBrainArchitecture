---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-parity-wave10b-4937-4938-20270102.md"
    en: "docs/en/14-ai-development/reports/convergence-parity-wave10b-4937-4938-20270102.md"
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
        - "14-ai-development/reports/convergence-parity-wave10b-4937-4938-20270102.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-02"
      last_verification_note: "非追溯 Schema V2 对齐合并验证记录（W10B，#4937, #4938），基线 origin/main（5ba00caac9e9）与 origin/release/2027-01-02（89513463b1e4）：实机 _compute_combined_final_tree 验证 0 冲突、0 漂移（纯新增 AID-2027-1318 3 份文件与本 PR 3 份三语记录），实测 AID-2027-1318/prompt-v1.md（470 字节，SHA-256 ac3999811cf41031106fc6d7941290b7c5546a8544c6f1aafac946ab0ced3e98）与 manifest.yaml 一致，且跨度 span=3 <= MAX_COMBINE_UNIT_COMMITS(6)。"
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
    canonical_scope: "#4937, #4938 在 MAX_COMBINE_UNIT_COMMITS=6 约束下对齐合并重放至 origin/main 的验证记录。"
    canonical_scope_id: "ai-development/convergence-parity-wave10b-4937-4938-20270102"
    canonical_scope_keywords:
      - "convergence-verification"
      - "parity-combine"
      - "wave-10b"
      - "pr-4937"
      - "pr-4938"
      - "release-2027-01-02"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 对齐合并载体（Parity-Aligned Combine Carrier）验证记录：W10B (#4937, #4938)

- **概述**：面向 `release/2027-01-02` 的严格纯文档对齐合并载体（满足 `MAX_COMBINE_UNIT_COMMITS=6` 约束），覆盖 #4937, #4938。
- **验证基线**：`origin/main` @ `5ba00caac9e98f8fefa62a9df0f10fa6155f6e9d`，`origin/release/2027-01-02` @ `89513463b1e4ed546fd5de15b47fd0907ae5c1cb`
- **合并单元上限**：`2` 笔目标提交 + `1` 笔载体提交 = `3`（`<= MAX_COMBINE_UNIT_COMMITS=6`）
- **实例化 `final_tree` 对齐核验**：`0` 冲突、`0` 对 `origin/main` 现有文件的修改或删除（`drifts=0`）。合并至 `origin/main` 的精确净新增仅为目标历史提交既有的 `AID-2027-1318` 3 份文件（`manifest.yaml`、`prompt-v1.md`、`session-evidence.md`；实测磁盘 `prompt-v1.md` 为 `470` 字节、SHA-256 `ac3999811cf41031106fc6d7941290b7c5546a8544c6f1aafac946ab0ced3e98`，与 `manifest.yaml` 字节级匹配且 `session-evidence.md` 无冲突哈希）及本 PR 新增的 3 份三语收敛核验记录。
- **载体范围**：严格纯文档三语收敛核验记录（本载体 PR 对生产/代码/工作流/规范/manifest 为 `0` 修改，`0` 处 `crates/**` 改动）。

## 合并覆盖的历史提交

- `#4937` (`fb5ffb4d2ac353a34b3d0f16ce5f9f8fc3087a1e`) — restore pre-#3991 decision register metadata on release
- `#4938` (`0c130bd062746690b8c3f95b6c992508071657be`) — restore decision register Under-Review metadata with AID-2027-1318
