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
        - "14-ai-development/work-items/AID-2026-463/manifest.yaml"
        - "#1786"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本文件是投递提示词的结构化快照，字节与摘要由落盘后机械计算，未经独立核验。"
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
    canonical_scope: "本文件记录 AID-2026-463 的投递提示词结构、任务约束、实测事实及交付边界。"
    canonical_scope_id: "ai-development/aid-2026-463-prompt-v1-snapshot"
    canonical_scope_keywords:
      - "AID-2026-463"
      - "merge-group-coverage"
      - "prompt"
      - "session"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Prompt snapshot — AID-2026-463

## 任务目标

为 `oahcom/AiMemoryBrainArchitecture` 增加 merge queue required status context 覆盖检查能力，防止 required status context 对应的 workflow 未声明 `merge_group`，导致进入 merge queue 的 PR 等待永远不会出现的 check。

- Work item：`AID-2026-463`
- Tracking Issue：[#1786](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1786)
- Base branch：`main`
- Base commit：`58668e08f967b5a3190786e3840f5c9d3c1c5159`
- 实施分支：`feat/2026-11-30-aid-2026-463-merge-group-coverage`
- 实施会话：`6b0d36b1-8410-83ec-82bb-21042df60e9e`
- `session_reference_status`：`RECORDED`

## 平台事实与实测清单

1. 仓库 PR 依赖 rebase 抢窗口合并；`mergeable` 长期为 null，405/409 频发。
2. 结构性目标是 GitHub merge queue；merge queue 要求每个 required status check 的 workflow 同时声明 `merge_group` 事件。
3. `audit` context 有 `runner-admission-policy.yml` 和 `required-context-execution.yml` 两个 provider；前者声明 `merge_group`，后者只有 `workflow_dispatch`。
4. `Protection fingerprint` 出现在 `PR-GOVERNANCE-001.md` 声明块中，但不属于平台 required contexts；其 workflow 只运行 `push`/`schedule`。
5. 平台 branch protection 实测 required contexts 为 19 条。
6. `PR-GOVERNANCE-001.md` 声明块包含 20 条；与平台 19 条 required contexts 的差集恰为 `Protection fingerprint`。
7. `python -m unittest test_check_merge_group_coverage`：`Ran 20 tests in 0.086s / OK`。
8. 使用声明块 20 条上下文运行 offline 检查：exit 1；唯一 violation 为 `MISSING_MERGE_GROUP Protection fingerprint (protection-fingerprint.yml)`。
9. 直接解析真实 `PR-GOVERNANCE-001.md` 声明块运行 `--offline`：同样 exit 1，唯一 violation 为 `Protection fingerprint`。
10. 使用平台 protection 载荷 19 条 required contexts 运行 `--protection-file`：exit 0，输出 `MERGE GROUP COVERAGE: PASS 19 context(s)`。

## 功能规格

1. 新增检查器 `scripts/ci/check_merge_group_coverage.py`。
2. 检查器从 GitHub branch protection 的 `required_status_checks.contexts` 获取平台 required contexts。
3. 检查器扫描 `.github/workflows` 下的 `.yml` 和 `.yaml` workflow 文件。
4. workflow YAML 解析应保留 `on` 作为普通键，避免 YAML 1.1 将其解析为布尔值。
5. 支持 workflow `on` 的单事件简写、事件列表和事件映射形式。
6. 解析每个 job 的 ID 和可见 context 名称；job 未声明 `name` 时使用 job ID。
7. provider 按可见 job/context 名称归组，并保留来源 workflow 文件及其事件集合。
8. 只有声明 `pull_request` 或 `pull_request_target` 的 workflow 才是队列 provider。
9. 对一个 context，只要任一队列 provider 同时声明 `merge_group`，该 context 即视为覆盖。
10. 同名 context 的 dispatch-only、push-only 或其他非队列 provider 不得使合格队列 provider 被误报。
11. 无 provider 的 required context 应报告 violation。
12. 有 provider 但没有合格队列 provider 声明 `merge_group` 的 required context 应报告 violation。
13. YAML 解析失败、声明上下文缺失或输入数据结构不合法时应 fail-closed，不得报告 PASS。
14. `--offline` 仅使用 `--contexts-file` 或 `PR-GOVERNANCE-001.md` 中 `<!-- declared-check-contexts -->` 声明块，不访问 GitHub API。
15. `--protection-file` 支持从本地 JSON 载荷读取平台 protection 数据，以便本地验证 live 数据路径。
16. HTTP 401、HTTP 403、网络不可达、请求失败、响应不可解析以及 contexts 非字符串列表均应输出 `INCOMPLETE` 并 exit 2。
17. HTTP 403 且响应 body 含 `rate limit` 时按 5s、15s、45s 退避重试三次；HTTP 401/404 立即 exit 2。
18. 检查结果应区分 `PASS`、`VIOLATION` 和 `INCOMPLETE`，并提供适合 workflow summary 的单行汇总。
19. 新 workflow 应在运行单元测试前安装固定版本 `PyYAML==6.0.2`，执行单元测试和 live 检查，使用具备 protection 读取权限的专用 token，并将汇总写入 `GITHUB_STEP_SUMMARY`、正确传递检查器退出码。

## 交付文件

本工作项新增且仅新增以下文件：

- `.github/workflows/merge-group-coverage.yml`
- `scripts/ci/check_merge_group_coverage.py`
- `scripts/ci/test_check_merge_group_coverage.py`
- `14-ai-development/work-items/AID-2026-463/manifest.yaml`
- `14-ai-development/work-items/AID-2026-463/evidence.md`
- `14-ai-development/work-items/AID-2026-463/session-evidence.md`
- `14-ai-development/work-items/AID-2026-463/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`（只增加一行）

## 投递轮次表

| 轮次 | 投递内容 | 处理与修正 |
|---|---|---|
| p1 | 初始任务背景、merge queue 覆盖检查目标、平台 required contexts 与 workflow provider 语义 | 明确以平台 branch protection contexts 为 live 权威输入 |
| p2 | 检查器与测试实现要求、CLI 和 fail-closed 行为 | 完成检查器主体及 20 项单元测试覆盖 |
| p3 | 离线声明块解析、真实仓库声明格式与 provider 边界 | 修复 D1、D2：接受真实带说明标记，排除 `-v2` 等变体 |
| p4 | workflow 集成、token 权限和运行环境要求 | 修复 D3：安装固定 PyYAML，使用专用 protection token，并用 `mktemp` 管理日志 |
| p5 | 最终文档、manifest、session evidence、INDEX 和 PR 交付要求 | 整理工作项记录、验证事实、未完成状态和 PR 正文 |

## 边界

- 不改任何既有 workflow。
- 不改 `PR-GOVERNANCE-001.md`。
- 不改既有检查器。
- 不新增 required context。
- 不改 branch protection。
- 不启用 merge queue 本身。
- 不把 offline 声明块当作平台 required contexts 的权威来源。
- 不将本地测试或本地 protection 载荷验证表述为 GitHub Actions CI 通过。
- 不将实施会话表述为独立评审或 Owner 接受。
- 不声称 PR 已合并。
- 本文件是投递提示词的结构化快照，不是聊天原文；其自身字节数与摘要由落盘后机械计算，不在正文中自引用。
