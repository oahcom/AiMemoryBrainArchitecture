当前时间 2026-12-10T00:52Z。切换新任务（**零 ChatGPT 消耗，直接使用 RMC 操作 `vm-43-ubuntu`，严禁调用 `chatgpt.*` 工具，严禁触碰 `oachom-local`，严禁在目标仓库新增治理/锚点文件**）：
推进 `oahcom/AiMemoryBrainArchitecture` **PR #3244**（Issue #3143/#3225，当前 HEAD `04e21d3e70f45e8a6c6ecaace588b0bc2b514a49`，base `release/2026-12-10`，`behind_by=6`，6/6 Required CI 与 Bilingual 已绿，仅 `Session Evidence` 与 `GOV-DOC-002` 红灯）达到 `behind_by=0` 且本地全门禁通过后推送触发 CI：
1. 用 `gh` 拉取 PR #3244 的 `Session Evidence` 与 `GOV-DOC-002` 失败日志，定位精确根因（确认 `GOV-DOC-002` 是否 0 交集于本 PR 6 个改动文件，若有本 PR 自身报错则一并根因修复）。
2. 在 `vm-43-ubuntu` 创建隔离工作区 `/tmp/aimba-pr3244-fix`（从 `/home/ubuntu/AiMemoryBrainArchitecture` 或重新 clone/worktree），切到 PR #3244 分支并同步合并 `origin/release/2026-12-10`（`e479371c0e43739b67888350b859726e9da7cef6` 或最新）使 `behind_by=0`。
3. 根因修复 `Session Evidence` 失败项（以及本 PR 自身任何 `GOV-DOC-002` / 双语 / manifest 元数据缺陷），切勿修改其他 PR 文件。
4. 本地运行 `GOV-DOC-001`、`Bilingual docs coverage` 与 `Session Evidence` 校验脚本确认全部通过后提交并推送（严禁 force-push 覆盖他人提交，严禁发表评论或打 `ready-for-release` 标签）。
5. 回报：PR #3244 最新 40 位 HEAD SHA、`behind_by`、精确根因修复摘要、本地校验结果与 GitHub CI 触发链接。
