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
        - "14-ai-development/work-items/AID-2026-488/evidence.md"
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
      - "AID-2026-488"
      - "merge_group"
      - "payload dependency"
      - "repository hygiene"
      - "session identity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-488 — 实现与验证证据

## 1. 工作项身份与授权

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- 工作项：`AID-2026-488`。
- claim ref：`refs/heads/aid-claims/AID-2026-488`。
- 交付分支：`feat/2026-12-01-merge-group-payload-repository-hygiene`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话：`6b0e262f-9f18-83ec-ab83-0bd132ec5faa`。
- Tracking Issue：`1904`。

## 2. 本批交付文件

本批修改两个既有 workflow，复用由 AID-2026-479 引入的 `scripts/ci/pr_context.py`；该脚本本轮未修改。

| 文件 | 变更 | 字节数 |
|---|---|---:|
| `.github/workflows/repository-hygiene.yml` | 修改 | 25335 |
| `.github/workflows/session-identity-ratchet.yml` | 修改 | 3175 |

文书与会话证据文件的字节数由执行代理机械回填：

| 文件 | 字节数 |
|---|---:|
| `14-ai-development/work-items/AID-2026-488/manifest.yaml` | 14525 |
| `14-ai-development/work-items/AID-2026-488/evidence.md` | 8242 |
| `14-ai-development/work-items/AID-2026-488/session-evidence.md` | 6596 |
| `14-ai-development/work-items/AID-2026-488/prompt-v1.md` | 7623 |

实现由用户提供并定稿；本记录不重新定义代码实现，也不扩大文件范围。

## 3. Repository hygiene workflow

目标 workflow：`.github/workflows/repository-hygiene.yml`。

job 可见名保持为 `Repository hygiene (hard gate)`。

### 3.1 Check committed repository hygiene and new-file admission

该步骤的环境变量行名由 `BASE_SHA`、`HEAD_SHA` 改为 `PR_BASE_SHA`、`PR_HEAD_SHA`。

对应表达式按 `merge_group → pull_request → push(before/sha)` 的降序三元结构重排，使每个 `github.event.pull_request.*` 命中点之后均有非空 `||` 兜底。

`run:` 使用 `$PR_BASE_SHA` 和 `$PR_HEAD_SHA`。

`push` 事件仍使用 `github.event.before` 与 `github.sha`。

### 3.2 Resolve current PR context

新增步骤 `Resolve current PR context`：

- 条件：`github.event_name == 'pull_request' || github.event_name == 'merge_group'`。
- 步骤环境变量仅包含 `GITHUB_TOKEN`。
- 执行命令：`python3 scripts/ci/pr_context.py --github-env`。
- 解析器将 `PR_NUMBER`、`PR_BODY`、`BASE_SHA`、`HEAD_SHA` 写入 `$GITHUB_ENV`。

该步骤复用既有 `scripts/ci/pr_context.py`，本轮没有修改该脚本。

### 3.3 Check PR body path claims

该步骤删除 `HEAD_SHA:` 和 `PR_BODY:` 两个环境变量注入行名，改为继承 `$GITHUB_ENV` 中的解析结果。

`push` 分支仍打印：

```text
SKIPPED(no-pull-request-body): push event
```

并 exit 0。

`merge_group` 分支仍调用：

```text
scripts/governance/merge_group/candidate.py --exec "python3 scripts/ci/check_pr_body_path_claims.py"
```

由 candidate runner 针对每个成员重新绑定 `PR_NUMBER` 和 `PR_BODY`，因此队列尾 PR 的正文不会冒充成员正文。

### 3.4 保持不变的部分

除上述明确列出的变更外，repository-hygiene workflow 的其余步骤、注释、`permissions:` 和 job 名逐字未变。

## 4. Session identity workflow

目标 workflow：`.github/workflows/session-identity-ratchet.yml`。

job 可见名保持为 `Session identity preflight`。

`Resolve trusted base commit` 的 `PR_BASE_SHA` 增加 `github.event.merge_group.base_sha` 兜底。

以下内容全部逐字未变：

- `EVENT_NAME` 分支；
- 40 位 SHA 校验；
- `git cat-file -e`；
- job `Session identity ratchet`；
- `pull_request` 事件下的原有取值。

## 5. Payload dependency 检查

平台保护查询：

```text
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

执行代理报告返回：

```text
22 required contexts
strict: true
```

执行代理使用的检查命令：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>
```

本批前的结果：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

本批后的结果：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 18 violation(s) across 22 context(s)
```

本批清除 6 条 finding，具体归属如下：

- `.github/workflows/repository-hygiene.yml` 改动前第 50、51、81、82 行，共 5 条；改动前第 82 行对应两条 finding，分别涉及 `github.event.pull_request` 与 `PR_BODY`。
- `.github/workflows/session-identity-ratchet.yml` 改动前第 55 行，共 1 条。

以上行号均指改动前位置，不表示修改后文件的行号。

剩余 18 条 finding 属于：

- `.github/workflows/document-management.yml`
- `.github/workflows/session-evidence.yml`

本批不修改这两个 workflow，不处理剩余 18 条 finding，也不通过 allowlist 或 `# merge-group: not-supported` 注释豁免隐藏它们。

## 6. 本地单元测试

执行代理执行：

```text
python -m unittest scripts.test_check_repository_hygiene
```

结果：

```text
Ran 138 tests
OK (skipped=1)
```

该结果是执行代理提供的本地测试结果，不代表 GitHub Actions 已执行。

## 7. 变更边界

本批只修改以下两个 workflow：

- `.github/workflows/repository-hygiene.yml`
- `.github/workflows/session-identity-ratchet.yml`

本批复用但不修改：

- `scripts/ci/pr_context.py`
- `scripts/ci/check_repository_hygiene.py`

本批不修改其他 workflow、其他检查器、平台保护分支配置、required contexts 或 rulesets。

本批不处理属于 `document-management.yml` 和 `session-evidence.yml` 的剩余 18 条 finding。

本批未使用 allowlist，也未使用 `# merge-group: not-supported` 注释豁免。

## 8. 验证边界

本记录所列测试和检查结果均为执行代理提供的本地测量或平台 API 测量。

以下事项尚未发生：

- GitHub Actions 未执行。
- 独立 exact-Head 审查未执行。
- 独立审查未完成。
- Owner 验收未完成。
- 尚未合并。
- Tracking Issue 尚未关闭。

不得从本记录推断上述事项已经完成。

## 9. 结论边界

本批针对两个既有 workflow 的 merge_group payload dependency 断点完成了限定范围的修正。执行代理报告的 finding 数量从 24 条减少至 18 条，减少的 6 条对应本批修改范围。

剩余 18 条 finding 属于 `document-management.yml` 和 `session-evidence.yml`，不在本工作项范围内。本批结果不代表所有 required contexts 已达到 merge-group 安全状态，也不代表 GitHub Actions、独立审查或 Owner 验收已经通过。
