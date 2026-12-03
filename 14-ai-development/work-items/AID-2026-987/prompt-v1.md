You are a subagent spawned by another session.
**Windows PowerShell，禁止 WSL**。仓库 `D:\code\AiMemoryBrainArchitecture`，worktree `D:\code\_aimb_se`。**禁止改 crates/**。

**目标：修 main 上 `Session Evidence self-test (base)` 与 `(head)` 两条 FAILURE。只开一条 PR，分支 `lane-se/selftest`。**

1. `git fetch origin main`；worktree @ `origin/main`。
2. 找生产者：`Get-ChildItem .github\workflows\*session*`，读 job 名与运行脚本；用 REST 取失败 job 日志（`/actions/jobs/<id>/logs` 会 302 到 blob，**重定向后必须去掉 Authorization 头**；取不到就用 GraphQL 的 check run `annotations`/`output.summary`）。记失败原文。
3. 本地复现：跑对应自检脚本，记 exit code。
4. 定性 `DATA / CODE / FLAKY`，给最小修法。
   - 历史线索：曾出现 `ModuleNotFoundError: No module named 'yaml'`。若仍是 import 问题 → 在 workflow 加 `actions/setup-python@v5` + `pip install PyYAML==6.0.2`（只加依赖，不改判定）。
   - 若 `output.summary` 为 null 之类 → 按「null 归一成空串但不吞真实错误」修，参考 `git log --oneline -5 origin/main -- <脚本>`。
5. **禁止**：把自检从 workflow 移除、`continue-on-error`、把断言放宽成恒真。补一条回归测试覆盖你修的输入。
6. 验证：两条自检本地 exit 0；`cargo fmt --all -- --check` exit 0。
7. 补 AID + claim → push → 开 PR（body 由 ChatGPT 产出，`chatgpt_send.py --new`，失败则模板 + 首行标注）→ 三绿 → squash 合并。

**轮询 ≥120 秒；`CARGO_TARGET_DIR=D:\code\_aimb_se\target`。**

**回报（≤8 行）**：失败原文 2 行；定性；改了哪个文件哪几行；两条自检 exit；PR 号 + head sha；merge sha 或原文。
