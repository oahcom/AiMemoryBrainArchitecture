You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`。**必须用自己的 worktree**（新建 `C:\Users\Administrator\AppData\Local\Temp\opencode\redfix`，base 最新 `origin/main`）；**绝不碰主工作区**（被别的 lane 占用）。网络抖动时 git 重试最多 5 次、间隔 8 秒，必要时 `-c http.proxy= -c https.proxy=`。token 见 `D:\code\_aimb\.ghtok`。

## 先读
`D:\code\_aimb\main_reds_triage.md` —— 已把 main `fee7bfbdb9` 的 7 项红灯逐条本地复现并归类。**你的任务是把其中 6 条机械项修绿，第 7 条（Owner governance traceability）不碰。**

## 要修的 6 项（triage 已给最小方案，照做但要自己复验）
1. **`Work-item claim uniqueness`** 真因是 `WORK_ITEM_PROJECTION_INCOMPLETE AID-2026-988`（有 A ref 无 B 行，`#2429` 引入）。修法：`python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-988 --repair-projection`（先 `--help` 确认该参数存在且语义如名）。**它可能连带消掉 `GOV-DOC-002` 的第一层红。**
2. **`Required context drift baseline` + `Protection fingerprint`** 同根因：平台新增第 4 个必需上下文 `Test reachability`。修法：在 `main-required-contexts.json` 与 `protection-fingerprint.json` 补上该上下文（先读两个文件现有结构与已有 3 条的形状，照抄格式）。**一个改动喂两条检查。**
3. **`Base branch health`** 是口径问题 + 1 处真缺陷：`Test reachability` 的豁免已还清却未删 → `STALE_BASE_HEALTH_EXEMPTION`。删掉那条豁免记录（先定位在哪个文件/哪个字段）。
4. **`Repository hygiene`**：`14-ai-development/work-items/FIX-2026-FENCE-ALLOWLIST` 目录存在但 INDEX 无条目（`directories=394 linked=393`），因为 `work_item_id: FIX-2026-FENCE-ALLOWLIST` 不是 `AID-*` 形式，渲染器不收。
   - **先判定**：该 work item 有没有 claim record（`git ls-remote origin "refs/heads/aid-claims/FIX-2026-*"` 与 `git grep "FIX-2026-FENCE-ALLOWLIST" origin/main -- 14-ai-development/work-items/INDEX.md`）。
   - 若**无** claim record → 机械修法：把目录与 `work_item_id` 改为一个**新领的 AID**（改目录名、`manifest.yaml` 里的 `work_item_id` 与所有 `14-ai-development/work-items/FIX-2026-FENCE-ALLOWLIST/...` 自引用路径、`prompt_file`、`session_evidence_ref`），然后 `render_work_item_index.py --write`。**PR 正文必须说明：这是 #2525 的产物，因 id 形态不合规导致 main 的硬门禁红，故改名为 AID 并保留全部内容。**
   - 若**有** claim record → 不要改名，停下回报（说明冲突，等裁决）。
5. **hygiene 同 job 里的 `check_traceability --index-only`**（修完上面才会露头）：`AID-2026-963:46` 顶层 `- type:` 与 `AID-2026-980` 的 **UTF-8 BOM**。前者修正 YAML 结构，后者去掉 BOM 字节（用 Python 读写，注意 `newline='\n'`）。两者均 pre-existing，**一并修掉**，PR 正文标注"pre-existing, 非本 PR 引入"。

## 硬约束
- **不得伪造任何治理元数据**：不写 approver、不写 decision 消费声明、不写 steward 取值。碰到必须填这类字段才能过的，**停手回报**。
- 不改任何 `crates/` 代码、不改任何 gate 的判定逻辑与阈值、不放宽检查。
- 每修一项都要**在本地复跑对应命令**证明转绿（贴真实输出），不许只看脚本"应该会过"。

## 交付
1. 分支 `fix/2026-12-03-main-reds-mechanical`。
2. 逐项修完 → 验证：
```
python -X utf8 scripts/ci/check_work_item_claim_uniqueness.py    # 或 triage 里指明的实际命令
python -X utf8 scripts/ci/check_required_context_drift.py        # 同上，按 workflow 里的真实命令
python -X utf8 scripts/ci/check_protection_fingerprint.py
python -X utf8 scripts/ci/check_base_branch_health.py
python -X utf8 scripts/ci/check_repository_hygiene.py --base <base 全SHA> --head <head 全SHA>
python -X utf8 scripts/render_work_item_index.py --check
```
（命令名以 `.github/workflows/` 与 triage 报告里的实际路径为准，不要猜。）
3. **AID**：在 **930–939** 号段取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-9*"` + `git grep "AID-2026-9" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
4. 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `fix(gates): clear the six mechanical main reds (AID-2026-9XX)`。
   正文：`## Summary`、`## Per-check before/after`（逐条：检查名 / 修前失败原文一行 / 修后退出码）、`## FIX-2026-FENCE-ALLOWLIST rename`（为什么改名、有无 claim record 的证据）、`## Pre-existing items touched`（963/980 两处）、`## Verification`（真实输出）、`## Breaking change`、`## Not claimed`（"未修 Owner governance traceability；未放宽任何检查"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
5. claim：失败最多重试 6 次；base commit 缺失先 `git fetch origin <sha>`。
6. 若 PR `CONFLICTING`：`git merge origin/main`（不 rebase、不 force push）；`INDEX.md` 取 `origin/main` 后重跑渲染器。

## 回报（≤12 行）
6 条各自修前/修后的退出码与关键输出行、`AID-2026-988` 投影修复结果、`Test reachability` 补进哪两个文件、`Base branch health` 删了哪条豁免、`FIX-2026-FENCE-ALLOWLIST` 有无 claim record 与最终处置、963/980 两处是否修掉、AID 与 PR 号、head、claim 结果、mergeable 与仍红项。
