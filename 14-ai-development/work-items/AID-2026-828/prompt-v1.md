---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`（REST 耗尽，只用 GraphQL + git 协议）。

## 上下文
main 刚合入 #2145（merge commit `8d24d5d63e`）：`crates/memory-authorization` 现在是三维 `PolicyDomain{tenant,grant_domain,issuer}`（手写 Hash）、`InvalidationSeq`、`watermark(&PolicyDomain)`、`ReasonCode` 六码 + `from_wire`，并已叠加 #2134 的 `EpochAhead` / `authorize_at_current_epoch`。你的分支 `feat/2026-12-01-authz-revocation-handle-v2-rb`（head `ca99c9641d`）堆在旧基线 `13b263e4bc` 上，需追平。

**本分支内容**：`RevocationHandleV2` 四维撤销句柄（域由 `PolicyDomain` 承载）、跨 issuer/domain/tenant 不满足、序号 gap 与 watermark 回归 fail-closed、v1 语义零改动。

## 任务（按序）
1. 新建 worktree（从 `origin/feat/2026-12-01-authz-revocation-handle-v2-rb`，不要复用可能已清空的 `%TEMP%` 目录）。
2. `git fetch origin main`；`git merge origin/main`（**不 rebase、不 force push**）。冲突只解本分支文件范围；若冲突落在 `epoch_registry.rs`/`audit.rs`/`decision_cache.rs`/`payload_binding.rs`/`delegation*.rs` 且非本分支所改，直接取 `origin/main` 版本，不要把它们带进本 PR 的 diff。
3. 验证（全绿）：
```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <wt> --test -p memory-authorization
cargo clippy -p memory-authorization --all-targets -- -D warnings
cargo fmt -p memory-authorization -- --check
```
另确认 `git grep -n "EpochDomain" -- crates/memory-authorization` 零命中。
4. AID 登记：把 `D:\code\_aimb\aid_drafts\AID-2026-823\{manifest.yaml,session-evidence.md}` 拷进 `14-ai-development/work-items/AID-2026-823/`；把 session-evidence 里的静态测试数换成**刚跑出的真实数字**（unit/integration/doc 分开写）；`base_commit_sha` 用 fork 点 main sha（822 先例，**不要**用 merge-base）；原始 prompt 用 `NOT_AVAILABLE`。然后 `python -X utf8 scripts/render_work_item_index.py --write`，`git diff` 确认只多自己一行、没删别人行。
5. 提交 AID 文件（一个 commit），普通 push。
6. GraphQL `createPullRequest`，base `main`。正文按 #2096 范式：`## Summary`、`## Verification`（真实数字）、`## Breaking change`（本 PR 应写"无"）、末尾三行 `Work Item ID: AID-2026-823` / `AI-assisted work: YES` / `Session evidence reference(s): 14-ai-development/work-items/AID-2026-823/session-evidence.md`。**正文所有仓库路径放进 ``` 围栏**。
7. 跑 `python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-823 --pull-request <PR号>`（无 token 时把 `.ghtok` 内容设进 `$env:GITHUB_TOKEN`）。若 push record 被拒（别的子代理同时在写同一 ledger），`git fetch` + rebase + 重试，最多 3 次。
8. GraphQL 读 PR 的 `mergeable` 与 `statusCheckRollup`，红项逐个归因（本 PR 引起 vs main 既有）。

## 边界
只改本分支文件与 `AID-2026-823` 目录；不改 `scripts/`；不 merge 任何 PR；不 force push；不碰别人分支与 PR；禁止 sleep/轮询超过 3 次。

## 回报（≤12 行）
PR 号与 URL、新 head、merge 冲突文件与解法、测试数、clippy/fmt、`EpochDomain` grep、claim 结果、mergeable 与红项归因、遗留问题。
