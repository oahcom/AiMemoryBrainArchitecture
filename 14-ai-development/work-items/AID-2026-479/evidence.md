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
        - "14-ai-development/work-items/AID-2026-479/evidence.md"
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
      - "AID-2026-479"
      - "merge_group"
      - "PR context resolution"
      - "fail closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-479 — 实现与验证证据

## 1. 工作项身份与授权

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`e4f1ce748707a165a93a76fb2b987229061e4cd1`。
- 工作项：`AID-2026-479`。
- claim ref：`refs/heads/aid-claims/AID-2026-479`。
- 交付分支：`feat/2026-12-01-aid-2026-479-pr-context`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话：`6b0e18cc-cfe8-83ec-8652-bd9ad53fe284`。
- Tracking Issue：`1898`。

## 2. 本批交付文件

本批修改两个 workflow，并新增两个脚本：

| 文件 | 变更 | 字节数 |
|---|---|---:|
| `scripts/ci/pr_context.py` | 新增 | 14622 |
| `scripts/ci/test_pr_context.py` | 新增 | 9734 |
| `.github/workflows/bilingual-docs.yml` | 修改 | 5489 |
| `.github/workflows/branch-freshness.yml` | 修改 | 1937 |

实现由用户提供并定稿；本记录不重新定义代码实现，也不扩大文件范围。

## 3. PR 上下文解析契约

### 3.1 pull_request 事件

- 在 `pull_request` 事件下，解析器使用既有环境变量和事件 payload。
- pull_request 事件下取值保持不变。
- 不改变既有 workflow 在 pull_request 事件下使用的 PR 数据语义。

### 3.2 merge_group 事件

- `merge_group` 事件不提供 `pull_request` 对象。
- 解析器使用 `HEAD_SHA` 调用 `GET /repos/{owner}/{repo}/commits/{sha}/pulls`，反查与该 head commit 关联的 PR。
- 必须唯一识别关联 PR。
- 0 个候选 PR 为 INCOMPLETE，不得当作合法空 PR 上下文。
- 多个候选 PR 为 INCOMPLETE，不得任意选择其中一个。
- HTTP 401、HTTP 403 和网络错误均 fail-closed，返回 exit 2。
- HTTP 403 rate-limit 响应按 5s、15s、45s 退避三次；仍无法获得所需事实时返回 exit 2。
- 唯一关联 PR 的 body 可以是空字符串。空 body 是合法的已解析值；没有关联 PR 则不是合法值。
- 不得以空 body 冒充成功解析的 PR 上下文。

### 3.3 输出与下游步骤

- 解析器使用纯 Python 标准库。
- `pr_context.py --github-env` 将已解析的上下文写入 `$GITHUB_ENV`。
- 下游 workflow steps 继承解析器写入的环境变量。
- 两个 workflow 使用 `PR_BASE_SHA` 和 `PR_HEAD_SHA`，分别对 pull_request 与 merge_group 字段提供安全回退。
- merge_group 下的 base SHA 保持取自 `merge_group.base_sha`。
- 两个 workflow 不再使用 `PR_BODY:`、`PR_NUMBER:`、`HEAD_SHA:`、`BASE_SHA:` 作为环境变量注入行名。
- 本批未使用 allowlist，也未使用 `# merge-group: not-supported` 注释豁免来隐藏 finding。

## 4. 本地单元测试

执行代理执行：

```text
python scripts/ci/test_pr_context.py
```

结果：

```text
Ran 7 tests
OK
```

用户报告 7 个用例全部本地通过。

## 5. Payload dependency 检查

执行代理执行：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>
```

结果：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

本批前的结果为 42 条 finding；本批结果为 24 条 finding，净减少 18 条。

用户报告本批清除的 18 条 finding 分布如下：

- `bilingual-docs.yml` 第 76、77、78、90、91、92、93 行：14 条。
- `branch-freshness.yml` 第 46、47 行：4 条。

剩余 24 条 finding 属于以下既有 workflow：

- `document-management.yml`
- `repository-hygiene.yml`
- `session-evidence.yml`
- `session-identity-ratchet.yml`

本批不修改这些 workflow，不处理剩余 24 条 finding，也不通过 allowlist 或注释豁免隐藏它们。

## 6. 确定性检查

### 6.1 Test reachability

执行代理执行：

```text
python scripts/ci/check_test_reachability.py
```

结果：

```text
120 test files, 120 reachable, 0 unreachable
Gate wiring: 40 gate scripts, 2 unwired, 2 baselined
```

### 6.2 Branch freshness 自检

执行代理执行：

```text
python scripts/ci/test_check_branch_freshness.py
```

结果：

```text
11/11 passed
```

### 6.3 Required contexts

执行代理报告平台 API：

```text
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

返回：

```text
22 required contexts
strict: true
```

该记录仅陈述所提供的该次 API 结果，不推导其他分支、其他时间或其他 ruleset 的保护状态。

## 7. 变更边界

本批涉及四个实现文件：

1. `scripts/ci/pr_context.py`
2. `scripts/ci/test_pr_context.py`
3. `.github/workflows/bilingual-docs.yml`
4. `.github/workflows/branch-freshness.yml`

本批不修改其他 workflow、检查器、`PR-GOVERNANCE-001.md`、平台保护分支配置、required contexts 或 rulesets。

本批不处理剩余 24 条 finding，不使用 allowlist 或 `# merge-group: not-supported` 隐藏 finding，也不改变 pull_request 事件下的取值。

## 8. 验证边界

本记录所列测试和确定性检查均为执行代理提供的本地测量或平台 API 测量。

以下事项尚未发生，不得从本记录推断为已完成：

- GitHub Actions workflow 执行结果；
- 独立审查或 exact-Head review；
- Owner 验收；
- PR 合并；
- Issue 关闭。

## 9. 结论边界

本批已定稿的实现和本地测量针对两个既有 workflow 的 merge_group PR 上下文解析断点。所报告的 payload-dependency finding 数量从 42 降至 24，说明本批所覆盖的 18 条 finding 已不再出现在所提供的检查结果中；这不代表剩余 24 条 finding 已解决，也不代表全部 required workflows 已达到 merge-group 安全状态。

