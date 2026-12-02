# Task book — AID-2026-954 (follow-up repair registration)

This file records, verbatim, the two task books that drove this work item. It is
the prompt snapshot the manifest pins. Neither task book was issued inside this
repository; their provenance is stated per section.

## Provenance

- `provenance: RECORDED_SNAPSHOT`
- `source: the two task books dispatched to this subagent by the coordinating session`
- `chatgpt_side_original_ruling_request: NOT_AVAILABLE in this session`
- `owner_ruling_reply: D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-194403.md (verdict A, quoted in round 2 below)`
- `round_1_outcome: pull request #2265 (merged as 4511b527453ea776beb8a1bce2c3f14975709044 at 2026-12-02T11:51:29Z)`
- `round_2_outcome: this work item; #2265 was already merged, so the new AID is registered on its own pull request`

## Round 1 task book (verbatim)

```text
You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**小的治理修复 PR，不改代码。**

## 已确认的缺陷
`Session identity ratchet` 在多个开放 PR 上报出**新增违例**，其中一条来自我这条线：`AID-2026-830`（渲染器 `--prune` 那个已合入的 PR）的 manifest **缺 `session_reference_status`**。另一条 `AID-2026-930` 是别人的，不要碰。

## 任务
1. 先复核：在最新 `origin/main` 上跑 `Session identity ratchet` 的本地等价检查（先找脚本：`ls scripts/ci | Select-String session`，例如 `check_session_identity.py`），确认 `AID-2026-830` 确实被判缺 `session_reference_status`，并记录它期望的字段名与合法取值（从同仓其它合规 manifest 里抄格式，例如 `AID-2026-826`/`AID-2026-829`）。
   - 若复核发现**并不缺**或已被人修好 → 立刻停止、不开 PR、回报"前提不成立"。
2. 从最新 `origin/main` 起分支 `fix/2026-12-02-aid830-session-reference-status`。
3. 只改 `14-ai-development/work-items/AID-2026-830/manifest.yaml`：补上缺失的 `session_reference_status` 字段（取值照合规先例），**不得**改动其它字段、不得改 `session-evidence.md` 内容。
4. 验证：
```
python -X utf8 scripts/ci/check_session_identity.py    # 或实际脚本名；对 HEAD 跑
python -X utf8 scripts/render_work_item_index.py --check
python -X utf8 scripts/ci/check_line_endings.py
```
记录真实退出码；并确认该 AID 不再出现在 ratchet 的 new-violation 列表里。
5. 提交 + push + 开 PR（base `main`）。标题 `fix(work-items): add the missing session_reference_status to AID-2026-830`。
   - **Work Item ID 用 `AID-2026-830`**（修复它自己的 manifest，无需新 AID、无需新 claim）；
   - 正文含 `## Summary`、`## Verification`（第 4 步真实输出，含"修复前后 ratchet 对 830 的判定对比"）、`## Breaking change`（无）、`## Related issue(s)`（用 `NONE` + 空映射表头，格式照 #2239）、末尾三行 trailer（放代码块外）；仓库路径全放 ``` 围栏。
6. GraphQL 读 `mergeable` 与 `statusCheckRollup`。

## 边界
只改 `AID-2026-830/manifest.yaml`；不碰 `crates/`、不改 `scripts/`、不碰 `AID-2026-930`、不 merge、不 force push。

## 回报（≤8 行）
复核结论（是否真缺、期望字段与取值）、PR 号与 URL、新 head、三个校验退出码、830 是否已从 ratchet 新违例中消失、mergeable 与红项归因。
```

## Round 2 task book (verbatim)

```text
继续 PR #2265（分支 `fix/2026-12-02-aid830-session-reference-status`，head `16d51429d3`）。

## Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-194403.md`）
**A：每个后续修复 PR 使用新的 AID。** 理由：claim record 是 create-only、manifest ownership 绑定原 PR，复用已合并 AID 无法满足自身 claim ownership，也不能把本 PR 独有的红按 base 既有债务豁免。
执行约束：必须**通过正式 claim 流程**取得一个尚未认领的新 AID，独立登记 manifest、evidence、INDEX；**编号由 claim 工具按仓库实际可用编号分配，不得手工挑号、不得复用旧 claim、不得修改历史 claim record**。同时明确：`AID-2026-830` 的原始 claim 保留、**不迁移不覆盖**。

## 任务
1. 先确认 claim 工具是否有"自动分配编号"能力（读 `scripts/ci/claim_work_item.py --help` 与 `claim_work_item_id.py` 的参数）。若有 `--next-id` 之类就用它；若没有，则按 `ls-remote` + `grep origin/main` 双检取下一个空闲号（**记录你为什么选这个号**，并在回报里说明"工具不支持自动分配，按双检取号"）。
2. 为本 PR 建独立 work item 目录（新 AID），含：
   - `manifest.yaml`（**必须有 `session_reference_status`**；`work_item_id` = 新 AID）
   - `session-evidence.md`（写清：本 PR 是在修 `AID-2026-830` 遗留的 manifest 缺陷、`AID-2026-830` 的原始 claim 保留不动）
   - `prompt-v1.md`（本任务书 + 你上一轮的任务书原文逐字；注明来源，保留 `NOT_AVAILABLE` 声明）
3. 保留现有的 `AID-2026-830/manifest.yaml` 那一行修复（`NOT_RECORDED`），**不要撤销**。
4. `render_work_item_index.py --write` → 确认 INDEX 多出新 AID 一行、830 行未动。
5. 改 PR 标题与正文：标题里的 AID 换成新号；`Work Item ID:` 与 `Session evidence reference(s):` 三行 trailer 指向新 AID；正文加一节说明"这是对已合并 PR 的后续修复，按 Owner 裁决另领新 AID（`AID-2026-830` 原 claim 保留不动）"。
6. 提交 + push（**严禁 force push**）→ `python -X utf8 scripts/ci/claim_work_item.py --id <新AID> --pull-request 2265`（`$env:GITHUB_TOKEN` 读 `.ghtok`；失败最多重试 6 次）。
7. 等 CI 跑一轮后 GraphQL 读 `mergeable` 与 `statusCheckRollup`，重点看：
   - `Work item ID claim` / `Work-item claim uniqueness` / `GOV-DOC-002` 是否转绿；
   - 是否仍报 `WORK_ITEM_MANIFEST_NOT_OWNED AID-2026-830`。**这是关键观察点**——如果仍报，说明"只要 PR 触碰别人的 manifest 就会触发"，与 AID 归属无关，请把该红原文完整贴回来，我会另行上报裁决。

## 边界
只改 `AID-2026-830/manifest.yaml` 那一行 + 新 work item 目录 + INDEX；不碰 `crates/`、不改 `scripts/`、不 merge、不 force push。

## 回报（≤10 行）
新 AID（含取号方式）、PR 标题变更、测试/校验退出码、claim 结果（含重试次数）、三条 claim 相关红是否转绿、**`WORK_ITEM_MANIFEST_NOT_OWNED` 是否仍出现（贴原文）**、mergeable 与其余红项归因。
```

## Deviation recorded at execution time

`#2265` was squash-merged into `main` at `4511b527453ea776beb8a1bce2c3f14975709044`
before round 2 could push, so its head was immutable and the new AID could not be
attached to it. The Owner ruling still applies, so this work item is registered on
its own pull request and claimed against that pull request number instead of 2265.
