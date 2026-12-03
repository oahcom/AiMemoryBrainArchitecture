You are a subagent spawned by another session.
**Windows PowerShell，禁止 WSL**。仓库 `D:\code\AiMemoryBrainArchitecture`，worktree `D:\code\_aimb_push`。

**紧急 follow-up：`GOV-DOC-001` 的 push 模式缺失，会把 main 每次 push 都打红。**

### 现状（实测）
`#2375`（merge `d122334b`）给 `.github/workflows/bilingual-docs.yml` 加了
```yaml
  push:
    branches: [main]
```
但 `scripts/ci/pr_context.py` 只处理 `pull_request` / `merge_group`，遇到 `push` 直接 **fail-closed** 报 `unsupported GitHub event type`。所以 main 上该 job 会**每次 push 都红**——这比「不运行」更糟。

### 任务：让 `GOV-DOC-001` 在 push 上真正可用，且**不降低判定强度**
1. 读 `scripts/ci/pr_context.py` 与 `scripts/ci/check_bilingual_docs.py`，找到读取 `GITHUB_EVENT_NAME` / `GITHUB_EVENT_PATH` / `PR_BODY` 的位置。
2. 新增 **push 模式**：
   - 改动集从事件 payload 的 `before` / `after` 计算：`git diff --name-status <before> <after>`；`before` 全零（新建分支）时退化为 `git diff --name-status <after>^ <after>`，再不行就对比 `HEAD~1`。
   - `PR_BODY` 不存在时：**所有依赖 body 的豁免（`BILINGUAL-MANIFEST` / `BILINGUAL-EXCEPTION`）一律视为不存在**，即**按最严路径判定**。这是 fail-closed 的正确方向，不许改成「无 body 就跳过检查」。
   - 明确区分三种事件：`pull_request`（原行为）、`merge_group`（原行为）、`push`（新模式）。未知事件仍 fail-closed。
3. **补测试**（`scripts/ci/test_pr_context.py`）：
   - `push` + 正常改动集 → 返回改动路径列表，`pr_body=None`
   - `push` + `before` 全零 → 用 `after^` 退化且不崩
   - `push` + 无 `PR_BODY` 且改动含 normative root → **判定失败**（证明没有偷偷放宽）
   - 未知事件名 → 仍 fail-closed
4. 本地验证：
   - `python -X utf8 scripts\ci\test_pr_context.py` 全绿
   - `python -X utf8 scripts\check_bilingual_docs.py` 在当前树 exit 0（入口是 `scripts\check_bilingual_docs.py`）
   - `cargo fmt --all -- --check` exit 0
5. 补 AID 四件套 + claim（探空号 `git ls-remote origin "refs/heads/aid-claims/AID-2026-9*"`，避开已被占用的 961/978；claim 用 `--pull-request` 在 PR 建立后补）。
6. 分支 `lane-ci/push-mode` → push → 开 PR → 等三绿 → squash 合并。

**body 由 ChatGPT 产出**：`python -X utf8 D:\code\chatgpt-session-ops\scripts\chatgpt_send.py --new "<prompt>"`，prompt 里写明「`#2375` 只加了触发器未加事件模式，本 PR 补 push 模式并保持 fail-closed」，附测试名与退出码、`BILINGUAL-MANIFEST: COMPLETE` 要求。投递失败 → 模板 + 首行 `[body-template: chatgpt-unavailable]`。

**纪律**：只推 `lane-ci/push-mode`；不改 gate 强度；不碰其它 PR；`CARGO_TARGET_DIR` 用 `D:\code\_aimb_push\target`。

**回报（≤8 行）**：`pr_context.py` 改动点；4 个测试的结果；`check_bilingual_docs` exit；AID 号 + claim status；PR 号 + head sha；merge commit 或原文。
