---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-02"
      last_verification_note: "三个检查器的结论均在 origin/main 44b05c15dc 的本地 worktree 上重跑取得；CI 结论取自 GitHub check-runs API 对 #2240/#2212/#2238 的 head SHA 读取。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# M20-RATCHET-DRIFT：三条持续报红 CI 检查的归因与最小修法

## 1. 结论摘要

三条检查均可通过修正现有数据或 PR 描述恢复绿色，不需要修改工作流。但三者性质不同：

- **Session identity ratchet**：两条新违规来自既有 work-item manifest，属于数据不合规；现有 baseline 明确禁止扩张。
- **Work Item manifest schema**：两个新 work-item 不在冻结基线中，属于新条目未满足现行 schema，不是 baseline 生成器遗漏。
- **Session Evidence**：PR 将 AID work-item 编号误写为 GitHub Issue 编号，属于 PR body 使用错误，不是校验器回归。

## 2. Session identity ratchet：两条新违规

检查器 `scripts/ci/check_session_identity.py` 扫描整棵 work-item 树。实测 91 条违规，其中 89 条已纳入 baseline，新增 2 条，STALE 为 0。

两条 NEW 分别是：

| 文件 | 违规记录 | 最小修法责任人 |
|---|---|---|
| `14-ai-development/work-items/AID-2026-830/manifest.yaml#1` | `SESSION_FIELD_MISSING`：缺少 `session_reference_status` | AID-2026-830 原提交者或后继 lane |
| `14-ai-development/work-items/AID-2026-930/manifest.yaml#1` | `SESSION_RECORDED_SENTINEL`：`RECORDED` 与 `NOT_RECORDED` 自相矛盾 | AID-2026-930 原提交者或后继 lane |

830 应按真实证据补齐 `session_reference_status`；930 应根据真实证据统一 `implementing_ai_session` 与 `session_reference_status`，不能只为通过检查而伪造 RECORDED。

baseline 位于 `scripts/ci/baselines/session-identity.txt`，现有 89 条记录，文件头明确规定只能收缩、不得新增。`--write-baseline` 在发现新增违规时拒绝扩张，`--bootstrap-baseline` 也不能绕过已有 baseline 的限制。

**裁决：修文件，不补 baseline。** 两个 manifest 均不在待修 PR 的改动面，应由对应 work-item 提交者或其后继 lane 修复。这是别人的数据治理工作，不能转嫁给普通 PR 作者。

## 3. Work Item manifest schema：AID-823 不在 baseline 的原因

baseline 文件：

`14-ai-development/reports/work-item-manifest-ac4-baseline.json`

内容只有 `baseline_tree` 和 `cohort_tree` 两个字段，不是逐条违规白名单。

- `baseline_tree`：`5be0d93f305ca0c1790abe41b4eb23cd7c71a6a0`，包含 130 个 manifest。
- `cohort_tree`：`e47dd6f0`，包含 83 个 manifest。

检查器以 manifest 路径是否存在于 baseline tree 判断成员资格，而不是根据错误文本匹配。

当前新增不合规：

- `AID-2026-823`：缺少 `scope`、`evidence`、`documentation`、`implementation`。
- `AID-2026-946`：缺少相同四个顶层字段。

823 由 `7d06637fcf`（#2217）带入，946 由 `6665159451`（#2218）带入。两者均晚于 2026-11-27 的 baseline，因此不在原有 130 个 manifest 路径中。

实测 `regressions: 0`，说明既有 manifest 没有发生回归。

**裁决：补 manifest，不补 baseline。** 这是新 work-item 的完整性责任，应由 AID-2026-823、AID-2026-946 对应的 agent-integration lane 修复。不是生成器漏项，也不是历史兼容问题。823 在 Session identity 检查中不违规，其真实 UUID 和其他 session evidence 字段不能替代本检查要求的四个顶层字段。

## 4. Session Evidence：PR body 解析规则与最小修法

文件：`scripts/governance/session_evidence/validate.py`

`parse_related_issues()` 使用的正则原文：

```python
r"https://github\.com/[^/\s]+/[^/\s]+/issues/\d+/?|(?<![\\#\w])#\d+"
```

`_normalise_issue_reference()` 对编号和 URL 的校验分别为：

```python
re.fullmatch(r"#\d+", value)
```

```python
re.fullmatch(
    r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?",
    value,
)
```

因此，`Related issue(s)` 只接受 `#NNN` 或 GitHub Issue URL。

**AID-2026-xxx 从未被该字段支持。**

`git log -S 'no parseable Related Issues' -- scripts/` 只命中 `ebadbe843e`（#965）。该提交引入的原始正则同样只接受 `#NNN` 和 URL，没有 AID 编号分支。

AID 编号属于另一个字段 `Work Item ID`，其识别规则由 `29eea143a3`（#1077）引入。将 `Work Item ID: AID-2026-833` 写入 PR body 是合法的；将 `AID-2026-833` 写入 `Related issue(s)` 则不合法。

