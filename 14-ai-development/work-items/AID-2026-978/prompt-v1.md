You are a subagent spawned by another session.
**Windows PowerShell，禁止 WSL**。仓库 `D:\code\AiMemoryBrainArchitecture`，worktree `D:\code\_aimb_g3`。**禁止 WSL、禁止改 crates/**。

**协调方（代表 Owner）授权：开一条 PR 做 CI 管道的三项结构性修复。分支名固定 `lane-ci/plumbing`，只开这一个 PR。**

### 项 1 — `Required context drift` 在配额耗尽时误判 INCOMPLETE
实测原文：`incomplete: Protection endpoint and branch-summary fallback both failed: … HTTP 403: "API rate limit exceeded for installation"` → `REQUIRED CONTEXT DRIFT: INCOMPLETE` → exit 2（`scripts/ci/check_required_context_drift.py:213/862/967`）。本地同参数跑 **exit=0 PASS**，基线 `[]`，三方一致。

**修法**：把「安装级 403/429 配额耗尽」判为**可重试**而非 INCOMPLETE：
- REST 调用加指数退避重试（≥3 次，1s/4s/16s，仅对 403-with-rate-limit 与 429）
- REST 全部失败时**回退 GraphQL** 取 branch protection（`repository.branchProtectionRules.requiresStrictStatusChecks` / `requiredStatusCheckContexts`）
- 只有「重试 + GraphQL 回退都失败」才 INCOMPLETE
- 补测试：① 403 两次后成功 → PASS；② 403 三次且 GraphQL 也失败 → INCOMPLETE；③ 429 → 同样退避重试

### 项 2 — `GOV-DOC-001 structural checks` 在 main push 上从不运行
实测：`.github/workflows/bilingual-docs.yml` 的 `on:` 只有 `pull_request` 与 `merge_group`，**无 `push`**。所以 main 上永远不产生该检查（`git ls-remote` 与 contexts 均证实）。

**修法**：加
```yaml
  push:
    branches: [main]
```
**不许**改 job 判定强度、不许加 `continue-on-error`、不许改 job 名。

### 项 3 — `rust-workspace-test` 的 push 路径过滤有盲区
实测 `rust-phase1.yml` 的 `push.paths` 为：`Cargo.toml`、`Cargo.lock`、`crates/**`、`scripts/check_fmt.py`、`scripts/test_check_fmt.py`、`.github/workflows/rust-phase1.yml`。而本仓 workspace 成员里 **`benchmarks/brain-bench` 不在 `crates/` 下**；另外 `scripts/ci/**`、`tests/**` 的改动也不会触发。

**修法**：补上实际存在的路径模式 —— `benchmarks/**`、`scripts/ci/**`、`tests/**`。**只加，不删**任何既有条目。先用 `Get-ChildItem` 与 `cargo metadata --no-deps --format-version 1` 确认目录真实存在，写进 PR body 作为依据。

### 流程
1. `git fetch origin main`；`git worktree add D:\code\_aimb_g3 origin/main --detach`。
2. 先复现项 1（`python -X utf8 scripts\ci\check_required_context_drift.py --require-clean` 应 exit 0；再用环境变量模拟 403 触发 INCOMPLETE 路径，证明修前会红）。
3. 改三项，逐项验证：
   - 项 1：`python -X utf8 scripts\ci\test_check_required_context_drift.py` 全绿 + 新测试通过
   - 项 2/3：`python -X utf8 -c "import yaml,sys; [yaml.safe_load(open(p,encoding='utf-8')) for p in ['.github/workflows/bilingual-docs.yml','.github/workflows/rust-phase1.yml']]"` 无异常（YAML 可解析）
4. `cargo fmt --all -- --check` 必须 exit 0（本 PR 不碰 Rust）。
5. 补 AID 四件套 + claim（规：`review:` 恰 9 字段 `status: PENDING`、`documentation[*]` 用 `relationship:`、`prompt_sha256`/`prompt_file_blob_sha` 用**提交态字节** `git show HEAD:<path>`、`INDEX.md` 追加一行；探空号 `git ls-remote origin "refs/heads/aid-claims/AID-2026-9*"`）。
6. 提交 → `git checkout -B lane-ci/plumbing` → push（`-c http.proxy=http://127.0.0.1:7890`）。
7. 开 PR，**body 由 ChatGPT 产出**：`python -X utf8 D:\code\chatgpt-session-ops\scripts\chatgpt_send.py --new "<prompt>"`（给：三项失败原文、改动文件与行、验证命令与退出码、规矩 `BILINGUAL-MANIFEST: COMPLETE`）。投递失败 → 模板 + 首行 `[body-template: chatgpt-unavailable]`。
8. 等三绿 → squash 合并（最多 40 分钟）。
9. 清理 worktree。

**纪律**：只推 `lane-ci/plumbing`；不碰其它 PR；不改 `crates/**`；不动 `scripts/ci/baselines/**` 与 manifest。

**回报（≤10 行）**：项 1 修前能否触发 INCOMPLETE、修后测试结果；项 2/3 改了哪个文件哪几行；YAML 校验；AID 号 + claim create_status；PR 号 + head sha；merge commit 或阻塞原文。

---

**Follow-up instruction received during the same session (quota warning + new item 4).**

### 配额现状
`REST core 5000/5000 used，remaining=0`（约 8 分钟后重置）。GraphQL 4796/5000。
从现在起：禁止可省 REST；轮询 ≥120 秒；REST 只保留 claim 建 ref、`POST /pulls`、`PATCH /pulls/<n>`；遇 403 不重试循环，等 `resetAt`。

### 新增项 4（重要，直接由配额问题暴露）
`GOV-DOC-001 structural checks` 在某些 PR 上报：
```
input binding failed: … HTTP 403 … API rate limit exceeded for installation
```
→ **一条 required 检查因为配额耗尽而失败，等于把整个仓库的合并门禁变成随机红**。这是必须修的设计缺陷。

**修法**：找到 `.github/workflows/bilingual-docs.yml` 里做「input binding」的步骤（大概率调 REST 取 changed files / PR 元数据），改为：
1. 优先用 `github.event` 自带的 payload（`github.event.pull_request.number`、`github.event.pull_request.base.sha` 等）与本地 `git diff` 计算改动集，**不调 API**；
2. 确需 API 时改用 GraphQL（`pullRequest.files`）；
3. 对 403/429 加退避重试（≥3 次，1s/4s/16s）；
4. 只有重试后仍失败才报错，且**错误信息里必须区分「配额耗尽」与「真绑定失败」**。

### 一并修的另一处
`check_required_context_drift.py` 的 `INCOMPLETE` 也来自同一个 403（你原本的项 1）。两处共用同一套重试/GraphQL 回退逻辑，抽成一个共享 helper，不要复制两份。

**判据不变**：`check_required_context_drift.py --require-clean` exit 0；两个 workflow YAML 可解析；补的测试覆盖 403/429 与真失败两种路径。