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
        - "14-ai-development/work-items/AID-2026-479/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件是本工作项授权目标与执行边界的中文工作记录快照，不是原始 prompt 全文；实现与测量事实来自用户提供的已定稿材料。"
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
      - "fail-closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-479 — Merge-Group PR Context Fail-Closed Resolution

## 1. 授权目标

为 `oahcom/AiMemoryBrainArchitecture` 的两个既有 required workflows 修复 merge_group 事件下 PR 上下文缺失的问题。

GitHub `merge_group` 事件不提供 `pull_request` 对象。workflow 若直接读取 pull-request-only 字段，可能静默取得空值并产生 false PASS。工作项要求统一解析 PR 上下文：pull_request 事件保持原有取值；merge_group 事件使用 merge-group head SHA 反查唯一关联 PR；无法唯一解析时 fail-closed。

本文件是授权目标和执行边界的工作记录快照，不是原始 prompt 全文。

## 2. 固定基线与执行对象

- Repository：`oahcom/AiMemoryBrainArchitecture`。
- Work item：`AID-2026-479`。
- Claim ref：`refs/heads/aid-claims/AID-2026-479`。
- Base branch：`main`。
- Base commit：`e4f1ce748707a165a93a76fb2b987229061e4cd1`。
- Delivery branch：`feat/2026-12-01-aid-2026-479-pr-context`。
- Date：`2026-12-01`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- Implementing ChatGPT session：`6b0e18cc-cfe8-83ec-8652-bd9ad53fe284`。

## 3. 已定稿实现

用户提供并定稿的实现包含以下四个文件：

1. `scripts/ci/pr_context.py`，14622 bytes。
2. `scripts/ci/test_pr_context.py`，9734 bytes。
3. `.github/workflows/bilingual-docs.yml`，5489 bytes。
4. `.github/workflows/branch-freshness.yml`，1937 bytes。

### 3.1 统一 PR 上下文解析器

新增 `scripts/ci/pr_context.py`，使用纯 Python 标准库统一解析 PR 上下文。

- pull_request 事件下使用环境变量和事件 payload，保持原有取值不变。
- merge_group 事件下使用 `HEAD_SHA` 调用 `GET /repos/{owner}/{repo}/commits/{sha}/pulls` 反查关联 PR。
- 关联 PR 必须恰好一个。
- 0 个候选 PR 或多个候选 PR 均为解析失败。
- HTTP 401/403、网络错误均 fail-closed，返回 exit 2。
- HTTP 403 rate-limit 按 5s、15s、45s 退避三次；仍不可用时返回 exit 2。
- 唯一关联 PR 的 body 即使为空字符串也可以是合法值。
- 没有唯一关联 PR 时不得以空 body 冒充合法解析结果。
- `pr_context.py --github-env` 将解析结果写入 `$GITHUB_ENV`，供下游 workflow steps 继承。

### 3.2 Workflow 更新

更新：

- `.github/workflows/bilingual-docs.yml`
- `.github/workflows/branch-freshness.yml`

两个 workflow 使用 `PR_BASE_SHA` 和 `PR_HEAD_SHA`，为 pull_request 与 merge_group 事件提供安全回退。merge_group 下 base SHA 仍取自 `merge_group.base_sha`。

两个 workflow 删除 `PR_BODY:`、`PR_NUMBER:`、`HEAD_SHA:`、`BASE_SHA:` 这些旧环境变量注入行名，改为先运行 PR 上下文解析器，再由 `$GITHUB_ENV` 向下游步骤提供解析结果。

本批不使用 allowlist，也不使用 `# merge-group: not-supported` 注释豁免隐藏 finding。

## 4. 本地实测记录

### 4.1 PR 上下文测试

执行命令：

```text
python scripts/ci/test_pr_context.py
```

用户提供结果：

```text
Ran 7 tests
OK
```

### 4.2 Payload dependency 检查

执行命令：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>
```

用户提供结果：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

改动前为 42 条 finding；本批清除 18 条：

- `bilingual-docs.yml` 第 76、77、78、90、91、92、93 行：14 条。
- `branch-freshness.yml` 第 46、47 行：4 条。

剩余 24 条 finding 属于：

- `document-management.yml`
- `repository-hygiene.yml`
- `session-evidence.yml`
- `session-identity-ratchet.yml`

本工作项不修改这些文件，不处理剩余 finding，也不使用 allowlist 或注释豁免隐藏 finding。

### 4.3 Test reachability

执行命令：

```text
python scripts/ci/check_test_reachability.py
```

用户提供结果：

```text
120 test files, 120 reachable, 0 unreachable
Gate wiring: 40 gate scripts, 2 unwired, 2 baselined
```

### 4.4 Branch freshness 自检

执行命令：

```text
python scripts/ci/test_check_branch_freshness.py
```

用户提供结果：

```text
11/11 passed
```

### 4.5 平台 required-context 测量

用户提供 API：

```text
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

返回：

```text
22 required contexts
strict: true
```

## 5. 范围与非目标

本工作项只覆盖：

- `scripts/ci/pr_context.py`
- `scripts/ci/test_pr_context.py`
- `.github/workflows/bilingual-docs.yml`
- `.github/workflows/branch-freshness.yml`
- 本工作项记录文件和 INDEX 追加行。

不修改其他 workflow、检查器、`PR-GOVERNANCE-001.md`、平台保护分支设置、required contexts 或 rulesets。

不使用 allowlist 或 `# merge-group: not-supported` 隐藏 finding。不处理剩余 24 条 finding。不改变 pull_request 事件下的取值。不将无法解析的 PR 上下文视为合法空值。

## 6. 会话身份与证据边界

- Implementing ChatGPT session：`6b0e18cc-cfe8-83ec-8652-bd9ad53fe284`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- 身份由执行代理记录、非平台强制。

上述身份和 attribution 是工作记录中的来源声明，不表示 GitHub 平台已强制验证实现会话身份。

本文件所列测试、finding 数量、reachability 和平台 required-context 数量均来自用户提供的已完成测量，不构成独立复验或平台 CI 运行证明。

## 7. 尚未发生事项

本记录不声称以下事项已完成：

- GitHub Actions workflow 执行；
- 独立审查或 exact-Head review；
- Owner 验收；
- PR 合并；
- Issue 关闭。

工作项保持 `IN_PROGRESS`；review 保持 `PENDING`；CI 状态保持 `NOT_RUN`。

