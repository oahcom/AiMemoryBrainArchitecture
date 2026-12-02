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

This file snapshots the assignment text supplied for the AID-2026-827 registration
step. It records the stated task and constraints; it does not independently attest
that every instruction was executed, that a claim was accepted, or that the change
was reviewed, approved, or merged.

The prompt that produced the branch head `c9d17a7b43` is `NOT_AVAILABLE`: that
implementation session's original assignment text was not retained, so no digest of
it can be published here. What follows is the registration assignment only.

```text
You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 D:\code\AiMemoryBrainArchitecture，token D:\code\_aimb\.ghtok（REST 耗尽，只用 GraphQL + git 协议）。

## 上下文
main 刚合入 #2145（merge commit 8d24d5d63e）：三维 PolicyDomain{tenant,grant_domain,issuer}、
InvalidationSeq、watermark(&PolicyDomain)、ReasonCode 六码 + from_wire。你的分支
feat/2026-12-01-authz-delegation-epoch-cascade-v2（head c9d17a7b43）堆在旧基线 13b263e4bc 上，需追平。

本分支内容：canon §13 要求的一次 epoch 整体级联（chain_epoch 与域内 watermark 一次比较，级联失效全部后代）；
O-7 深度上限由授权方注入且受 MAX_DELEGATION_HARD_DEPTH 硬上限约束、checked_limit 复核、缺失即
DepthPolicyMissing fail-closed；v1 的 validate_delegation_chain/validate_delegation_validity/
DelegationGrant/DelegationChain 语义与签名零漂移。

Owner 裁决：work/authz-delegation（4adcd723bc）标记 superseded，不回推、不 force push、不追加提交；
本分支是 delegation 的唯一合入载体。

## 任务（按序）
1. 新建 worktree（从 origin/feat/2026-12-01-authz-delegation-epoch-cascade-v2，不要复用可能已清空的 %TEMP% 目录）。
2. git fetch origin main；git merge origin/main（不 rebase、不 force push）。冲突只解 delegation.rs/
   delegation_validity.rs/lib.rs 中 delegation 相关导出行；其它文件冲突取 origin/main。
3. 验证（全绿）：oc_tools.py cargo-check --worktree <wt> --test -p memory-authorization；
   cargo clippy -p memory-authorization --all-targets -- -D warnings；
   cargo fmt -p memory-authorization -- --check。
   另确认 git grep -n "EpochDomain\|EpochAssessment\|EpochRegistryError" -- crates/memory-authorization 零命中；
   main 既有的 delegation 根导出（validate_delegation_chain/DelegationChain/DelegationGrant/
   DelegationGrantRef/EffectiveDelegation/MAX_DELEGATION_DEPTH/validate_delegation_validity）一个未删；
   v2 路径无 revoked: impl Fn 之类逐条撤销。
4. AID 登记：把 D:\code\_aimb\aid_drafts\AID-2026-827\{manifest.yaml,session-evidence.md} 拷进
   14-ai-development/work-items/AID-2026-827/；静态测试数换成真实数字；base_commit_sha 用 fork 点 main sha
   （822 先例）；原始 prompt 用 NOT_AVAILABLE。然后 python -X utf8 scripts/render_work_item_index.py --write，
   git diff 确认只多自己一行。
5. 提交 AID 文件，普通 push。
6. GraphQL createPullRequest，base main。正文：## Summary、## Verification（真实数字）、
   ## Breaking change（无：v1 delegation API 签名与语义零漂移，v2 为增量）、
   ## Superseded（写明 work/authz-delegation @ 4adcd723bc 被本分支取代、不回推）、
   末尾三行 Work Item ID / AI-assisted work: YES / Session evidence reference(s)。
   所有仓库路径放进 ``` 围栏。
7. 跑 scripts/ci/claim_work_item.py --id AID-2026-827 --pull-request <PR号>（无 token 时把 .ghtok 内容设进
   $env:GITHUB_TOKEN）。push record 被拒则 fetch + rebase 重试，最多 3 次。
8. GraphQL 读 mergeable 与 statusCheckRollup，红项逐个归因。

## 边界
只改本分支文件与 AID-2026-827 目录；不改 scripts/；不碰 work/authz-delegation；不 merge、不 force push、
不碰别人分支与 PR；禁止 sleep/轮询超过 3 次。
```
