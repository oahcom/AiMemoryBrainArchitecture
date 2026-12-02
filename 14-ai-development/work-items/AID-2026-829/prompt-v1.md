---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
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

来源：实际下发给子代理的任务书。以下为原文逐字，未润色、未摘要、未重排。

ChatGPT 会话侧原始裁决请求：NOT_AVAILABLE。

---

You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`（REST 耗尽，只用 GraphQL + git 协议）。

## 上下文
main 刚合入 #2145（merge commit `8d24d5d63e`）：三维 `PolicyDomain{tenant,grant_domain,issuer}`、`InvalidationSeq`、`watermark(&PolicyDomain)`、`ReasonCode` 六码 + `from_wire`。你的分支 `feat/2026-12-01-authz-delegation-epoch-cascade-v2`（head `c9d17a7b43`）堆在旧基线 `13b263e4bc` 上，需追平。

**本分支内容**：canon §13 要求的一次 epoch 整体级联（`chain_epoch` 与域内 watermark 一次比较，级联失效全部后代）；O-7 深度上限由授权方注入且受 `MAX_DELEGATION_HARD_DEPTH` 硬上限约束、`checked_limit` 复核、缺失即 `DepthPolicyMissing` fail-closed；v1 的 `validate_delegation_chain`/`validate_delegation_validity`/`DelegationGrant`/`DelegationChain` 语义与签名零漂移。

**Owner 裁决**：`work/authz-delegation`（`4adcd723bc`）标记 superseded，**不回推、不 force push、不追加提交**；本分支是 delegation 的唯一合入载体。

## 任务（按序）
1. 新建 worktree（从 `origin/feat/2026-12-01-authz-delegation-epoch-cascade-v2`，不要复用可能已清空的 `%TEMP%` 目录）。
2. `git fetch origin main`；`git merge origin/main`（**不 rebase、不 force push**）。冲突只解 `delegation.rs`/`delegation_validity.rs`/`lib.rs` 中 delegation 相关导出行；其它文件冲突取 `origin/main`。
3. 验证（全绿）：
```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <wt> --test -p memory-authorization
cargo clippy -p memory-authorization --all-targets -- -D warnings
cargo fmt -p memory-authorization -- --check
```
另确认：`git grep -n "EpochDomain\|EpochAssessment\|EpochRegistryError" -- crates/memory-authorization` 零命中；main 既有的 delegation 根导出（`validate_delegation_chain`/`DelegationChain`/`DelegationGrant`/`DelegationGrantRef`/`EffectiveDelegation`/`MAX_DELEGATION_DEPTH`/`validate_delegation_validity`）**一个未删**；v2 路径无 `revoked: impl Fn` 之类逐条撤销（给 grep 证据，v1 遗留面可保留但必须说明）。
4. AID 登记：把 `D:\code\_aimb\aid_drafts\AID-2026-827\{manifest.yaml,session-evidence.md}` 拷进 `14-ai-development/work-items/AID-2026-827/`；静态测试数换成**真实数字**；`base_commit_sha` 用 fork 点 main sha（822 先例）；原始 prompt 用 `NOT_AVAILABLE`。然后 `python -X utf8 scripts/render_work_item_index.py --write`，`git diff` 确认只多自己一行。
5. 提交 AID 文件，普通 push。
6. GraphQL `createPullRequest`，base `main`。正文：`## Summary`、`## Verification`（真实数字）、`## Breaking change`（写"无：v1 delegation API 签名与语义零漂移，v2 为增量"）、`## Superseded`（写明 `work/authz-delegation` @ `4adcd723bc` 被本分支取代、不回推）、末尾三行 `Work Item ID: AID-2026-827` / `AI-assisted work: YES` / `Session evidence reference(s): 14-ai-development/work-items/AID-2026-827/session-evidence.md`。**所有仓库路径放进 ``` 围栏**。
7. 跑 `python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-827 --pull-request <PR号>`（无 token 时把 `.ghtok` 内容设进 `$env:GITHUB_TOKEN`）。push record 被拒则 fetch + rebase 重试，最多 3 次。
8. GraphQL 读 `mergeable` 与 `statusCheckRollup`，红项逐个归因。

## 边界
只改本分支文件与 `AID-2026-827` 目录；不改 `scripts/`；不碰 `work/authz-delegation`；不 merge、不 force push、不碰别人分支与 PR；禁止 sleep/轮询超过 3 次。

## 回报（≤12 行）
PR 号与 URL、新 head、merge 冲突与解法、测试数、clippy/fmt、grep 证据与既有导出核对、claim 结果、mergeable 与红项归因、遗留问题。

---

【补充约束，优先级高于原任务】防撞车：有其它会话在并发抢 AID 号（`AID-2026-823` 已被别家引用，本家 PR1 已改到 828）。你的 `AID-2026-827` 在跑 claim 之前必须实测自检：

1. `git ls-remote origin "refs/heads/aid-claims/AID-2026-827"` 必须为空；
2. `git grep "AID-2026-827" origin/main` 必须为空；
3. `git ls-remote origin "refs/heads/aid-claims/*"` 确认 823–832 区间没有别家的新 ref。

任一条不满足 → 立即改号，按 829、830…832 顺序取第一个满足三条的号（**避开 824/825/826/828**，那是本家的），目录、manifest `work_item_id`、session-evidence、PR 正文三行全部跟着改，回报第一行写实际号。

claim 报 record 已存在或 push 被拒（non-fast-forward）即视为被抢先，改号重来最多 2 次，仍失败就在回报里写清冲突号与时间。

其余约束不变（尤其：不碰 `work/authz-delegation`、不 force push）。

---

【补充裁决，并入你的任务】Owner 裁定（`reply-6b0ce1c9-131131.md` Q2=A）：

1. **必须**在 `14-ai-development/work-items/<你的AID>/` 里放 `prompt-v1.md`，内容是**你实际收到的这份任务书原文逐字**（含"Windows PowerShell，禁止 WSL"那句、上下文、步骤、边界、回报要求），不得润色/摘要/重排；`session-evidence.md` 里注明"来源：实际下发给子代理的任务书"，并保留"ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE"的声明。不这么做 `Prompt-to-commit trace` 会新增 `NO_TRACE` 红灯。
2. **claim 若失败不要硬重试**：`claim_work_item.py` 有已知缺陷（`/git/trees/{sha}?recursive=1` 的 ~1MB 响应稳定截断，抛 `http.client.IncompleteRead`），正在另一条修复 PR 里修。你只需把 claim 失败的原样错误写进回报，**不要**手工构造 record、不要绕过脚本、不要改 `scripts/`。修复合入后我会统一补 claim。
3. 其余不变：PR 照开、正文三行照写、红项归因照做；`work/authz-delegation` 仍然不碰。

回报里加一行：`prompt-v1.md` 是否已落盘 + claim 失败的错误摘要。
