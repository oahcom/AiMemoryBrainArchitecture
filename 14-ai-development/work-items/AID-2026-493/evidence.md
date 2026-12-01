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
        - "14-ai-development/work-items/AID-2026-493/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件记录执行代理提供的 workflow 变更、文件清单、本地测试、确定性检查和平台 required-context 测量；未将其表述为 GitHub Actions 执行、独立复验、独立审查、Owner 验收、合并或 Issue 关闭。"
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
      - "payload-dependency"
      - "fail-closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-493 — 实现与验证证据

## 1. 工作项身份与授权

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- 工作项：`AID-2026-493`。
- 标题：`Resolve Session Evidence PR Context for Merge Group Required Checks`。
- Tracking Issue：`#1905`。
- claim ref：`refs/heads/aid-claims/AID-2026-493`。
- 交付分支：`feat/2026-12-01-aid-2026-493-session-evidence-merge-group`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话：`6b0e2516-0ab4-83ec-96f1-64d5c5c8049a`。
- 工作分类：`CI/GOVERNANCE`。
- 风险等级：`R1`。
- 本工作项由用户授权的 operator 负责交付和执行验证；实现会话负责提供治理记录文本，不代表平台身份认证。

## 2. 本批交付文件

本批只修改一个既有 workflow，并新增或更新五项治理记录：

| 文件 | 变更 | 字节数 |
|---|---|---:|
| `.github/workflows/session-evidence.yml` | 修改 | 16451（修改后） |
| `14-ai-development/work-items/AID-2026-493/manifest.yaml` | 新增 | 由执行代理记录 |
| `14-ai-development/work-items/AID-2026-493/evidence.md` | 新增 | 由执行代理记录 |
| `14-ai-development/work-items/AID-2026-493/session-evidence.md` | 新增 | 由执行代理记录 |
| `14-ai-development/work-items/AID-2026-493/prompt-v1.md` | 新增 | 由执行代理记录 |
| `14-ai-development/work-items/INDEX.md` | 修改 | 由执行代理记录 |

本批变更路径严格限定为以上六项。未将其他 workflow、解析器或 validator 文件纳入本批修改。

## 3. Session Evidence PR 上下文解析契约

### 3.1 pull_request 事件

- `pull_request` 路径保持原有行为。
- PR base SHA 继续取自 `github.event.pull_request.base.sha`。
- PR head SHA 继续取自 `github.event.pull_request.head.sha`。
- PR number 和 body 由现有 PR 上下文解析流程提供。
- 不改变 pull_request 事件下既有 validator 输入的值或语义。

### 3.2 merge_group 事件

- `merge_group` 事件不提供可直接依赖的 `github.event.pull_request` 对象。
- 通过 `scripts/ci/pr_context.py --github-env` 解析当前关联 PR。
- PR 关联解析使用 `GET /repos/{owner}/{repo}/commits/{sha}/pulls`。
- head SHA 使用 `github.event.pull_request.head.sha || github.event.merge_group.head_sha` 安全回退。
- base SHA 使用 `github.event.pull_request.base.sha || github.event.merge_group.base_sha` 安全回退。
- 解析器将 `PR_NUMBER`、`PR_BODY`、`BASE_SHA` 和 `HEAD_SHA` 写入 `$GITHUB_ENV`，供后续 workflow steps 使用。
- 无法唯一识别关联 PR 时返回 exit 2。
- 关联 PR 缺失或存在歧义时不得将其表示为成功解析的空 body。
- 解析失败不得使 validator 的 Issue-declaration 或 path-declaration 检查因空 body 而被跳过。

### 3.3 Workflow 步骤顺序与环境变量

- `Session Evidence self-test (base)` 和 `Session Evidence` 的 trusted-base checkout 均改用：

  ```text
  ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha }}
  ```

- `Session Evidence` job 在 validator 前增加 `Self-check PR context resolution`：

  ```text
  python3 scripts/ci/test_pr_context.py
  ```

- 随后增加 `Resolve current PR context`：

  ```text
  python3 scripts/ci/pr_context.py --github-env
  ```