线上复现：

- #2240：Related Issues 和映射表单元格使用 `AID-2026-833`，两处解析失败。
- #2212：Related Issues 使用多个 AID 编号，解析失败。
- #2238：缺少 Related issue(s)，解析失败。
- 将 #2240 两处改为 `#2212` 后，两项解析均成功。

模板 `.github/PULL_REQUEST_TEMPLATE.md` 没有给 Related issue(s) 提供格式示例；`prompt-and-evidence-template.md` §3.2 只定义 manifest 的 `issue_refs` 格式，没有反向定义 PR 字段。`PR-GOVERNANCE-001.md` 没有相关说明，校验器的 `PR_FIELD_GUIDANCE` 也没有值格式。

**裁决：当前约束合理，但文档没写清楚。**

最小修法是修 PR body：将真正的 GitHub Issue 编号写为 `#NNN` 或规范 URL；AID 编号只写在 `Work Item ID` 字段。逐 Issue 映射表也必须使用 GitHub Issue 编号。

宽化正则不是等价的低成本修复。下游 `check_03_issue_policy_declarations` 和 `_load_issue_temporal_metadata` 会按解析编号请求 GitHub Issue 对象，读取声明及 `userContentEdits`；AID work-item 没有对应 Issue 对象。允许 AID 进入解析结果还需要重新设计下游映射、声明读取和逐 Issue 表约束。这需要另一条独立工作项，代价显著高于修正 PR body。

## 5. 优先级：required 收紧时谁最可能挡住所有 PR

**第一优先级：Session Evidence。**

判据不是当前是否出现在 PR check-runs 中，而是 required-context 证据：

1. `protection-fingerprint.json` 和 `main-required-contexts.json` 当前均记录 3 条 required contexts，不包含这三项。
2. `PR-GOVERNANCE-001.md` §7 的 16 条历史 required contexts 包含 `Session Evidence` 及两个 self-test context，但不包含另外两项。
3. 2026-11-29 的 19 条实时记录同样不包含 `Work Item manifest schema`。
4. `session-evidence.yml` 注释明确声称三个 job 均为 required contexts；identity ratchet 没有 push job。

因此，若 required 配置重新收紧，Session Evidence 是三者中最有明确历史授权及 required 身份证据的一项。它的 PR body 失败可能直接阻断所有不符合描述格式的 PR。

`Session identity ratchet` 虽扫描全树，main 上两条违规会使每个 PR 的对应 context 失败，但现有证据没有证明它属于当前 required contexts。

`Work Item manifest schema` 同样持续失败，但 16 条和 19 条 required-context 记录均未包含它，不能据此认定它会阻断所有 PR。

## 6. 最终裁决

三项均有明确修绿路径，但责任不在同一条 lane：

- **830/930**：修历史 manifest，分别由原提交者或后继 lane 负责；不能扩张 baseline。
- **823/946**：补齐四个 manifest 顶层字段，由 agent-integration lane 负责；不能补 baseline 条目。
- **Session Evidence**：修 PR body 的 Related issue(s) 和映射表写法，由相关 PR 作者负责；不宽化正则。

三条中，Session Evidence 最可能在 required 收紧时成为全局 PR 阻断项。修绿不是一次统一的 CI 代码修改，而是三类独立数据治理动作，其中前两类必须由原 work-item 责任 lane 承担。

## 附录：复现命令与原始数字

测量基线：`origin/main` @ `44b05c15dca41cdf985c938521ece85a2c69ae5b`，隔离 worktree，只读。

```
python scripts/ci/check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt
→ SESSION IDENTITY: 91 violations, 89 baselined, 2 new
→ SESSION IDENTITY INVENTORY: no_evidence_section=32

python scripts/ci/check_work_item_manifest_schema.py --tree HEAD \
    --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json
→ Manifest schema v2: total=348 compliant=227
→ new_manifest_noncompliance: 8 across 2 manifests (2 not present in baseline tree)
→ regressions: 0

git ls-tree -r --name-only 5be0d93f305ca0c1790abe41b4eb23cd7c71a6a0 -- 14-ai-development/work-items
→ 130 manifest paths；AID-2026-823 / AID-2026-946 均不在其中
```

CI 侧（GitHub check-runs API，按 head SHA 读取）：

| PR | head | Session Evidence | Work Item manifest schema | Session identity ratchet |
|---|---|---|---|---|
| #2240 | `46e1c51a24b8` | failure | failure | failure |
| #2212 | `878cec347152` | failure | failure | failure |
| #2238 | `0602f5111fd5` | failure | failure | failure |

`#2240` 已于 2026-12-02T09:59:02Z 合并（merge commit `f2d9d998ed350bd375daca9b8a68762b9e2adccb`），三项失败并未阻断该次合并。
