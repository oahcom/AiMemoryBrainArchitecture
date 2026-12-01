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
        - "14-ai-development/work-items/AID-2026-488/prompt-v1.md"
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

# AID-2026-488 — Repository Hygiene 与 Session Identity 的 Merge-Group Payload 修正

## 1. 授权目标

为 `oahcom/AiMemoryBrainArchitecture` 中两个既有 workflow 的 merge_group payload dependency finding 提供限定范围修正：

- `.github/workflows/repository-hygiene.yml`
- `.github/workflows/session-identity-ratchet.yml`

本工作项复用既有 `scripts/ci/pr_context.py` 解析器。该解析器由 AID-2026-479 引入，本轮不得修改。目标是在不改变 pull_request 和 push 事件既有语义、不改变 merge-group candidate 成员 PR 正文重新绑定行为的前提下，清除本批覆盖的六条 finding。

本文件是授权目标和执行边界的工作记录快照，不是原始 prompt 全文。

## 2. 固定基线与执行对象

- Repository：`oahcom/AiMemoryBrainArchitecture`。
- Work item：`AID-2026-488`。
- Claim ref：`refs/heads/aid-claims/AID-2026-488`。
- Base branch：`main`。
- Base commit：`dac5e639dc4927a917e18fd47c87287521d59f6b`。
- Delivery branch：`feat/2026-12-01-merge-group-payload-repository-hygiene`。
- Date：`2026-12-01`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- Implementing ChatGPT session：`6b0e262f-9f18-83ec-ab83-0bd132ec5faa`。
- Tracking Issue：`1904`。
- Pull request：`PENDING`。

## 3. 已定稿实现

用户提供并定稿的实现仅修改以下两个 workflow：

1. `.github/workflows/repository-hygiene.yml`
2. `.github/workflows/session-identity-ratchet.yml`

### 3.1 Repository hygiene workflow

job 可见名保持 `Repository hygiene (hard gate)`。

步骤 `Check committed repository hygiene and new-file admission`：

- 环境变量行名由 `BASE_SHA`、`HEAD_SHA` 改为 `PR_BASE_SHA`、`PR_HEAD_SHA`。
- 表达式顺序为 `merge_group → pull_request → push(before/sha)`。
- 每个 `github.event.pull_request.*` 命中点之后均有非空 `||` 兜底。
- `run:` 使用 `$PR_BASE_SHA` 和 `$PR_HEAD_SHA`。
- `push` 事件仍取 `github.event.before` 和 `github.sha`。

新增 `Resolve current PR context` 步骤：

- 仅在 `pull_request` 或 `merge_group` 事件运行。
- 步骤环境变量仅包含 `GITHUB_TOKEN`。
- 执行 `python3 scripts/ci/pr_context.py --github-env`。
- 将 `PR_NUMBER`、`PR_BODY`、`BASE_SHA`、`HEAD_SHA` 写入 `$GITHUB_ENV`。
- 复用 AID-2026-479 引入的既有解析器；本轮不修改该脚本。

步骤 `Check PR body path claims`：

- 删除 `HEAD_SHA:` 和 `PR_BODY:` 两个环境变量注入行名，改为继承 `$GITHUB_ENV`。
- `push` 分支仍输出 `SKIPPED(no-pull-request-body): push event` 并 exit 0。
- `merge_group` 分支仍调用 `scripts/governance/merge_group/candidate.py --exec "python3 scripts/ci/check_pr_body_path_claims.py"`。
- candidate runner 继续按成员重新绑定 `PR_NUMBER` 和 `PR_BODY`，队列尾 PR 的正文不会冒充成员正文。

其余步骤、注释、`permissions:` 和 job 名逐字未变。

### 3.2 Session identity workflow

job 可见名保持 `Session identity preflight`。

`Resolve trusted base commit` 的 `PR_BASE_SHA` 增加 `github.event.merge_group.base_sha` 回退。

以下内容逐字未变：

- `EVENT_NAME` 分支；
- 40 位 SHA 校验；
- `git cat-file -e`；
- job `Session identity ratchet`；
- `pull_request` 事件下的原有取值。

## 4. 本地测量与 finding 变化

### 4.1 Required contexts

平台 API：

```text
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

用户提供的结果：

```text
22 required contexts
strict: true
```

### 4.2 Payload dependency 检查

执行命令：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>
```

本批前：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 24 violation(s) across 22 context(s)
```

本批后：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 18 violation(s) across 22 context(s)
```

本批清除六条 finding：

- repository-hygiene workflow 改动前第 50、51、81、82 行，共五条；改动前第 82 行的两条分别涉及 `github.event.pull_request` 与 `PR_BODY`。
- session-identity workflow 改动前第 55 行，共一条。

剩余 18 条 finding 属于：

- `.github/workflows/document-management.yml`
- `.github/workflows/session-evidence.yml`

本工作项不修改、不吸收剩余 18 条 finding。

### 4.3 本地测试

执行命令：

```text
python -m unittest scripts.test_check_repository_hygiene
```

用户提供结果：

```text
Ran 138 tests
OK (skipped=1)
```

该结果是本地测试记录，不代表 GitHub Actions 已执行。

## 5. 复用与变更边界

复用但不修改：

- `scripts/ci/pr_context.py`，由 AID-2026-479 引入。
- `scripts/ci/check_repository_hygiene.py`。

本工作项不修改其他 workflow、平台保护分支配置、required contexts 或 rulesets。

本工作项不使用 allowlist，也不使用 `# merge-group: not-supported` 注释豁免隐藏 finding。

本工作项不改变 pull_request 事件下的取值，不改变 push 事件的 base/head 来源，也不改变 merge-group candidate 对每个成员 PR_NUMBER 和 PR_BODY 的重新绑定。

## 6. 会话身份与证据边界

- Implementing ChatGPT session：`6b0e262f-9f18-83ec-ab83-0bd132ec5faa`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- 身份由执行代理记录、非平台强制。

上述身份和 attribution 是工作记录中的来源声明，不表示 GitHub 平台已强制验证实现会话身份。

本文件所列测试、finding 数量和平台 required-context 数量均来自用户提供的已完成测量，不构成独立复验或平台 CI 运行证明。

## 7. 尚未发生事项

以下事项均未发生：

- GitHub Actions 未执行。
- 独立 exact-Head 审查未执行，无独立审查。
- Owner 验收未执行。
- 尚未合并。
- Issue 尚未关闭。

工作项保持 `IN_PROGRESS`；review 保持 `PENDING`；reviewer identity 保持 `NOT_ASSIGNED`；acceptance authority 保持 `NOT_ASSIGNED`；CI 状态保持 `NOT_RUN`。
