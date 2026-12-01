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
        - "14-ai-development/work-items/AID-2026-478/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件是本工作项授权目标与执行边界的中文工作记录快照，不是原始 prompt 全文；其中的执行测量来自用户提供的已确认事实。"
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
      - "payload dependency detector"
      - "required contexts"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-478 — Merge Group Payload Dependency Detection

## 1. 授权目标

为 `oahcom/AiMemoryBrainArchitecture` 增加 merge-group payload dependency 检测能力。

`merge_group` 载荷没有 `pull_request` 对象。依赖 `PR_BODY`、`PR_NUMBER`、`github.event.pull_request.head.sha` 等 pull-request-only 字段的 workflow，在 merge-group 执行时可能静默取得空值。此类空值可能使检查误判 PASS；误判 PASS 比显式红灯更危险。

本工作项交付一个检测器、对应测试和新 workflow，使此类依赖可以被识别和持续观察，同时不能把平台事实不可用误判为通过。

## 2. 固定基线与执行对象

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`25b95678c5b7411bc50532c1beb9a5d2de9c7ebc`。
- 工作项 ID：`AID-2026-478`。
- claim ref：`refs/heads/aid-claims/AID-2026-478`。
- 交付分支：`feat/2026-12-01-merge-group-payload-dependencies`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话：`6b0e06fd-aca0-83ec-b328-9b67925c445d`。

## 3. 本批文件范围

本批只新增以下三个实现文件，不修改任何既有文件：

1. `scripts/ci/check_merge_group_payload_dependencies.py`，24547 bytes。
2. `scripts/ci/test_check_merge_group_payload_dependencies.py`，14973 bytes。
3. `.github/workflows/merge-group-payload-dependencies.yml`。

另产出本工作项记录文件和 `14-ai-development/work-items/INDEX.md` 追加行。

## 4. 不得改变的检测器契约

### 4.1 名单来源与平台事实

- live 模式从 branch protection API 获取 required contexts。
- 支持 `--protection-file`。
- 支持 `--contexts-file`。
- HTTP 403 rate-limit 按 5s、15s、45s 退避；无法取得平台事实时返回 INCOMPLETE，exit 2。
- HTTP 401/404、网络错误、载荷不可解析、workflow 解析失败、required-context 名单为空，均为 INCOMPLETE，exit 2。
- `--offline` 必须提供 `--contexts-file`；缺少名单时返回 exit 2。

### 4.2 检查范围

只检查同时提供 required context 并声明 `merge_group` 的 job。

### 4.3 检测 token 与输出

检测 token：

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

输出格式：

```text
PAYLOAD_DEPENDENCY <context> (<file>:<line>) <token>
```

### 4.4 SAFE fallback 与豁免

- 非空 `||` 回退为 SAFE。
- `''`、`""`、`null`、`0`、空白等空回退不为 SAFE。
- 支持同行或同 job 注释 `# merge-group: not-supported (<理由>)`。
- allowlist 文件为 `scripts/ci/config/merge-group-payload-allowlist.yaml`。
- allowlist 条目字段为 `job`、`token`、`reason`、`work_item_id`、`expires_on`。
- 过期条目与陈旧条目不匹配，相关 finding 保持 VIOLATION。

### 4.5 退出码

- exit 0：没有 PAYLOAD_DEPENDENCY finding。
- exit 1：存在 PAYLOAD_DEPENDENCY finding。
- exit 2：INCOMPLETE，平台事实不可用或检查对象无法完整解析。

不得把 exit 2 转换为成功。

## 5. Workflow 行为边界

- 新 workflow job 名：`Merge group payload dependencies`。
- 同时声明 `pull_request` 与 `merge_group`。
- workflow 自身不得读取 pull-request payload 字段。
- 单元测试步骤保持硬失败。
- live 步骤对 exit 0 正常通过。
- live 步骤对 exit 1 输出 `::warning::`，统计 `PAYLOAD_DEPENDENCY` finding 数量，并将汇总行写入 `$GITHUB_STEP_SUMMARY`；job 保持绿色，以便在存量债务清理前交付检测能力。
- live 步骤对 exit 2 硬失败。不能把 401/404、网络错误、载荷不可解析、workflow 解析失败或空名单当作通过。
- exit 1 是已登记存量债务的可见告警语义；未来要将其升级为硬门，只需把对应分支改为 `exit 1`。

## 6. 本地验收记录

执行代理提供的单元测试结果：

```text
python -m unittest discover -s scripts/ci -p "test_check_merge_group_payload_dependencies.py"

Ran 14 tests
OK
```

14 个测试方法：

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

执行代理提供的离线检测结果：

```text
python scripts/ci/check_merge_group_payload_dependencies.py --offline --contexts-file <22 条名单>

MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 42 violation(s) across 22 context(s)
```

退出码为 1。当前 required-context 数量由以下 API 事实确认：

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`：22 条。

42 条 findings 命中既有 workflow，包括：

- `bilingual-docs.yml`
- `branch-freshness.yml`
- `document-management.yml`
- `repository-hygiene.yml`
- `session-evidence.yml`
- `session-identity-ratchet.yml`

这些 finding 是本工作项要暴露的存量债务，不得描述为本批新引入的缺陷。

上述测试与检测结果是执行代理提供的本地测量，不得描述为 GitHub Actions 已执行或独立复验通过。

## 7. 交付边界与非目标

- 不修改任何既有 workflow。
- 不修改任何既有 checker。
- 不修改 required contexts、branch protection 或 ruleset。
- 不在本批修复 42 条存量 PAYLOAD_DEPENDENCY finding。
- 不将 exit 2 当作成功。
- 不更改既有 workflow 的检查语义。
- 不声称 GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭。

### 避让清单

本批不吸收、不改写、不顺带处理以下既有 Issue 的范围：

- `#1845`
- `#1750`
- `#1498`
- `#1884`
- `#1864`

## 8. 验收条件

1. 本批新增且仅新增检测器、检测器测试和新 workflow 三个实现文件。
2. 检测器支持 live protection API、`--protection-file` 和 `--contexts-file`。
3. 检测范围限定为提供 required context 且声明 `merge_group` 的 job。
4. 指定 token、fallback、豁免和 allowlist 语义按本文件执行。
5. 所有 INCOMPLETE 条件 fail-closed，返回 exit 2。
6. 14 个 focused tests 的执行代理报告为 `Ran 14 tests`、`OK`。
7. 离线检测按给定 22 条名单报告 42 条存量 finding，exit 1。
8. workflow 的 exit 1 告警可见，exit 2 保持硬失败。
9. 不将未发生的 GitHub Actions、独立审查、Owner 验收、合并或 Issue 关闭写成已发生。
