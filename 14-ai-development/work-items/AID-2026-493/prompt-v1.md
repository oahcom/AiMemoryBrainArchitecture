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
        - "14-ai-development/work-items/AID-2026-493/prompt-v1.md"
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
      - "AID-2026-493"
      - "merge_group"
      - "session-evidence"
      - "fail-closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-493 — Session Evidence Merge-Group PR Context Resolution

## 1. 授权目标

为 `oahcom/AiMemoryBrainArchitecture` 的既有 Session Evidence required workflow 修复 merge_group 事件下 PR 上下文解析缺失问题。

工作项目标是确保 merge_group required-check 执行时，Session Evidence validator 能获得与当前 merge-group 候选对应的真实 PR 上下文，而不是将缺失的 pull_request-only 字段解释为空值。

具体要求：

- `pull_request` 路径保留原有行为。
- `merge_group` 路径通过既有 PR-context resolver 唯一解析关联 PR。
- 使用 `scripts/ci/pr_context.py --github-env` 将解析结果写入 `$GITHUB_ENV`。
- 无法唯一解析关联 PR 时 fail-closed，返回 exit 2。
- 不允许空 PR body 作为 unresolved association 的替代表示。
- 保证 validator 的 Issue-declaration 和 path-declaration 检查不会因 unresolved association 被跳过。
- 保留 Session Evidence 既有 required-check 身份、merge-group candidate resolver 和每成员 body digest binding。

本文件是本工作项授权目标与执行边界的工作记录快照，不是原始 prompt 全文。

## 2. 固定基线与执行对象

- Repository：`oahcom/AiMemoryBrainArchitecture`。
- Work item：`AID-2026-493`。
- Title：`Resolve Session Evidence PR Context for Merge Group Required Checks`。
- Tracking Issue：`#1905`。
- Claim ref：`refs/heads/aid-claims/AID-2026-493`。
- Base branch：`main`。
- Base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- Delivery branch：`feat/2026-12-01-aid-2026-493-session-evidence-merge-group`。
- Date：`2026-12-01`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- Implementing ChatGPT session：`6b0e2516-0ab4-83ec-96f1-64d5c5c8049a`。
- Class：`CI/GOVERNANCE`。
- Risk：`R1`。
- Platform protection：22 required contexts，`strict: true`。

## 3. 执行边界与实现契约

本工作项的实现已经固定并测量。模型的任务是编制治理记录，不重新实现 workflow、不执行命令，也不扩大变更范围。

### 3.1 唯一 workflow 修改

唯一实现 workflow：

`.github/workflows/session-evidence.yml`

修改后文件大小：16451 bytes。

具体修改如下：

1. `Session Evidence self-test (base)` 和 `Session Evidence` 两个 trusted-base checkout 步骤，将 `ref:` 从原来的 merge_group 优先表达式改为：

   ```text
   ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha }}
   ```

   pull_request 事件仍取 PR base SHA；merge_group 事件仍取 queue base SHA。

2. `Session Evidence` job 在 validator 前增加：

   ```text
   Self-check PR context resolution
   python3 scripts/ci/test_pr_context.py
   ```

3. `Session Evidence` job 随后增加：

   ```text
   Resolve current PR context
   python3 scripts/ci/pr_context.py --github-env
   ```

   resolver 使用以下输入：

   - `GITHUB_TOKEN`
   - `PR_BASE_SHA: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha }}`
   - `PR_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}`

4. resolver 将以下值写入 `$GITHUB_ENV`：

   - `PR_NUMBER`
   - `PR_BODY`
   - `BASE_SHA`
   - `HEAD_SHA`

5. `Validate session evidence` 不再直接设置：

   ```text
   PR_NUMBER: ${{ github.event.pull_request.number }}
   ```

   PR_NUMBER 改由 resolver 写入的 `$GITHUB_ENV` 提供。其他 validator 输入保持不变：

   - `GITHUB_TOKEN`
   - `GITHUB_REPOSITORY`
   - `GITHUB_EVENT_NAME`
   - `MERGE_GROUP_BASE_SHA`
   - `MERGE_GROUP_HEAD_SHA`
   - `MERGE_GROUP_BASE_REF`
   - `MERGE_GROUP_HEAD_REF`

6. `Bind the verdict to the body it judged` 不再直接注入 PR_NUMBER，继续保留 GH_TOKEN、resolver 提供的 PR_NUMBER 和原有 GITHUB_REF shell fallback。

7. merge-group body-binding 路径继续要求：

   ```text
   $RUNNER_TEMP/merge-group-members.json
   ```

   并继续持久化每个成员的 body digest。

### 3.2 明确保持不变的内容

- `Session Evidence self-test (head)` 不变。
- `permissions: pull-requests: read` 不变。
- merge-group candidate resolver 流程不变。
- `scripts/governance/merge_group/candidate.py` 不变。
- `MERGE_GROUP_MEMBERS_JSON` 使用方式不变。
- 每个 merge-group 成员的 body digest binding 不变。
- 现有 job names 不变。
- 现有 platform required-context names 不变。
- 平台 protected-branch settings 不变。
- 平台 required contexts 不变。

