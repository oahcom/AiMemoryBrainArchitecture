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
        - "14-ai-development/work-items/AID-2026-494/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件记录执行代理提供的文件清单、本地测试、确定性检查和平台 required-context 测量；未将其表述为 GitHub Actions 执行、独立复验、独立审查、Owner 验收、合并或 Issue 关闭。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-494"
      - "merge_group"
      - "PR context resolution"
      - "fail closed"
      - "document management"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-494 — 实现与验证证据

## 1. 工作项身份与授权

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- 工作项：`AID-2026-494`。
- claim ref：`refs/heads/aid-claims/AID-2026-494`。
- 交付分支：`feat/2026-12-01-docmgmt-mergegroup2`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- sponsor：`USER-PRINCIPAL-DELEGATED`。
- accountable owner：`USER-PRINCIPAL-DELEGATED`。
- acceptance authority：`NOT_ASSIGNED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- implementing_ai_session：`6b0e2508-3594-83ec-87d5-184f1acd4890`。
- Tracking Issue：`#1911`（由执行代理回填真实编号）。

## 2. 本批交付文件

本批修改两个文件：

| 文件 | 变更 | 字节数 |
|---|---|---:|
| `.github/workflows/document-management.yml` | 修改 | 15793 |
| `scripts/ci/test_work_item_uniqueness.py` | 修改（仅改写一个测试类的断言） | 55617 |

工作流承载两个 required context：

- `GOV-DOC-002 metadata checks`
- `Work-item claim uniqueness`

实现范围仅限上述两个文件；本批不修改共享解析器，也不修改其他 workflow。

## 3. PR 上下文迁移契约

### 3.1 pull_request 事件

- `pull_request` 事件下的取值与判定行为保持不变。
- `BASE_REF` / `PR_BASE_REF` 使用原 pull request base ref。
- `PR_HEAD_REF` 使用原 pull request head ref。
- 通过非空 `||` 回退表达式同时兼容 merge_group 字段。
- 不改变既有 workflow 在 pull_request 事件下使用的 PR 数据语义。

### 3.2 merge_group 事件

- `merge_group` 事件不提供 pull request payload。
- 两个 required-context job 均先执行 PR context resolver 自检，再执行上下文解析步骤。
- 解析步骤仅在 `pull_request` 或 `merge_group` 事件运行。
- 解析步骤仅向解析器提供 `GITHUB_TOKEN`，执行 `python3 scripts/ci/pr_context.py --github-env`。
- 解析器通过 `GET /repos/{owner}/{repo}/commits/{sha}/pulls`，依据 `HEAD_SHA` 反查唯一关联 PR。
- 0 个或多个关联 PR 均为 INCOMPLETE，返回 exit 2。
- HTTP 401、HTTP 403 和网络错误均 fail-closed，返回 exit 2。
- 解析器将 `PR_NUMBER`、`PR_BODY`、`BASE_SHA`、`HEAD_SHA` 写入 `$GITHUB_ENV`，供后续步骤继承。
- workflow 不再在 `env:` 中声明 `PR_NUMBER:`，也不重复声明解析器负责注入的上下文变量。
- 两个 job 的 merge_group 分支删除原有 `curl .../pulls?head=` 反查块，直接使用解析器提供的 `"$PR_NUMBER"`。
- `MG_HEAD_REF` 保留，分支名继续通过 `BRANCH="${MG_HEAD_REF#refs/heads/}"` 取得。
- 原有 `git cat-file` commit 可用性校验保留。
- checker 继续使用 `--base "$MG_BASE"` 和 `--head "$MG_HEAD"`。
- merge_group 的 base SHA 仍由 `merge_group.base_sha` 提供。

### 3.3 BASE_SHA 与 push 兼容

- job 1 的 steward adoption census 改为读取解析器写入的 `BASE_SHA`。
- metadata changed-files 检查同样改为读取 `BASE_SHA`。
- 使用 `${BASE_SHA:-}` 处理 push 事件下未定义的变量，避免 `set -u` 场景出现未绑定变量错误。
- push 事件继续使用原有 `PUSH_BEFORE` 路径，不运行只支持 pull_request 与 merge_group 的解析器步骤。
- 注释中关于 pull request payload 缺失的说明已改写，不再包含检测器禁止的字面 token。

### 3.4 测试断言迁移

- `scripts/ci/test_work_item_uniqueness.py` 仅改写一个测试类的断言。
- 保留两个 job 分别向 pull_request 和 merge_group 候选传递 head-ref 身份的测试意图。
- 保留 `PR_HEAD_REF` 回退表达式、`BRANCH` 派生、两处 `--pull-request-head-ref "$PR_HEAD_REF"`、两处 `--pull-request-head-ref "$BRANCH"`、总调用次数及 `"$@"` 转发断言。
- 新增断言，要求两个 job 各自包含 PR context resolver 自检和解析命令。

## 4. 本地单元测试

执行代理执行：

```text
python scripts/ci/test_work_item_uniqueness.py
```

结果：

```text
Ran 64 tests
OK
```

