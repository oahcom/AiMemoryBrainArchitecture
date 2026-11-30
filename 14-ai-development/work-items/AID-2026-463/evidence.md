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
      last_verification_note: "本文件汇总本工作项提供的仓库与本地实测记录；尚未完成独立评审、Owner 接受或 GitHub Actions CI 验证。"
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
    canonical_scope: "本文件记录 AID-2026-463 merge_group 覆盖检查实现的设计依据、缺陷修复历史和验证证据。"
    canonical_scope_id: "ai-development/aid-2026-463-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-463"
      - "merge-group-coverage"
      - "verification"
      - "required-context"
      - "acceptance"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-463

## 问题与根因

仓库 PR 依赖 rebase 抢窗口合并，`mergeable` 长期为 null，405/409 频发。GitHub merge queue 是结构性解决方向，但 merge queue 要求每个 required status check 的 workflow 同时声明 `merge_group` 事件。

如果 required context 对应的 workflow 只声明 `pull_request`，该 PR 进入队列后会等待一个不会出现的 check，造成队列阻塞。仓库原先没有检查器保证所有平台 required contexts 均有可被 merge queue 调度的 provider。

问题还涉及 provider 归属：同一个 context 可以由多个 workflow/job 提供，不能仅凭同名 provider 中存在一个 dispatch-only 或 push-only workflow，就判定队列覆盖失败；也不能把非队列 workflow 错当成有效队列 provider。

## 平台真值与仓库实测清单

| 项目 | 实测事实 |
|---|---|
| 仓库 | `oahcom/AiMemoryBrainArchitecture` |
| Work item | `AID-2026-463` |
| Tracking Issue | `#1786` |
| Base branch / commit | `main` / `58668e08f967b5a3190786e3840f5c9d3c1c5159` |
| 实施分支 | `feat/2026-11-30-aid-2026-463-merge-group-coverage` |
| 平台 required contexts | 19 条 |
| `PR-GOVERNANCE-001.md` 声明块 | 20 条 |
| 两者差集 | 恰为 `Protection fingerprint` |
| `audit` 的 `runner-admission-policy.yml` provider | 声明 `merge_group` |
| `audit` 的 `required-context-execution.yml` provider | 仅 `workflow_dispatch` |
| `Protection fingerprint` | 仅在治理文档声明块中；不是平台 required；对应 workflow 只跑 `push`/`schedule` |

平台实际 required contexts 以 branch protection 返回的 19 条为准。治理文档中的 20 条声明是另一处副本，不是平台实时配置的替代来源。

## 设计决策

### 多 provider 语义

- 只有声明 `pull_request` 或 `pull_request_target` 的 workflow 才可能由 PR 事件调度，因此才算队列 provider。
- 同一 context 可能由多个 workflow/job provider 提供。
- 只要一个 context 至少有一个队列 provider 声明 `merge_group`，该 context 即视为覆盖。
- `workflow_dispatch`、`push`、`schedule` 等 dispatch-only/push-only provider 即使重复提供同名 context，也不能造成误报。
- 没有 provider，或有 provider 但没有任何合格队列 provider 声明 `merge_group`，均为 violation。

### Fail-closed

检查器无法可靠取得或解释平台 required contexts 时，不得将检查结果降级为 PASS。以下情况返回 `INCOMPLETE`、exit 2：

- HTTP 401 或 HTTP 403。
- 网络不可达或请求失败。
- 响应不可解析。
- `required_status_checks.contexts` 不是字符串列表。
- workflow YAML 或必需声明输入无法可靠解析。

HTTP 403 且响应 body 含 `rate limit` 时，按 5s、15s、45s 退避重试三次；重试耗尽后仍为 `INCOMPLETE`、exit 2。HTTP 401 和 HTTP 404 立即 exit 2。

检查结果区分：
- `PASS`：所有平台 required contexts 均有合格队列 provider 声明 `merge_group`。
- `VIOLATION`：检查输入有效，但存在缺失 provider 或缺少 `merge_group` 的 context。
- `INCOMPLETE`：无法可靠完成检查，exit 2。

