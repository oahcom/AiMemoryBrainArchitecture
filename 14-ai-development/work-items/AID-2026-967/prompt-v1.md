# AID-2026-967 — executed prompt snapshot

This file records the prompt material that authorized and then re-scoped the work. It is
reproduced faithfully, including the superseded first version, because the correction of the
premise is itself part of the evidence: the first brief asserted a tool-install failure that the
log does not contain, and the adjudication below replaces it.

---

## Part 1 — Initial task book (superseded premise; kept for traceability)

You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。**禁止 `cmd /c`、禁止 `.cmd`/`.bat`**（弹黑窗）；重定向 `*>`，退出码 `$LASTEXITCODE`；**禁止任何 `rustup` 命令**。仓库 `D:\code\AiMemoryBrainArchitecture`，独占 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\pubapi`（detached 于最新 `origin/main`）。**绝不碰主工作区或别人 worktree**；开工记录 HEAD、收工比对，被动过就停手回报。git 抖动重试 5 次/8 秒，必要时 `-c http.proxy= -c https.proxy=`。token `D:\code\_aimb\.ghtok`（REST 易耗尽，优先 GraphQL，日志下载用 REST `actions/runs/<id>/logs`）。

## 已确认的事实（不要重复证伪，但要在 PR 里引用）
1. **RT-01..RT-20 已在 CI 全绿**：arch-gates run `47258690651` @ `f701104` → `RT SUMMARY: passed=20 failed=0`、`RT gate evaluation: PASS`。
2. 同一 run 里**唯一失败的 job 是 `public-api-snapshot`**，失败点在 `cargo-public-api` 的安装（校验和 / 重试逻辑），与 RT 无关。
3. RT-19 的严格 ratchet 已由 `#2554` 收尾（`rt19_pending_removal.json` 的 `edges` 已空），**不需要任何改动**——不要去碰 RT-19 相关文件。

## 任务
1. **拉真实失败日志**（不要猜）：
```
GET https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/actions/runs/47258690651/jobs
GET .../actions/jobs/<job_id>/logs        （跟随 302 到 blob，别把 HTML 当日志）
```
贴出 `public-api-snapshot` job 的失败原文（含 `checksum`、`cargo install`、`cargo-public-api` 版本、`exit code`）。
2. **定位 workflow 步骤**：`.github/workflows/arch-gates.yml` 里哪一步装 `cargo-public-api`，用的什么写法定版本/校验和/重试。读源码，给 文件:行。
3. **判定失败类型**，三类之一：
   - `PIN_MISMATCH`（写死的 checksum 与当前 crate 内容不符 / 版本已 yanked）；
   - `NETWORK_FLAKE`（无重试或重试不足、crates.io 超时）；
   - `TOOLING`（安装方式本身不可靠，例如手写 curl + sha256 校验而非官方 action）。
4. **最小修复**，按类型对应：
   - 优先用官方/成熟 action 替代手写安装（如 `taiki-e/install-action` 或 `cargo-binstall`），**不要**自己发明校验逻辑；
   - 若必须保留手写安装：加**有界重试 + 明确的版本锁定**，并在失败时打印实际 checksum 与期望值对比；
   - **禁止**降低校验强度（不许 `--no-verify`、不许跳过 checksum、不许 `continue-on-error` 掩盖）。
5. **不要**动 `arch-gates.yml` 里 RT 相关 job、不要改 `check_rt_gates.py`、不要改任何 RT 登记（`rt_gates.json`）。
6. **验证**：
   - 本地能做的：`python -c "import yaml;yaml.safe_load(open('.github/workflows/arch-gates.yml'))"` 语法校验 + 逐行 diff 自检；
   - 真验证：开 PR 后等 `arch-gates` 跑，把 `public-api-snapshot` job 的新结果（成功/失败 + 关键行）贴进 PR 评论并回报。若首轮仍失败，按新日志继续修（最多 2 轮），**不要靠重跑碰运气**。

## 交付
分支 `fix/2026-12-04-public-api-snapshot-install`。AID 取 **960–969** 最小空闲（`git ls-remote origin "refs/heads/aid-claims/AID-2026-96*"` + `git grep "AID-2026-96" origin/main` 双检），目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。提交 → push（**严禁 force push**）→ 开 PR（base `main`）。标题 `fix(ci): make public-api-snapshot tool install deterministic (AID-2026-96X)`。正文：`## Summary`、`## Failure evidence`（日志原文）、`## Root cause`（三类判定 + 文件:行）、`## Fix`、`## Why this is not a weakened check`（逐条说明校验强度未降）、`## Verification`（语法校验 + PR 上 CI 结果）、`## Not touched`（未动 RT job / 未动 rt_gates.json / 未碰 RT-19）、`## Breaking change`、`## Related issue(s)`（`NONE`+空映射表头）、三行 trailer（围栏外）。claim 重试 6 次；`CONFLICTING` 则 `git merge origin/main`，`INDEX.md` 取 `origin/main` 后重跑 `render_work_item_index.py --write`。

## 回报（≤10 行）
日志失败原文一行 / 失败类型判定 / workflow 文件:行 / 改法一句 / 校验强度未降的证据 / PR 号 / head / claim / PR 上 public-api-snapshot 新结果 / `cmd usage = NONE`。

