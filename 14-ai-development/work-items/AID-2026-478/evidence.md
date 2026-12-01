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
        - "14-ai-development/work-items/AID-2026-478/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件记录执行代理提供的本地测试、离线检测和平台 required-context 数量；未将其表述为 GitHub Actions 执行、独立复验、独立审查、Owner 验收、合并或 Issue 关闭。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-478"
      - "merge-group"
      - "payload dependency"
      - "required contexts"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-478 — 实现与验证证据

## 1. 工作项身份与授权

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`25b95678c5b7411bc50532c1beb9a5d2de9c7ebc`。
- 工作项：`AID-2026-478`。
- claim ref：`refs/heads/aid-claims/AID-2026-478`。
- 交付分支：`feat/2026-12-01-merge-group-payload-dependencies`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话：`6b0e06fd-aca0-83ec-b328-9b67925c445d`。

## 2. 本批交付文件

本批新增三个文件，不修改任何既有文件：

| 文件 | 已确认字节数或说明 |
|---|---:|
| `scripts/ci/check_merge_group_payload_dependencies.py` | 24547 bytes |
| `scripts/ci/test_check_merge_group_payload_dependencies.py` | 14973 bytes |
| `.github/workflows/merge-group-payload-dependencies.yml` | 未提供字节数 |

## 3. 平台 required-context 事实

执行代理确认：

- API：`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`。
- 当前 required context 数量：**22 条**。

该数字用于本次离线检测输入，不推导其他分支、其他时间或其他 ruleset 的 required-context 状态。

## 4. 本地单元测试

执行代理执行：

```text
python -m unittest discover -s scripts/ci -p "test_check_merge_group_payload_dependencies.py"
```

结果：

```text
Ran 14 tests
OK
```

14 个测试方法名逐字记录如下：

1. `test_all_safe_references_pass`
2. `test_pull_request_reference_without_fallback_reports_line`
3. `test_merge_group_fallback_passes`
4. `test_github_sha_fallback_passes`
5. `test_empty_fallback_is_a_violation`
6. `test_pr_body_environment_injection_is_a_violation`
7. `test_head_sha_pr_binding_violates_but_merge_group_binding_passes`
8. `test_gh_pr_view_and_pulls_number_are_violations`
9. `test_job_exemption_and_empty_reason`
10. `test_allowlist_valid_expired_and_stale_entries`
11. `test_http_401_returns_incomplete`
12. `test_rate_limit_retries_three_times_then_returns_incomplete`
13. `test_offline_requires_context_file_and_accepts_explicit_file`
14. `test_detector_workflow_does_not_read_pull_request_payload`

## 5. 离线检测实测

执行代理使用 22 条 required-context 名单执行：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --offline --contexts-file <22 条名单>
```

实测输出：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 42 violation(s) across 22 context(s)
```

退出码：`1`。

命中的既有 workflow 包括：

- `bilingual-docs.yml`
- `branch-freshness.yml`
- `document-management.yml`
- `repository-hygiene.yml`
- `session-evidence.yml`
- `session-identity-ratchet.yml`

42 条 findings 是本工作项要暴露的**存量债务**，不是本批新增 workflow 或检测器引入的缺陷。此处记录的是给定离线名单上的一次检测结果，不声称这些既有 workflow 已经完成修复。

## 6. 检测器契约记录

### 6.1 名单来源与不完整状态

- live 模式从 branch protection API 获取 required contexts。
- 支持 `--protection-file`。
- 支持 `--contexts-file`。
- HTTP 403 rate-limit 按 5s、15s、45s 退避重试；重试后仍不能取得平台事实时返回 INCOMPLETE，exit 2。
- HTTP 401/404、网络错误、载荷不可解析、workflow 解析失败、required-context 名单为空，均返回 INCOMPLETE，exit 2。
- `--offline` 必须提供 `--contexts-file`；缺少名单返回 exit 2。

### 6.2 检查范围

只检查同时满足以下条件的 job：

1. 提供一个 required context；
2. 声明 `merge_group`。

### 6.3 检测 token

检测器识别：

- `github.event.pull_request`
- `github.event.number`
- `github.head_ref`
- `github.base_ref`
- `PR_BODY`
- `PR_NUMBER`
- `PR_TITLE`
- `HEAD_SHA`
- `BASE_SHA`
- `gh pr view`
- `pulls/{number}`

finding 格式：

```text
PAYLOAD_DEPENDENCY <context> (<file>:<line>) <token>
```

### 6.4 回退、豁免与 allowlist

- 非空 `||` 回退判为 SAFE。
- 空回退（`''`、`""`、`null`、`0`、空白）不判为 SAFE。
- 支持同行或同 job 注释：`# merge-group: not-supported (<理由>)`。
- allowlist 路径：`scripts/ci/config/merge-group-payload-allowlist.yaml`。
- allowlist 条目字段：`job`、`token`、`reason`、`work_item_id`、`expires_on`。
- 过期条目与陈旧条目不匹配，相关 finding 保持 VIOLATION。

### 6.5 退出码

| 退出码 | 语义 |
|---:|---|
| 0 | 无 PAYLOAD_DEPENDENCY finding，正常通过 |
| 1 | 存在 PAYLOAD_DEPENDENCY finding |
| 2 | INCOMPLETE；不能确认所需平台事实或不能完整解析检查对象 |

## 7. Workflow 语义

新增 workflow：

`.github/workflows/merge-group-payload-dependencies.yml`

- job 名：`Merge group payload dependencies`。
- 同时声明 `pull_request` 与 `merge_group`。
- workflow 自身不读取 pull-request payload 字段。
- 单元测试步骤保持硬失败。
- live 检查步骤区分退出码：
  - exit 0：正常通过；
  - exit 1：输出 `::warning::`，将汇总行写入 `$GITHUB_STEP_SUMMARY`，job 保持绿色，使存量债务可见；
  - exit 2：硬失败，不能把平台事实不可用误判为通过。

exit 1 的可见告警不是债务已经修复或被豁免的证明；它仅避免在存量债务清理前使检测器首次交付永久失败。INCOMPLETE 仍然 fail-closed。

## 8. 验证边界

已确认的验证只有本文件第 4、5 节列出的本地单元测试和离线检测，以及第 3 节的 required-context 数量。

以下事项尚未发生，不得从本记录推断为已完成：

- GitHub Actions workflow 执行结果；
- 独立审查或 exact-Head review；
- Owner 验收；
- PR 合并；
- Issue 关闭。

## 9. 避让清单

本批不吸收、不改写、不顺带处理以下既有 Issue 的范围：

- `#1845`
- `#1750`
- `#1498`
- `#1884`
- `#1864`

本工作项的实现边界仅为新增检测器、对应测试和新 workflow，以及本工作项记录文件与 INDEX 新增行。上述既有 Issue 的修复与治理动作不属于本批授权范围。
