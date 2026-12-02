---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**独立门禁增强 PR，不得混入架构功能改动。**

## 前置已完成
`INDEX.md` 的冲突标记修复已合入（PR #2239，main 上实测 0 标记、347 行 = 347 目录）。现在按 Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-182213.md` Q5=A）补门禁。

## 已确认的缺口
`python -X utf8 scripts/render_work_item_index.py --check` 对含 `<<<<<<<` / `=======` / `>>>>>>>` 的 INDEX **返回 exit 0**。这类破损曾经真实合入过 main（PR #2177 带来的 11 行标记，直到 #2239 才清掉）。

## Owner 裁决原文（Q5 执行约束）
> 增强必须检测冲突标记并报告行号，且测试干净文件通过、三类标记各自失败，不得与架构功能 PR 混合。
> `--check` 遇到独立行形式的 `<<<<<<<`、`=======`、`>>>>>>>` 冲突标记必须非零退出，并报告行号；同时增加测试覆盖三类标记及正常 INDEX。**不得把检查实现成对任意正文中出现这些字符的误报。**

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-02-index-check-conflict-markers`。
2. 改 `scripts/render_work_item_index.py`：
   - `--check` 模式增加冲突标记检测：**只匹配行首（允许前置空白）为 `<<<<<<<`、`=======`、`>>>>>>>` 的行**（`=======` 必须是纯等号行，容忍行尾空白；`<<<<<<<`/`>>>>>>>` 可带后续描述文本，如 `<<<<<<< HEAD`、`>>>>>>> abc123 (msg)`）；
   - 命中时**打印行号与该行内容摘要**，并以非零退出（建议 exit 4；若脚本已有错误码约定则沿用）；
   - **不得**对正文中出现的这些字符子串（例如代码块内、表格内、行中出现）误报；
   - `--write` 行为与 `--prune` 语义**完全不变**。
3. 测试：加到仓库既有测试文件（先 `ls scripts/test_render_work_item_index.py scripts/ci/test_*.py` 找到实际位置；注意 `check_test_reachability` 对新建文件的接线要求）。至少覆盖：
   - 干净 INDEX → `--check` exit 0；
   - 含 `<<<<<<<` 行 → 非零 + 报出正确行号；
   - 含 `=======` 行 → 非零；
   - 含 `>>>>>>>` 行 → 非零；
   - 行内出现 `<<<<<<<`（非行首）→ **不**报错（防误报）；
   - `--write` 在干净树上行为不变（字节断言）。
4. 验证：
```
python -X utf8 -m pytest <你加测试的那个文件> -q
python -X utf8 scripts/render_work_item_index.py --check      # 当前 main 干净，必须 exit 0
python -X utf8 scripts/ci/check_test_reachability.py
```
5. 新 AID 登记：`git ls-remote origin "refs/heads/aid-claims/AID-2026-83*"` + `git grep "AID-2026-83" origin/main` 双检后取 **834**（被占则顺延 835/836…，避开 826/829/830/833）。目录含 `manifest.yaml`（**必须带 `session_reference_status`**，先例 `AID-2026-830` 就因缺它被判 `Session identity ratchet` 违例）、`session-evidence.md`、`prompt-v1.md`（本任务书原文逐字，注明来源，保留 `NOT_AVAILABLE` 声明）。
6. `render_work_item_index.py --write` → 确认 INDEX 只多自己一行 → 提交 → push → 开 PR（base `main`）。
   标题 `fix(ci): make the index --check reject committed conflict markers (AID-2026-834)`；
   正文含 `## Summary`、`## Verification`（真实输出）、`## Breaking change`（无：`--write` 与 `--prune` 语义不变）、`## Related issue(s)`（用 `NONE` + 空映射表头，格式照 #2239 的正文）、末尾三行 trailer（**放在代码块外**）；仓库路径全放 ``` 围栏。
7. claim：`python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`（`$env:GITHUB_TOKEN`=`<redacted>`）。失败最多重试 6 次。
8. GraphQL 读 `mergeable` 与 `statusCheckRollup`。

## 边界
只改 `scripts/render_work_item_index.py`、它的测试、自己的 work item 目录、INDEX 一行；不碰 `crates/`、不碰其它脚本、不 merge、**不 force push**、不碰别人 PR。

## 回报（≤10 行）
实际 AID、PR 号与 URL、新 head、CLI 改动要点（匹配规则与退出码）、6 类测试结果、`--check` 在干净 main 上的退出码、`test_reachability` 结论、claim 结果、mergeable 与红项归因。
