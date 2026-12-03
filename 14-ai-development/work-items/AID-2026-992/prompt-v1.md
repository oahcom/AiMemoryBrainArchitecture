You are a subagent spawned by another session.
你是 **RT-19 lane**：修掉一条**当下就在 CI 红**的基线残留。窗口小、风险低，做完即止。Windows PowerShell，**禁止 WSL**。

# 缺陷（实测，别重新论证）
`RT-19` 要求 `memory-compiler` 去掉 `rusqlite` 与 `default = ["sqlite"]`。现状：`crates/memory-compiler/Cargo.toml` 已无 `rusqlite`、`default = []`（`#2410` 做的），但**登记表没跟着更新**：
`scripts/ci/rt19_pending_removal.json:6-10` 仍登记边 `('memory-compiler','rusqlite')`，导致
`python -m unittest discover -s scripts/ci -p "test_rt_19_*.py" -v` → `Ran 8 tests` / **`FAILED (failures=1)`**，报 `registered edges no longer exist: [('memory-compiler', 'rusqlite')]`。

# 执行
1. `git fetch origin main` → worktree `D:\code\.tmp-rt19\wt`（产物先落 `D:\code\.tmp-rt19\out\`）。
2. **先证红**：跑上面那条 unittest，贴真实输出与 exit code。
3. 投 ChatGPT（新会话）出最小修复：**只删登记表里那条已不存在的边**（保留其余条目与结构），并检查 JSON 是否还有别的「登记了但已不存在」的边 —— 若有，**逐条列出并一并删**；若是「代码里还有但没登记」的，**不要动**（那是另一个方向）。
4. **不要顺手改 `crates/**`**：RT-19 的另一半（`memory-event-store-sqlite` 依赖 + `sqlite` feature 收口）属**后续 PR**，在 body `Blocking surface` 里登记清楚。
5. 修后同一 unittest **exit 0**；再跑 `python scripts/ci/check_rt_gates.py`（或同义入口）贴 `passed/not_runnable/path_missing` 变化。
6. 单 PR **≤400 行**（实际应 <10 行）；证据先上分支 → 开 **draft** → claim AID（max+1，撞号顺延、不等不轮询）→ `claim_work_item.py --repair-projection`（见 `B projection updated`）→ 证据三件套（`document_metadata`、`role: work-record`、prompt sha/bytes 与 manifest 一致、body 证据引用用**分号**）→ 换 AID → **最后** `markPullRequestReadyForReview`。配额 403 就停手回报。

# 红线
只改 `scripts/ci/rt19_pending_removal.json`（+ 必要测试/证据）；不改 `crates/**`；不改别人 PR/分支；不 admin bypass、不 force push、不 `sleep`、不写等待脚本。

# 回报（5 行）
修前红原文 + exit code；删了哪几条边（逐条）；修后 unittest 与 `check_rt_gates` 数字；`git diff --stat`；PR 号 + AID + 投影。