- 解析步骤使用 `GITHUB_TOKEN`，并接收 `PR_BASE_SHA`、`PR_HEAD_SHA` 两项输入。
- `Validate session evidence` 不再直接设置 `PR_NUMBER: ${{ github.event.pull_request.number }}`，而使用 resolver 写入 `$GITHUB_ENV` 的 `PR_NUMBER`。
- `Bind the verdict to the body it judged` 不再直接注入 `PR_NUMBER`，继续保留 `GH_TOKEN`、resolver 提供的 `PR_NUMBER` 和原有 `GITHUB_REF` shell fallback。
- merge-group body-binding 路径仍要求 `$RUNNER_TEMP/merge-group-members.json` 存在。
- merge-group body-binding 路径仍持久化每个成员的 body digest。
- `scripts/governance/merge_group/candidate.py` 和 `MERGE_GROUP_MEMBERS_JSON` 的候选解析流程不变。
- workflow 不包含 `PR_BODY:`、`PR_NUMBER:`、`HEAD_SHA:` 或 `BASE_SHA:` 环境变量注入行名。

### 3.4 保持不变的保护条件

- `Session Evidence self-test (head)` 未修改。
- `permissions: pull-requests: read` 未修改。
- `Session Evidence` job 名称未修改。
- `Session Evidence self-test (base)` job 名称未修改。
- 既有 required-context 名称未修改。
- 未新增 allowlist。
- 未新增 `# merge-group: not-supported` 豁免。
- 平台 protected-branch 设置及 required contexts 未修改。

## 4. Payload dependency 检查

执行代理执行：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <platform protection JSON>
```

本批之前：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

本批之后：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 18 violation(s) across 22 context(s)
```

本批使检测结果减少 6 条 finding，覆盖 22 个 required contexts。

用户提供的具体 finding 清除记录：

| workflow 文件行 | 原 finding | 数量 |
|---|---|---:|
| `session-evidence.yml:41` | 单个 payload dependency token | 1 |
| `session-evidence.yml:113` | 单个 payload dependency token | 1 |
| `session-evidence.yml:122` | `github.event.pull_request`、`PR_NUMBER` | 2 |
| `session-evidence.yml:202` | `github.event.pull_request`、`PR_NUMBER` | 2 |
| 合计 | 已清除 finding | 6 |

上述 6 条 finding 原先分布于：

- `Session Evidence self-test (base)`。
- `Session Evidence`。

本批之后，`session-evidence.yml` 的 payload-dependency findings 为 0。

剩余 18 条 finding 不属于本批范围：

| 文件 | 剩余 findings |
|---|---:|
| `document-management.yml` | 12 |
| `repository-hygiene.yml` | 5 |
| `session-identity-ratchet.yml` | 1 |
| 合计 | 18 |

本批不修改这些 workflow，不处理剩余 findings，也不通过 allowlist 或 `# merge-group: not-supported` 豁免隐藏 findings。

## 5. 本地单元测试

所有以下测试结果均为 operator 执行后提供的实测结果。

### 5.1 Session Evidence 测试

执行命令：

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
```

结果：

```text
Ran 252 tests

OK
```

### 5.2 Merge-group 测试

执行命令：

```text
python -m unittest discover -s tests/merge_group -p "test_*.py"
```

结果：

```text
Ran 43 tests

OK
```

### 5.3 Session Evidence workflow-shape 单元测试

执行命令：

```text
cd scripts && python -m unittest test_check_session_evidence_workflow_shape
```

结果：

```text
Ran 26 tests

OK
```

### 5.4 Session Evidence workflow-shape 检查器

执行命令：

```text
python scripts/check_session_evidence_workflow_shape.py
```

结果：

```text
SESSION EVIDENCE WORKFLOW SHAPE: PASS
```

以上四项为 operator 提供的本地执行结果，不代表 GitHub Actions 已执行。

## 6. Required contexts 与保护状态

执行代理报告平台保护分支读取结果：

```text
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

返回：

```text
22 required contexts
strict: true
```

该结果用于记录本批工作所依据的平台保护状态。

本批没有修改平台 protected-branch settings、required contexts 或 rulesets，也没有更改任何 required workflow job name。

