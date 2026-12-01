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
        - "14-ai-development/work-items/AID-2026-494/prompt-v1.md"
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
      - "AID-2026-494"
      - "merge_group"
      - "document-management"
      - "payload dependency"
      - "PR context resolution"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-494 — Document Management Merge-Group Payload Dependency Migration

## 1. 授权目标

为 `oahcom/AiMemoryBrainArchitecture` 仓库中的 document-management workflow 消除两个 required-context job 对 `merge_group` 事件缺失的 pull-request payload 字段的直接依赖。

GitHub `merge_group` 事件不提供 `pull_request` 对象。workflow 若直接读取 pull-request-only 字段，可能取得空值或错误上下文。本工作项要求将两个 required-context job 迁移到既有共享 PR 上下文解析器：由解析器提供当前 PR 的编号、正文、base SHA 和 head SHA，并通过 `$GITHUB_ENV` 供后续步骤使用。

迁移必须保持 `pull_request` 事件下的取值与判定行为逐字不变；不得将无法解析的 PR 上下文视为合法空数据；不得通过 allowlist 或注释豁免隐藏检测结果。

本文件是授权目标和执行边界的中文工作记录快照，不是原始 prompt 全文。

## 2. 固定基线与执行对象

- Repository：`oahcom/AiMemoryBrainArchitecture`。
- Work item：`AID-2026-494`。
- Claim ref：`refs/heads/aid-claims/AID-2026-494`。
- Base branch：`main`。
- Base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- Delivery branch：`feat/2026-12-01-docmgmt-mergegroup2`。
- Date：`2026-12-01`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- Implementing ChatGPT session：`6b0e2508-3594-83ec-87d5-184f1acd4890`。
- Tracking Issue：`#1911`。
- 平台 required contexts：22 条，`strict: true`。

## 3. 已定稿实现

用户提供并定稿的本批实现包含以下两个修改文件：

1. `.github/workflows/document-management.yml`，15793 bytes。
2. `scripts/ci/test_work_item_uniqueness.py`，55617 bytes；只改写一个测试类的断言以匹配迁移后的写法。

### 3.1 两个 required-context job 的迁移

涉及的两个 job：

- `GOV-DOC-002 metadata checks`
- `Work-item claim uniqueness`

两个 job 各自新增以下步骤：

- `Self-check PR context resolution`
- `Resolve current PR context`

解析步骤使用既有解析器 `scripts/ci/pr_context.py --github-env`，将以下值写入 `$GITHUB_ENV`：

- `PR_NUMBER`
- `PR_BODY`
- `BASE_SHA`
- `HEAD_SHA`

下游步骤通过 `$GITHUB_ENV` 继承解析结果。workflow 不再声明 `PR_NUMBER:` 行名。

### 3.2 事件字段回退与 SHA 使用

- `BASE_REF`、`PR_BASE_REF` 和 `PR_HEAD_REF` 改用 `${{ github.event.pull_request.X || github.event.merge_group.Y }}` 回退。
- census 与 metadata 步改用解析器提供的 `BASE_SHA`，并使用 `${BASE_SHA:-}` 兼容 push。
- `merge_group` 分支删除 `curl .../pulls?head=` 反查块，改用解析器给出的 `"$PR_NUMBER"`。
- 第 208 行注释中的字面 `github.event.pull_request` 改写。
- `pull_request` 事件下的取值与判定行为逐字不变。

### 3.3 merge_group 分支行为保持

`merge_group` 分支使用解析器提供的 `"$PR_NUMBER"`，不再通过 `curl .../pulls?head=` 自行反查。保留原有 `MG_HEAD_REF`、`BRANCH="${MG_HEAD_REF#refs/heads/}"`、`git cat-file` 验证、`--base "$MG_BASE" --head "$MG_HEAD"`、push branch 和事件分派结构。

解析器本身 `scripts/ci/pr_context.py` 未在本批修改范围内。

本批未使用 allowlist，也未使用 `# merge-group: not-supported` 注释豁免隐藏 finding。

## 4. 本地实测记录

以下文件大小、命令输出和检测结果均为用户提供的本批实测事实。

### 4.1 Payload dependency 检查

