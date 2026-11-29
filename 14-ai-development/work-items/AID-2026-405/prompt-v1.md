# 续：仓库级门禁连环阻塞 —— 需要裁决与逐字补丁

仓库：oahcom/AiMemoryBrainArchitecture。你上一轮裁决（路线 1 + 采用 f31cd40ec）已落地，但落地路径被外部合并改写，现状如下，需要你重新裁决。

## 一、已完成（不需要你再裁决）

- AID-2026-402 已合并：PR #1610，squash 为 `da9dbe2e4f6a6761c75c9bfc40a285a17db196ea`。
- AID-2026-401 已合并：PR #1596，squash 为 `d7f1a5a52810645ae2acadfbda1416564c0c7aab`。
- AID-2026-313 的 base-pointer 由他人 PR #1646 修复（改为 `5bb09bdf…`），并在同一提交里把 base 扫描改成"仅容忍 BASELINE_NEW"；main 因此转绿（17/17）。我据此关闭了自己重复的 PR #1650。
- 我已提交 PR #1654（head `1f2609b6c01222bf12d05161bad742800d534ef8`，base main `9ff0221f1`）：只做 AID-2026-402 的合并回填（`pull_request: 1610`、`merge_commit_sha`、`implementation_commit_sha`、`ci_status: SUCCESS`、`prompt_commit_trace_initial_registration: false`）+ INDEX 一行。本地四项检查（hygiene / manifest schema / registry / prompt-trace）全绿，`AID-2026-402` 状态由 `NO_TRACE` 变 `TRACEABLE`。24 个检查中 23 绿。

## 二、阻塞事实（全部实测）

1. PR #1654 唯一红的检查是 `Repository hygiene (hard gate)`，原因不在本 PR：

```
required_not_declared=['Session identity ratchet']
##[error]main requires 'Session identity ratchet', but 14-ai-development/PR-GOVERNANCE-001.md does not declare it
DECLARED CHECK CONTEXTS: VIOLATION
```

   `check_declared_check_contexts.py` 的契约是 `required ⊆ declared ⊆ produced`；`Session identity ratchet` 已是平台必需上下文（我实测保护载荷 `required=17`），但 `PR-GOVERNANCE-001.md` 的 `<!-- declared-check-contexts -->` 围栏块只列了 17 条、不含它。该失败在 main 上同样成立，所以任何 PR 都无法通过。

2. 我试过最小修法（在围栏块加一行 `Session identity ratchet`，并把两处计数 16/17 改成 17/18，中英各一处），结果又触发两个新失败：

```
##[error].github/workflows/session-identity-ratchet.yml:10: produces platform-required context 'Session identity ratchet' (declared at 14-ai-development/PR-GOVERNANCE-001.md:283) but its `merge_group` entry does not request `checks_requested`; the queue never schedules it
REQUIRED CONTEXT MERGE_GROUP WIRING: FAIL (1 violation(s))
```

   该 workflow 实际写的是：

```yaml
on:
  pull_request:
    types:
      - opened
      - synchronize
      - reopened
      - ready_for_review
  merge_group:
    types:
      - checks_requested
```

   而同仓库 `repository-hygiene.yml` 用的是行内写法 `merge_group:\n    types: [checks_requested]`。看起来 `check_required_contexts_merge_group.py` 只识别行内 flow 写法，不识别块列表。

3. 同一提交还让 `GOV-DOC-001 structural checks` 失败：`Bilingual documentation gate: FAIL`。我只改了 `PR-GOVERNANCE-001.md` 里的一行声明和四处计数（英文段与中文段各两处），未动结构。

4. 我已把第 2、3 条的改动从 #1654 撤回，PR 回到"只做 402 回填"的干净状态，现在仍只红 `Repository hygiene`（因第 1 条）。

5. Session Evidence 门禁的硬约束（我读源码确认）：`Work Item ID` 只能是单个 `AID-YYYY-NNN` 或 `NONE`；`NONE` 仅当 `AI-assisted work: NO` 且引用 `N/A`；`Related issue(s)` 与表格的 Issue 集合必须精确一致；每条证据路径必须在**所声明 work item** 的 manifest `session_evidence[].issue_refs` 里出现。因此 AID-2026-401 的回填不能与 402 同 PR，必须单独一个 PR（否则报 `mapping has no matching manifest entry issue_refs` 或 `PR mapping Issue set mismatch`）。

## 三、需要你裁决

**裁决 1（必须）**：解除 `Session identity ratchet` 阻塞。请在三选一中明确指定，并给出逐字补丁：

- (a) 改 workflow：把 `merge_group` 改成行内 `types: [checks_requested]`，同时在 `PR-GOVERNANCE-001.md` 围栏块加一行、并同步计数；
- (b) 改检查器 `scripts/check_required_contexts_merge_group.py`，让它同时识别块列表与行内写法（给出逐字补丁与新增测试）；
- (c) 其它（例如从必需上下文移除该 context —— 需要说明由谁、凭什么）。

若选 (a)，请同时给出 `GOV-DOC-001` 双语门禁要求的确切文本（我在两段都改了计数仍 FAIL，说明它检查的不是计数，而是别的结构/措辞，请直接给出通过所需的最终段落文本）。

**裁决 2**：这一组仓库级修复是否需要新 AID 编号（台账当前最后为 AID-2026-403/404 已用；405 未用），还是挂在既有 work item 下？给出 PR 标题、PR 正文要点、以及 `Work Item ID` 字段取值。

**裁决 3**：AID-2026-401 的回填单独成 PR，字段集是否与 402 相同（`pull_request: 1596`、`merge_commit_sha`、`implementation_commit_sha`、`ci_status: SUCCESS`、`prompt_commit_trace_initial_registration: false`）？注意 401 现有键名是 `merge_commit:`/`implementation_commit:`（空串），而 trace 检查器只读 `_sha` 变体，所以需要改成 `_sha` 命名。请确认并给出结论。

## 四、约束

- 不得新增基线条目让红变绿；不得声称 main 已绿（除已实测的 17/17 那次）。
- 平台无管理员旁路（`enforce_admins.enabled=true`，无 ruleset）。
- 回复只给结论与可执行文本。