---

## Part 2 — First execution report (premise refutation, delivered verbatim)

**停止执行，前提被证伪，先回报**（按 AGENTS.md「实测与前提不符 ⇒ 立即停止并回报」）。

1. **日志失败原文**（job `144792441897`）：安装成功 —— `Installed package cargo-public-api v0.53.0` / `cargo-public-api 0.53.0`；真正失败在 `python3 scripts/ci/public_api_snapshot.py --mode check` → `Public API snapshots differ. Review the diff, then run --mode update.` → `##[error]Process completed with exit code 1`。日志里**没有**任何 `checksum` 失败、`cargo install` 重试、版本 yanked。那行 `if [[ $attempt == 5 ]] || ! grep -Fq 'checksum failed for '` 来自 `dtolnay/rust-toolchain@stable` 的内部脚本，与 cargo-public-api 无关。
2. **失败类型：三类都不成立**（非 PIN_MISMATCH / 非 NETWORK_FLAKE / 非 TOOLING）。真实类型是 **SNAPSHOT_DRIFT**：`#2644`（`f701104`）在 `crates/memory-event-store-sqlite/src/authoritative_fence.rs:500` 新增 `target_projection_for`，但没重生成两份 golden snapshot。
3. **workflow 定位**：`.github/workflows/arch-gates.yml:170-171` 就是一行 `cargo +stable install cargo-public-api --version 0.53.0 --locked` —— 没有手写 curl、没有 sha256、没有自定义重试。所以任务书里"手写校验逻辑"这一前提在源码里不存在，换成 `taiki-e/install-action` 不会修好任何东西。
4. **正确的最小修复**：已在 worktree 内改好（未提交未 push）——两个 snapshot 各 `+1` 行，LF/尾换行/无 BOM 均保持，`git diff` 仅 2 个 hunk；`yaml.safe_load` OK。
5. **需要你裁决**：任务书要求的 branch `fix/2026-12-04-public-api-snapshot-install` 与标题 "make public-api-snapshot tool install deterministic" 会把一个**不存在的安装问题**写进永久记录，`## Why this is not a weakened check` 也无对象可写。我不替你落这个 PR。

建议改判为：branch `fix/2026-12-04-public-api-snapshot-drift`，标题 `fix(ci): regenerate public-api snapshots for AuthoritativeForgetFence::target_projection_for (AID-2026-96X)`，正文的 `## Root cause` 写 `#2644` 漏更新 golden baseline。你点头我就取 AID、补 manifest/evidence/prompt-v1、push 开 PR 并跟 CI。

worktree HEAD `54ad6af`（我新建的 `pubapi`，原来不存在）；无他人改动；`cmd usage = NONE`。

---

## Part 3 — Adjudication (authoritative, current scope)

裁决：**批准改判，按你的版本执行。** 我原来那条任务书的前提是错的（"安装/checksum 问题"），日志证据表明是 `SNAPSHOT_DRIFT`。不要把不存在的安装问题写进任何永久记录。

### 执行清单
1. 分支：`fix/2026-12-04-public-api-snapshot-drift`（丢弃旧名 `...-install`）。
2. 标题：`fix(ci): regenerate public-api snapshots for AuthoritativeForgetFence::target_projection_for (AID-2026-96X)`。
3. 正文 `## Root cause` 写明：`#2644`（`f701104`）在 `crates/memory-event-store-sqlite/src/authoritative_fence.rs:500` 新增 `target_projection_for`，未重生成两份 golden snapshot；`cargo-public-api` 安装本身成功（`Installed package cargo-public-api v0.53.0`）。
4. **额外硬要求（防止"盲目重生成"掩盖真实漂移）**：在 PR 正文贴出两份 snapshot 的完整 `diff`（就 2 行），并**逐行解释**每一行为什么必须新增——必须能对上 `target_projection_for` 的签名；如果 diff 里出现**任何与这个符号无关**的增删，停手回报，不要提交。
5. `## Why this is not a weakened check` 改写为：`snapshot 校验逻辑未改；只是补上 #2644 遗漏的 golden 更新；--mode check 仍会在任何未来漂移时失败`。
6. `## Not touched` 保留：未动 workflow、未动 RT job、未动 `rt_gates.json`、未碰 RT-19。
7. AID 取 **960–969** 最小空闲（ls-remote + grep 双检），manifest 必须有 `session_reference_status`，`prompt-v1.md` 用本消息 + 你上一条回报的原文（含日志失败原文）作为任务书内容。
8. push（严禁 force push）→ 开 PR → **跟到 `arch-gates` 跑完**，把 `public-api-snapshot` job 的新结论贴进 PR 评论。首轮若仍红，按新日志继续（最多 2 轮），不靠重跑碰运气。
9. 若 `CONFLICTING`：`git merge origin/main`，`INDEX.md` 取 `origin/main` 后重跑 `render_work_item_index.py --write`。

### 回报（≤8 行）
PR 号 / head / AID / snapshot diff 两行原文 + 每行对应符号的说明 / claim 结果 / mergeable / `public-api-snapshot` 新结论 / `cmd usage = NONE`。