检测结果从 24 降至 18，意味着本批针对 `session-evidence.yml` 的 6 条 findings 已从所提供的检查结果中清除，不代表剩余 18 条 findings 已解决。

## 7. 变更边界

本批涉及以下六个路径：

1. `.github/workflows/session-evidence.yml`
2. `14-ai-development/work-items/AID-2026-493/manifest.yaml`
3. `14-ai-development/work-items/AID-2026-493/evidence.md`
4. `14-ai-development/work-items/AID-2026-493/session-evidence.md`
5. `14-ai-development/work-items/AID-2026-493/prompt-v1.md`
6. `14-ai-development/work-items/INDEX.md`

本批不修改：

- `scripts/ci/pr_context.py`
- `scripts/governance/session_evidence/*`
- 任何其他 workflow
- 平台 protected-branch settings
- 平台 required contexts 或 rulesets
- 剩余 18 条 payload-dependency findings

本批不使用 allowlist 或 `# merge-group: not-supported` 豁免。

本批不改变 pull_request 路径的既有行为，不改变 merge-group candidate resolver，不改变每个 merge-group 成员的 body digest binding。

## 8. 验证边界

本记录所列文件清单、字节数、测试结果、detector 结果及平台 required-context 测量均来自用户授权 operator 提供的已完成执行记录。

必须区分本地测试通过与 GitHub Actions workflow 实际执行。

以下事项尚未发生或未得到证明，不得从本记录推断为已完成：

- GitHub Actions workflow execution：`NOT_RUN`。
- 独立 exact-Head review：`PENDING`。
- 独立 reviewer 身份：`NOT_ASSIGNED`。
- Owner acceptance：`NOT_ASSIGNED`。
- PR merge：`NOT_CLAIMED`。
- Tracking Issue #1905 closure：`NOT_CLAIMED`。
- Prompt provenance：`NOT_VERIFIED`。

本记录不把 operator 执行的本地单元测试表述为 GitHub 平台 required check 的执行结果。

## 9. 结论边界

本批对一个既有 required workflow 完成了有界的 CI-governance 修正。

`pull_request` 路径保留原有行为；`merge_group` 路径通过既有 PR-context resolver 获取关联 PR 上下文，并将解析结果写入 `$GITHUB_ENV`。关联 PR 无法唯一解析时返回 exit 2，避免 unresolved association 被错误表示为空 body，从而使 validator 的 Issue-declaration 和 path-declaration 检查无法被空 body 绕过。

operator 提供的 payload-dependency 检测结果从 24 条降至 18 条，覆盖 22 个 required contexts；`session-evidence.yml` 的 6 条 finding 全部清除，剩余 18 条属于其他 workflow。

四项本地测试及 workflow-shape 检查均报告通过。

这些结果不代表所有 required workflows 已经达到 merge-group 安全状态，不代表 GitHub Actions 已执行，也不代表独立审查、Owner 验收、PR 合并或 Issue 关闭已经完成。

## Session role / use case

本会话承担 `AID-2026-493` 的治理记录撰写与证据边界整理角色。

工作目标是依据用户提供的固定基线、授权事实、已定稿 workflow 变更和 operator 已执行的测量结果，形成五项治理交付物：

- `manifest.yaml`
- `evidence.md`
- `session-evidence.md`
- `prompt-v1.md`
- `INDEX.md` 追加行

本会话不负责执行仓库命令、不直接修改仓库文件、不重新实现 workflow、不执行测试，也不将 operator 尚未执行的 CI 或审查活动记录为已完成。

## Actual AI input

