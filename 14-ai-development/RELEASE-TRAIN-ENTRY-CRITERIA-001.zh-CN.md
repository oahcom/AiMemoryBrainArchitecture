---
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md"
    en: "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md"
    zh-CN: "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md"
    mirrors: []
---

# 发布列车准入条件单一事实源（SSoT）

- 文档编号：RELEASE-TRAIN-ENTRY-CRITERIA-001
- 版本：1.0
- 状态：ACTIVE
- 机器可读配置：内嵌于 [RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md §8](RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md#8-machine-readable-entry-criteria-ssot-yaml)（由 `scripts/check_release_train_entry_criteria.py` 校验）
- 英文对应文档：[RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md](RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md)

本文档与英文版 §8 内嵌机器可读 YAML 共同构成 `oahcom/AiMemoryBrainArchitecture` 发布列车（Release Train）准入条件的**单一事实源（SSoT）**，并由 `scripts/check_release_train_entry_criteria.py` 与 `.github/workflows/release-train-entry-reminder.yml` 持续校验防漂移。

## 1. 目标分支与范围红线
- PR `base` 必须指向当前活跃的日间集成分支 `release/YYYY-MM-DD`，**严禁**直合锁定 `main`，**严禁**预建或使用未来 `release/YYYY-MM-DD+1` 分支。
- 严格遵守 `0 crates/**` 纯架构红线（业务 Rust 实现属 `rust-impl-out-of-scope`）。

## 2. 必选 CI 检查清单（精确 Head、`app_id=15368`）
以下必选检查必须在冻结的 40 位 `head_sha` 上全部为 `SUCCESS`：
1. `rust-workspace-test`
2. `BMCP conformance suite (hard gate)`
3. `GOV-DOC-001 structural checks`
4. `rt-gates`
5. `crate-layering`
6. `Test reachability`
7. `pure-arch-guard`

口径说明：前 6 项与 `scripts/ci/config/main-required-contexts.json`（`app_id=15368`）严格一一对应；第 7 项 `pure-arch-guard`（`.github/workflows/pure-arch-guard.yml`）为纯架构 `0 crates/**` 红线硬门禁，合计 7 项精确 Head 必选门禁，非必需提示项不得替代。

## 3. 独立审查与证据契约
- 由作者/Worker 之外的 **2 名严格独立冷启动审查者**（不同健康会话，严禁自审或角色模拟）完成**连续两轮**完整六维审查，每轮均为 0 P0 / 0 P1 且输出精确纯文本行 `Final Verdict: APPROVE`。
- 满足全绿与双审通过后，在 PR 评论区发布绑定精确 40 位 `head_sha` 的单行 11 字段 `AIMBA_REVIEW_EVIDENCE`（`verdict: "APPROVE_2X"`）；发布证据后严禁再推送改动，否则须重置证据。
- PR 正文须按模板填写 `AI-assisted work`、`Session evidence reference(s)` 与 `Per-Issue AI session evidence` 表。

## 4. 标签门禁
- **必需标签**：`ready-for-release`（仅在全部门禁满足后挂上）。
- **互斥阻断标签**：存在 `hold`、`release-ejected` 或 `rust-impl-out-of-scope` 任一标签时严禁登车。

## 5. 基底新鲜度与零冲突
- PR 相对当前 `origin/release/YYYY-MM-DD` 必须满足 `behind_by == 0` 且无合并冲突。
- 上车前须核验本 PR 完整变更路径与同批次所有其他 OPEN PR **零文件重叠**。

## 6. PR 与 Issue 双向关联
- PR 正文须在 `Related issue(s)` 明确关联对应 Issue（无关联时写 `NONE` 且保留空表头），并在 Issue 中完成编码前六项工程审计。

## 7. 多触点引用与漂移校验
以下入口均须与本 SSoT 保持一致并接受 `scripts/check_release_train_entry_criteria.py` 校验：
- `.github/PULL_REQUEST_TEMPLATE.md`
- `.ai/BASELINE_PROMPT.md`（且总字节数严守 `<= 4096` 字节）
- `README.md`
- `.github/workflows/release-train-entry-reminder.yml`（PR 创建或更新时原地更新提醒评论，不刷屏）