### Offline 定位

`--offline` 只读取 `--contexts-file` 或 `PR-GOVERNANCE-001.md` 中的 `<!-- declared-check-contexts -->` 声明块，不访问 branch protection API。

该声明块是平台 required contexts 的另一处副本，只用于本地预检，不代表平台当前配置。今天声明块包含 20 条，其中 `Protection fingerprint` 不属于平台 required contexts。因此使用声明块运行 offline 检查会得到唯一一条 `MISSING_MERGE_GROUP Protection fingerprint (protection-fingerprint.yml)` violation，exit 1。这是两份输入数据差异导致的真实结论，不是检查器缺陷。

live 检查使用平台 branch protection contexts；本次平台载荷包含 19 条 required contexts，检查结果 PASS。

## 缺陷修复历史

### D1 — 真实声明标记无法识别

最初 `read_declared_contexts()` 只识别裸标记。仓库真实标记为：

`<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->`

原实现因此无法识别声明块，offline 检查直接返回 `INCOMPLETE`。修复后允许标记名后跟说明文字。

### D2 — 版本化近似标记被误识别

使用 `\b` 作为标记边界不能排除 `declared-check-contexts-v2`，因为连字符 `-` 是非单词字符，`declared-check-contexts\b` 仍会匹配该变体。

修复为负先行断言 `(?![-\w])`，只接受完整标记名，不接受连字符或单词字符继续构成的变体。

### D3 — workflow 依赖与 protection token 错误

最初 workflow 使用 `actions/setup-python@v5` 后直接运行检查器，但 setup-python 不自带 PyYAML，导致 `import yaml` 无法满足运行依赖。

同时最初使用 `secrets.GITHUB_TOKEN` 读取 `/branches/main/protection`；该端点需要仓库 Administration 读取权限，普通 `GITHUB_TOKEN` 不具备该权限。workflow 调整为：

- 在单元测试前安装 `PyYAML==6.0.2`。
- 使用 `secrets.PROTECTION_FINGERPRINT_TOKEN` 提供 `GITHUB_TOKEN` 环境变量。
- 使用 `mktemp` 创建日志文件并通过 `trap` 清理。
- 通过 `PIPESTATUS` 传递检查器自身退出码。
- 将 `MERGE GROUP COVERAGE:` 汇总行追加到 `GITHUB_STEP_SUMMARY`。

## 验证记录

| 验证 | 命令/输入 | 结果 |
|---|---|---|
| 单元测试 | `python -m unittest test_check_merge_group_coverage` | `Ran 20 tests in 0.086s / OK` |
| Offline：上下文文件 | `--offline --contexts-file <声明块 20 条>` | exit 1；唯一 violation：`MISSING_MERGE_GROUP Protection fingerprint (protection-fingerprint.yml)`；汇总 `MERGE GROUP COVERAGE: VIOLATION 1 violation(s) across 20 context(s)` |
| Offline：真实治理文档声明块 | `--offline`，直接解析真实 `PR-GOVERNANCE-001.md` 声明块 | exit 1；唯一 violation：`MISSING_MERGE_GROUP Protection fingerprint (protection-fingerprint.yml)`；汇总 `MERGE GROUP COVERAGE: VIOLATION 1 violation(s) across 20 context(s)` |
| 平台 protection 载荷 | `--protection-file <平台 protection 载荷，19 条 required>` | exit 0；`MERGE GROUP COVERAGE: PASS 19 context(s)` |

上述是本地实测结果。offline 使用治理声明块只作本地预检；平台实时 required contexts 的结论来自 19 条平台 protection 载荷。

## 未完成项

- GitHub Actions CI 尚未运行；不声明 workflow 或 exact-Head CI 已通过。
- 独立评审：`NOT_ASSIGNED`。
- Owner 接受权限：`NOT_ASSIGNED`。
- PR 编号、Head SHA、merge SHA 和最终集成状态尚未确定。