执行命令：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>
```

本批前输出：

```text
VIOLATION 24 violation(s) across 22 context(s)
```

本批前 `document-management.yml` 有 12 条 finding，分布在第 64、65、66、67、160、177、208、243、244、245 行；第 64、244 行各含 2 个 token。

本批后输出：

```text
VIOLATION 6 violation(s) across 22 context(s)
```

本批后 `document-management.yml` 有 0 条 finding。

本工作项自身的贡献是：`document-management.yml` 内 finding 数量由 12 条降至 0 条。全局计数在本批前基线（base `dac5e639d`）为 24；分支 rebase 到最新 `main`（`3ca7d935e829a920982c0d8b33996a7ecae4e4fe`，该 commit 已包含 session-evidence workflow 的迁移）后，在同一 protection JSON 下当前实测为 6。不得将全局计数从 24 到 6 的差额全部归因于本工作项。

剩余 6 条 finding 属于：

- `repository-hygiene.yml`：5 条
- `session-identity-ratchet.yml`：1 条

`session-evidence.yml` 已无 finding；其迁移已由 main 上的既有工作完成，不属于本工作项功劳。

本工作项不处理上述剩余 finding。

### 4.2 Work-item claim uniqueness 测试

执行命令：

```text
python scripts/ci/test_work_item_uniqueness.py
```

用户提供结果：

```text
Ran 64 tests
OK
```

### 4.3 Document management 测试

执行命令：

```text
python scripts/test_check_document_management.py
```

用户提供结果：

```text
391/391;1 skipped
```

### 4.4 增量 GOV-DOC-002 检查

执行命令：

```text
python scripts/check_document_management.py --require-changed dac5e639d
```

用户提供结果：

```text
PASS (incremental): no GOV-DOC-002 violations; 1221 classified, 364 unclassified
```

### 4.5 Merge-group coverage 检查

执行命令：

```text
python scripts/ci/check_merge_group_coverage.py
```

用户提供结果：

```text
MERGE GROUP COVERAGE: PASS 22 context(s)
```

### 4.6 Required-context merge_group wiring 检查

执行命令：

```text
python scripts/check_required_contexts_merge_group.py
```

用户提供结果：

```text
REQUIRED CONTEXT MERGE_GROUP WIRING: PASS (22 platform-required contexts)
```

### 4.7 Payload dependency 检测器测试

执行命令：

```text
python scripts/ci/test_check_merge_group_payload_dependencies.py
```

用户提供结果：

```text
Ran 14 tests
OK
```

### 4.8 平台 required-context 测量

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

本工作项本批实现只覆盖以下两个修改文件：

- `.github/workflows/document-management.yml`
- `scripts/ci/test_work_item_uniqueness.py`

本工作项的工作记录还包括：

- `14-ai-development/work-items/AID-2026-494/manifest.yaml`
- `14-ai-development/work-items/AID-2026-494/evidence.md`
- `14-ai-development/work-items/AID-2026-494/session-evidence.md`
- `14-ai-development/work-items/AID-2026-494/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

明确非目标与禁止事项：

- 不修改 `scripts/ci/pr_context.py`。
- 不修改任何其他 workflow。
- 不修改 `PR-GOVERNANCE-001.md`。
- 不修改平台 protected-branch settings、required contexts 或 rulesets。
- 不使用 allowlist 或 `# merge-group: not-supported` 豁免隐藏 finding。
- 不处理剩余 12 条 finding。
- 不改变 `pull_request` 事件下的取值与判定行为。
- 不将无法解析的 PR 上下文视为合法空数据。

## 6. 会话身份与证据边界

- Implementing ChatGPT session：`6b0e2508-3594-83ec-87d5-184f1acd4890`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- 身份由执行代理记录、非平台强制。

上述身份和 attribution 是工作记录中的来源声明，不表示 GitHub 平台已强制验证实现会话身份。

本文件所列文件大小、测试结果、finding 数量、确定性检查结果和平台 required-context 数量均来自用户提供的已完成测量，不构成独立复验或平台 CI 运行证明。

## 7. 尚未发生事项

本记录不声称以下事项已完成：

- GitHub Actions workflow 执行；
- 独立审查或 exact-Head review；
- Owner 验收；
- PR 合并；
- Issue 关闭。

工作项保持 `IN_PROGRESS`；review 保持 `PENDING`；acceptance authority 保持 `NOT_ASSIGNED`；CI 状态保持 `NOT_RUN`。
