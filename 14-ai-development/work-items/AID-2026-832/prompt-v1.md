You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。

## 已有现场（重要，别重复建）
- 分支 `fix/2026-12-02-aid804-provenance-enum` **已存在**，worktree 在 `C:\Users\Administrator\AppData\Local\Temp\opencode\aimb-aid804`，当前等于 `origin/main`（无提交）。
- `14-ai-development/work-items/AID-2026-832/` 目录**已存在但是错的**：它是 `AID-2026-804` 的整目录拷贝（manifest 里 `work_item_id` 还是 804、prompt 也是 804 的）。**请整目录删掉重写**，不要在这份拷贝上打补丁。
- `AID-2026-804/manifest.yaml` 里的非法值**还在**（未修）。

## 任务：修一个非法枚举值，只改一行
`origin/main` 上 `14-ai-development/work-items/AID-2026-804/manifest.yaml` 有：
```yaml
    executed_prompt_provenance: "RECORDED_SNAPSHOT; source: the task book actually dispatched to this subagent"
```
`scripts/governance/session_evidence/validate.py` 里 `ALLOWED_PROVENANCE = {"VERIFIED", "NOT_VERIFIED", "NOT_AVAILABLE"}`，该字段是**枚举**，多值拼接非法。

**改成 `VERIFIED`**，依据（我已实测，你可复核）：
```
git cat-file -s 14-ai-development/work-items/AID-2026-804/prompt-v1.md   -> 6035
该 blob 的 sha256 -> 48daaa6caf49486420e120b173b3a97c8be67836fbafdd6a9dca415369d47dbe
manifest executed_prompt_sha256 -> 48daaa6caf49486420e120b173b3a97c8be67836fbafdd6a9dca415369d47dbe
manifest executed_prompt_bytes  -> 6035
```
digest 与长度都对得上，说明 prompt 确实被逐字快照，所以是 `VERIFIED`；若对不上就应是 `NOT_VERIFIED`。**先自己复算一遍再写**，不匹配就改用 `NOT_VERIFIED` 并在 PR 正文说明。

成因要写进 PR 正文：`#2366` 在修正提交 `1baf9f7caa` 推上去**之前**就被 squash 合并成 `55958378b6`，所以 main 上是旧值。

## 要做的事
1. 在 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\aimb-aid804` 里操作，先 `git fetch origin main` 并确认分支落后多少（若落后，先 `git merge origin/main`，**不要 rebase、不要 force push**）。
2. 删掉 `14-ai-development/work-items/AID-2026-832/` 整目录。
3. 改 `AID-2026-804/manifest.yaml` 那一行为 `executed_prompt_provenance: VERIFIED`，**其它字段一字不动**。
4. 新建 `AID-2026-832/`，三个文件：
   - `prompt-v1.md` = **本任务书原文逐字**（你收到的那份，一字不改）
   - `session-evidence.md`：说明这是对已合并 PR #2366（`AID-2026-804`）遗留在 main 上的缺陷的后续修复；`AID-2026-804` 的原始 claim **保留不动**（create-only，绑定 PR #2366）；按 Owner 裁决「每个后续修复 PR 使用新 AID」另领 832
   - `manifest.yaml`：`work_item_id: AID-2026-832`、`base_commit_sha` 取当时 `origin/main`、`session_reference_status: NOT_RECORDED`、`executed_prompt_provenance: VERIFIED`、`prompt_sha256`/`prompt_bytes`/`prompt_file_blob_sha` 用**你实际写入的** prompt 文件计算（`sha256`、字节数、`git hash-object`）
5. 验证（贴真实输出）：
```
python -X utf8 scripts/ci/check_session_identity.py
python -X utf8 scripts/ci/check_session_identity.py --preflight --base-ref origin/main
python -X utf8 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json
python -X utf8 scripts/render_work_item_index.py --check
```
要求：`check_session_identity.py` 里 **AID-2026-804 的违例消失**，记录修前/修后 `violations / baselined / new` 三个数；`--preflight` exit 0。
6. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `fix(work-items): use a legal enum value for AID-2026-804 executed_prompt_provenance (AID-2026-832)`。
   正文：`## Summary`（含因果：#2366 在修正提交推送前被 squash 合并）、`## Why VERIFIED`（digest 与长度对照表）、`## Verification`（真实输出 + 三数对比）、`## Breaking change`（无）、`## Not claimed`（"不改变任何 gate 语义，只把一个非法多值改成合法枚举"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
7. claim：`$env:GITHUB_TOKEN=(Get-Content D:\code\_aimb\.ghtok -Raw).Trim(); python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-832 --pull-request <PR号>`，失败最多重试 6 次。
8. 若 PR 变 `CONFLICTING`：`git merge origin/main`，`INDEX.md` 冲突按「取 `origin/main` 版本 + 重跑 `render_work_item_index.py --write`」解决，再 push。

## 边界
只改那一行 + `AID-2026-832/` + `INDEX.md`；不碰 `crates/`、不碰别人的 manifest、不 merge、不 force push。

## 回报（≤8 行）
PR 号与 URL、head、实际选用值与复核结果（digest 是否匹配）、修前修后三数、四条验证退出码、claim 结果、mergeable 与红项归因。