- 用户授权目标：为 `oahcom/AiMemoryBrainArchitecture` 的 `AID-2026-493` 编制完整治理记录。
- 固定 base branch：`main`。
- 固定 base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- Tracking Issue：`#1905`。
- Claim ref：`refs/heads/aid-claims/AID-2026-493`。
- Delivery branch：`feat/2026-12-01-aid-2026-493-session-evidence-merge-group`。
- 日期：`2026-12-01`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- Implementing ChatGPT session：`6b0e2516-0ab4-83ec-96f1-64d5c5c8049a`。
- Class：`CI/GOVERNANCE`。
- Risk：`R1`。
- 用户明确指定唯一实现 workflow：`.github/workflows/session-evidence.yml`，修改后 16451 bytes。
- 用户提供六个精确变更路径，不允许扩展范围。
- 用户提供 workflow 变更契约：
  - 两个 trusted-base checkout 步骤采用 `github.event.pull_request.base.sha || github.event.merge_group.base_sha`。
  - 增加 PR-context resolver 自检步骤。
  - 增加 `python3 scripts/ci/pr_context.py --github-env` 上下文解析步骤。
  - PR_BASE_SHA 和 PR_HEAD_SHA 使用 pull_request 与 merge_group 字段安全回退。
  - resolver 将 PR_NUMBER、PR_BODY、BASE_SHA、HEAD_SHA 写入 `$GITHUB_ENV`。
  - validator 和 body-binding 步骤不再直接注入 PR_NUMBER。
  - 保持 merge-group member manifest 要求及每个成员的 body digest persistence。
  - 保持 Session Evidence self-test (head) 和 pull-requests: read 权限。
  - 不修改 merge-group candidate resolver。
  - 不增加 allowlist 或 `# merge-group: not-supported` 豁免。
- 用户提供 detector 前后结果：
  - 修改前：24 findings across 22 contexts。
  - 修改后：18 findings across 22 contexts。
  - session-evidence.yml 清除 6 findings。
  - 剩余 18 findings 分布于 document-management.yml、repository-hygiene.yml、session-identity-ratchet.yml。
- 用户提供四项本地测试结果：
  - Session Evidence：252 tests，OK。
  - Merge-group：43 tests，OK。
  - Workflow-shape unit tests：26 tests，OK。
  - Workflow-shape checker：SESSION EVIDENCE WORKFLOW SHAPE: PASS。
- 用户提供平台保护分支读取结果：22 required contexts，strict: true。
- 用户明确要求不得声称 GitHub Actions 执行、独立 review、Owner acceptance、merge 或 Issue closure。
- 用户明确要求保留 prompt provenance 为 NOT_VERIFIED，并在 prompt 摘要中使用待回填的 SHA-256、bytes 和 Git blob SHA-1 占位符。

## AI-visible output

- 形成 `manifest.yaml`，记录工作项身份、授权、固定基线、风险、范围、实现契约、证据、文档、会话、review 和 implementation 状态。
- 形成 `evidence.md`，记录六个变更路径、workflow 上下文解析契约、detector 前后 finding 数量、清除的六条 findings、四项本地测试、平台保护状态及验证边界。
- 形成 `session-evidence.md`，记录本会话角色、用户提供的输入、模型可见输出及 provenance caveats。
- 形成 `prompt-v1.md`，记录授权目标、固定基线、执行对象、边界、交付清单及测量结果，并明确其为工作记录快照而非原始 prompt 全文。
- 形成 INDEX 单行，记录工作项、交付状态、detector 改善、prompt provenance 占位符、review 状态及 acceptance 状态。
- 保留 `implementation.status: IN_PROGRESS`。
- 保留 `implementation.ci_status: NOT_RUN`。
- 保留 `review.status: PENDING`。
- 保留 `review.reviewer_identity: NOT_ASSIGNED`。
- 保留 `acceptance_authority: NOT_ASSIGNED`。
- 保留空的 `merge_commit` 和 `implementation_commit`。
- 不将剩余 18 条 findings 归入本工作项。
- 不声称 GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭。

## Provenance and verification boundary

本会话 ID 和 attribution 依据用户提供的固定事实记录。

用户作为 operator 负责逐字交付模型文本、执行仓库操作和运行测试。本会话没有执行任何命令，没有直接访问或修改仓库，没有运行测试，也没有独立验证 operator 提供的测量结果。

本文件属于会话工作记录，不构成平台身份认证、独立复验、GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭的证明。

Prompt provenance 为 `NOT_VERIFIED`。`prompt-v1.md` 是授权目标与执行边界的工作记录快照，不应被解释为原始 prompt 的逐字存档。


