You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`（REST 耗尽，只用 GraphQL + git 协议）。

## 上下文
main 刚合入 #2145（merge commit `8d24d5d63e`）：三维 `PolicyDomain{tenant,grant_domain,issuer}`、`InvalidationSeq`、`watermark(&PolicyDomain)`、`ReasonCode` 六码 + `from_wire`，并叠加 #2134 的 `EpochAhead`/`authorize_at_current_epoch`。你的分支 `feat/2026-12-01-authz-decision-cache-twelve-rb`（head `6da712e918`）堆在旧基线 `13b263e4bc` 上，需追平。

**本分支内容**：canon §14 十二维缓存键 **`PolicyDecisionCacheKey`**（不进根导出，只走 `memory_authorization::decision_cache::` 路径）；八选最早失效；TTL 非证明；`INDETERMINATE` 永不缓存；main 的 10 维 `DecisionCacheKey`/`AuthorizationDecisionCache` 作为 legacy 保持签名逐字不变；两条 `compile_fail` doctest 硬隔离新旧键。

## 任务（按序）
1. 新建 worktree（从 `origin/feat/2026-12-01-authz-decision-cache-twelve-rb`，不要复用可能已清空的 `%TEMP%` 目录）。
2. `git fetch origin main`；`git merge origin/main`（**不 rebase、不 force push**）。冲突只解本分支文件范围（`decision_cache.rs`、`lib.rs` 中 `pub use decision_cache` 块、`tests/`）；其它文件冲突取 `origin/main`。
3. 验证（全绿）：
```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <wt> --test -p memory-authorization
cargo clippy -p memory-authorization --all-targets -- -D warnings
cargo fmt -p memory-authorization -- --check
```
另确认：`git grep -n "EpochDomain" -- crates/memory-authorization` 零命中；`lib.rs` 里 `pub use decision_cache::{...}` 与 `origin/main` **字节相同**；`PolicyDecisionCacheKey` 在 `lib.rs` 零命中。
4. AID 登记：把 `D:\code\_aimb\aid_drafts\AID-2026-825\{manifest.yaml,session-evidence.md}` 拷进 `14-ai-development/work-items/AID-2026-825/`；静态测试数换成**真实数字**；`base_commit_sha` 用 fork 点 main sha（822 先例）；原始 prompt 用 `NOT_AVAILABLE`。然后 `python -X utf8 scripts/render_work_item_index.py --write`，`git diff` 确认只多自己一行。
5. 提交 AID 文件，普通 push。
6. GraphQL `createPullRequest`，base `main`。正文：`## Summary`、`## Verification`（真实数字）、`## Breaking change`（写"无：`DecisionCacheKey` 与 `AuthorizationDecisionCache` 签名与 main 逐字一致；12 维键以新名 `PolicyDecisionCacheKey` 提供，不进根导出"）、末尾三行 `Work Item ID: AID-2026-825` / `AI-assisted work: YES` / `Session evidence reference(s): 14-ai-development/work-items/AID-2026-825/session-evidence.md`。**所有仓库路径放进 ``` 围栏**。
7. 跑 `python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-825 --pull-request <PR号>`（无 token 时把 `.ghtok` 内容设进 `$env:GITHUB_TOKEN`）。push record 被拒则 fetch + rebase 重试，最多 3 次。
8. GraphQL 读 `mergeable` 与 `statusCheckRollup`，红项逐个归因。

## 边界
只改本分支文件与 `AID-2026-825` 目录；不改 `scripts/`；不 merge、不 force push、不碰别人分支与 PR；禁止 sleep/轮询超过 3 次。

## 回报（≤12 行）
PR 号与 URL、新 head、merge 冲突与解法、测试数、clippy/fmt、三条 grep/diff 结果、claim 结果、mergeable 与红项归因、遗留问题。

---

【补充约束，优先级高于原任务】防撞车：有其它会话在并发抢 AID 号（`AID-2026-823` 已被别家引用，本家 PR1 已改到 828）。你的 `AID-2026-825` 在跑 claim 之前必须实测自检：

1. `git ls-remote origin "refs/heads/aid-claims/AID-2026-825"` 必须为空；
2. `git grep "AID-2026-825" origin/main` 必须为空；
3. `git ls-remote origin "refs/heads/aid-claims/*"` 确认 823–832 区间没有别家的新 ref。

任一条不满足 → 立即改号，按 826、827、829、830…832 顺序取第一个满足三条的号（**避开 824/828**，那两个是本家的），目录、manifest `work_item_id`、session-evidence、PR 正文三行全部跟着改，回报第一行写实际号。

claim 报 record 已存在或 push 被拒（non-fast-forward）即视为被抢先，改号重来最多 2 次，仍失败就在回报里写清冲突号与时间。

其余约束不变。

---

【补充裁决，并入你的任务】Owner 裁定（`reply-6b0ce1c9-131131.md` Q2=A）：

1. **必须**在 `14-ai-development/work-items/<你的AID>/` 里放 `prompt-v1.md`，内容是**你实际收到的这份任务书原文逐字**（含"Windows PowerShell，禁止 WSL"那句、上下文、步骤、边界、回报要求），不得润色/摘要/重排；`session-evidence.md` 里注明"来源：实际下发给子代理的任务书"，并保留"ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE"的声明。不这么做 `Prompt-to-commit trace` 会新增 `NO_TRACE` 红灯。
2. **claim 若失败不要硬重试**：`claim_work_item.py` 有已知缺陷（`/git/trees/{sha}?recursive=1` 的 ~1MB 响应稳定截断，抛 `http.client.IncompleteRead`），正在另一条修复 PR 里修。你只需把 claim 失败的原样错误写进回报，**不要**手工构造 record、不要绕过脚本、不要改 `scripts/`。修复合入后我会统一补 claim。
3. 其余不变：PR 照开、正文三行照写、红项归因照做。

回报里加一行：`prompt-v1.md` 是否已落盘 + claim 失败的错误摘要。