执行代理执行：

```text
python scripts/test_check_document_management.py
```

结果：

```text
391/391;1 skipped
```

## 5. Payload dependency 检查

执行代理执行：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>
```

本批前基线测量（base `dac5e639d`）：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

本批后，分支已 rebase 到最新 `main`（`3ca7d935e829a920982c0d8b33996a7ecae4e4fe`，该 commit 已包含 session-evidence workflow 的迁移），在同一 protection JSON 下实测：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 6 violation(s) across 22 context(s)
```

finding 变化：

| 范围 | 本批前基线 | rebase 后当前实测 |
|---|---:|---:|
| 全局 22 个 required contexts | 24 | 6 |
| `document-management.yml` | 12 | 0 |

本工作项自身的贡献是：`document-management.yml` 由 12 条 finding 降至 0 条。全局计数在本批前基线为 24，rebase 后的当前实测为 6；不得将从 24 到 6 的差额全部归因于本工作项。

剩余 6 条 finding 属于：

- `repository-hygiene.yml`：5 条
- `session-identity-ratchet.yml`：1 条

`session-evidence.yml` 已无 finding；其迁移已由 main 上的既有工作完成，不属于本工作项功劳。

本批不处理上述剩余 finding，也不使用 allowlist 或 `# merge-group: not-supported` 注释豁免隐藏它们。

## 6. 确定性检查

### 6.1 Document management 增量检查

执行代理执行：

```text
python scripts/check_document_management.py --require-changed dac5e639d
```

结果：

```text
PASS (incremental): no GOV-DOC-002 violations; 1221 classified, 364 unclassified
```

### 6.2 Merge-group coverage

执行代理执行：

```text
python scripts/ci/check_merge_group_coverage.py
```

结果：

```text
MERGE GROUP COVERAGE: PASS 22 context(s)
```

### 6.3 Required-context merge-group wiring

执行代理执行：

```text
python scripts/check_required_contexts_merge_group.py
```

结果：

```text
REQUIRED CONTEXT MERGE_GROUP WIRING: PASS (22 platform-required contexts)
```

### 6.4 Payload dependency 检查器测试

执行代理执行：

```text
python scripts/ci/test_check_merge_group_payload_dependencies.py
```

结果：

```text
Ran 14 tests
OK
```

### 6.5 平台 required contexts

本次平台 API 测量报告：

```text
22 required contexts
strict: true
```

该记录仅陈述本次 API 测量结果，不推导其他分支、其他时间或其他 ruleset 的保护状态。

## 7. 变更边界

### 7.1 in_scope

本工作项范围包括：

1. `.github/workflows/document-management.yml`
2. `scripts/ci/test_work_item_uniqueness.py`
3. `14-ai-development/work-items/AID-2026-494/manifest.yaml`
4. `14-ai-development/work-items/AID-2026-494/evidence.md`
5. `14-ai-development/work-items/AID-2026-494/session-evidence.md`
6. `14-ai-development/work-items/AID-2026-494/prompt-v1.md`
7. `14-ai-development/work-items/INDEX.md`

### 7.2 out_of_scope

以下事项明确不属于本工作项：

- 不修改 `scripts/ci/pr_context.py`。
- 不修改其他任何 workflow。
- 不修改 `PR-GOVERNANCE-001.md`。
- 不修改平台保护分支、required contexts 或 rulesets。
- 不使用 allowlist 或 `# merge-group: not-supported` 注释豁免隐藏 finding。
- 不处理剩余 12 条 finding。
- 不改变 `pull_request` 事件下的取值。
- 不把无法解析的 PR 上下文当作合法空值。

## 8. 验证边界

本记录中的测试结果、确定性检查结果及 required-context 数量均为执行代理提供的本地测量或平台 API 测量。

以下事项未被报告为已完成，本记录不作此类声明：

- GitHub Actions workflow 执行；
- 独立审查或 exact-Head review；
- Owner 验收；
- PR 合并；
- Issue 关闭。

PR 尚未创建，manifest 中 `implementation.pull_request` 暂记为 `0`，由执行代理在后续步骤回填。

## 9. 结论边界

本批已将 document-management.yml 两个 required context 迁移至共享 PR context resolver，所提供的确定性检查报告该文件的 payload-dependency finding 从 12 降至 0。全局计数在本批前基线（base `dac5e639d`）为 24；分支 rebase 到最新 `main`（`3ca7d935e829a920982c0d8b33996a7ecae4e4fe`，该 commit 已包含 session-evidence workflow 的迁移）后，在同一 protection JSON 下当前实测为 6。剩余 6 条全部不属于本工作项范围；不得将全局计数从 24 到 6 的差额全部归因于本工作项。

该结果不代表其他 workflow 中的剩余 6 条 finding 已解决，也不代表全部 required workflows 已达到 merge-group 安全状态。`session-evidence.yml` 已无 finding，其迁移由 main 上的既有工作完成，不属于本工作项功劳。本记录不替代独立审查、Owner 验收或 GitHub Actions 执行证据。