### 3.3 Fail-closed 解析要求

- pull_request 路径保留原有 PR-context 值。
- merge_group 路径通过 `scripts/ci/pr_context.py --github-env` 解析关联 PR。
- 关联查询使用：

  ```text
  GET /repos/{owner}/{repo}/commits/{sha}/pulls
  ```

- 关联 PR 必须能够唯一解析。
- 0 个候选 PR 或多个候选 PR 均不能被解释为成功解析。
- 无法唯一解析时返回 exit 2。
- 不得将 unresolved association 伪装为成功的空 body。
- validator 的 Issue-declaration 和 path-declaration checks 不得因为 unresolved PR body 而跳过。
- resolver 必须提供 PR_NUMBER、PR_BODY、BASE_SHA、HEAD_SHA 给后续步骤。

### 3.4 禁止的范围扩展

- 不修改 `scripts/ci/pr_context.py`。
- 不修改 `scripts/governance/session_evidence/*`。
- 不修改任何其他 workflow。
- 不修改 platform protected-branch settings、required contexts 或 rulesets。
- 不处理其他 workflow 的 payload-dependency findings。
- 不使用 allowlist。
- 不使用 `# merge-group: not-supported` exemption。
- 不声称 GitHub Actions 执行或独立审查已完成。

## 4. 已交付文件清单

本批仅涉及以下六个路径：

1. `.github/workflows/session-evidence.yml`，修改，16451 bytes。
2. `14-ai-development/work-items/AID-2026-493/manifest.yaml`。
3. `14-ai-development/work-items/AID-2026-493/evidence.md`。
4. `14-ai-development/work-items/AID-2026-493/session-evidence.md`。
5. `14-ai-development/work-items/AID-2026-493/prompt-v1.md`。
6. `14-ai-development/work-items/INDEX.md`。

本工作项不将共享 resolver、validator 或其他 workflow 的修改纳入本批交付。

## 5. 已提供的测量结果

### 5.1 Payload dependency detector

执行命令：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <platform protection JSON>
```

修改前：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

修改后：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 18 violation(s) across 22 context(s)
```

本批清除 6 条 finding：

| 行 | 原 finding |
|---|---|
| 41 | 1 token |
| 113 | 1 token |
| 122 | `github.event.pull_request`、`PR_NUMBER` |
| 202 | `github.event.pull_request`、`PR_NUMBER` |

涉及 required contexts：

- `Session Evidence self-test (base)`
- `Session Evidence`

修改后 `session-evidence.yml` findings 为 0。

剩余 18 条：

- `document-management.yml`：12。
- `repository-hygiene.yml`：5。
- `session-identity-ratchet.yml`：1。

这些 findings 不属于本工作项范围。

### 5.2 Session Evidence 单元测试

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
```

结果：

```text
Ran 252 tests

OK
```

### 5.3 Merge-group 单元测试

```text
python -m unittest discover -s tests/merge_group -p "test_*.py"
```

结果：

```text
Ran 43 tests

OK
```

### 5.4 Workflow-shape 单元测试

```text
cd scripts && python -m unittest test_check_session_evidence_workflow_shape
```

结果：

```text
Ran 26 tests

OK
```

### 5.5 Workflow-shape 检查器

```text
python scripts/check_session_evidence_workflow_shape.py
```

结果：

```text
SESSION EVIDENCE WORKFLOW SHAPE: PASS
```

### 5.6 Platform protection 读取

用户提供的 API 读取：

```text
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

结果：

```text
22 required contexts
strict: true
```

## 6. 会话身份与证据边界

- Implementing ChatGPT session：`6b0e2516-0ab4-83ec-96f1-64d5c5c8049a`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- operator 负责逐字交付模型输出并执行仓库命令。
- 模型负责治理记录的内容编制。
- 模型未执行任何命令。
- 模型未运行任何测试。
- 模型未直接修改仓库文件。
- 所有 detector、unit-test、workflow-shape 和平台保护测量均由 operator 执行并提供。
- Prompt provenance 为 `NOT_VERIFIED`。

上述身份、授权和执行来源是工作记录中的来源声明，不表示 GitHub 平台已强制验证实现会话身份。

## 7. 尚未发生事项

本记录不声称以下事项已经完成：

- GitHub Actions workflow execution；
- 独立审查或 exact-Head review；
- Reviewer assignment；
- Owner acceptance；
- PR merge；
- Tracking Issue #1905 closure。

工作项保持 `IN_PROGRESS`；review 保持 `PENDING`；reviewer identity 保持 `NOT_ASSIGNED`；acceptance authority 保持 `NOT_ASSIGNED`；CI 状态保持 `NOT_RUN`。

## 8. 记录用途说明

本文件用于记录本工作项的授权目标、固定执行边界、已提供的交付清单和 operator 实测结果。

本文件不是原始 prompt 全文，也不是 GitHub Actions 日志、独立审查报告或 Owner 验收记录。


