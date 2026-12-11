---
document_metadata:
  domain: memory-context
  role: normative-standard
  steward: "Owner G (Primary, Memory Context); Owner F/D/I (Cross-Domain Co-Review)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1078/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 pure-architecture contract for Issue #1146; Owner G/F/D/I adjudication and Stage 2 implementation (#1144) pending."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  bilingual_counterpart:
    source: "06-memory-context/context-version-parent-identity-and-lineage-contract.md"
    en: "docs/en/06-memory-context/context-version-parent-identity-and-lineage-contract.md"
---

# ContextVersion 父版本身份归属与血缘校验契约

> 原文：`06-memory-context/context-version-parent-identity-and-lineage-contract.md` · Source revision: `3dad322763a9b3cc16dfb54394532f4a20d41f10`

- **关联 Issue**：`#1146`（`[MEMORY CONTEXT] Validate that a ContextVersion parent belongs to the same Context`；批次框架 `#1099`；总览 `#1870`）。
- **状态**：**候选规范（Stage 1 纯架构契约）** — 面向 Memory Context 父版本绑定的规范性领域契约；不授权 Stage 2 代码实现、Schema/DDL 变更或修改 `crates/**`。
- **权责归属**：Owner G（主责 — `ContextVersion`、`ContextHead`、`ContextChangeSet` 领域契约）；Owner F / Storage（协审 — 权威持久化 `ContextVersion` 存储、CAS、崩溃恢复与重放）；Owner D（规范修订解析与遗忘现势性）；Owner I（鉴权与 Scope 权威）。
- **基线锚点**：`06-memory-context/context-version-contract-convergence.md`、`06-memory-context/context-version-immutability-decision.md`、`06-memory-context/context-versioning.md`，以及关联 Issue `#1144`（持久化 `ContextVersion` 历史与权威头指针）、`#1143`（按精确 Context 身份隔离的幂等重放）与 `#1119`（`ClaimRevision` 接收时的同 Claim 父版本校验）。

## 1. 范围、问题陈述与权责边界

### 1.1 针对的架构缺陷

仅校验调用方传入的 `ContextHead.context_id == ContextChangeSet.context_id` 以及 `ContextHead.version == ContextChangeSet.base_version` **不足以**证明父版本血缘的完整性。由于 `ContextHead` 可由调用方自行构造且仅携带 `(context_id, version, sequence)`，调用方可伪造一个声称 `context_id = B` 且 `version = Some(V-A1)`（其中 `V-A1` 实际属于 Context `A`）的 `ContextHead`，再提交 `base_version = Some(V-A1)` 的 Context `B` 变更集，从而将 Context `A` 的不可变历史非法拼接到 Context `B` 中。

跨 Context 父版本拼接会污染 Scope、Agent、Session 与 Forget 血缘边界，导致审计重建不可信。本契约在纯架构层面完整闭合 Issue `#1146` 在接收提交、反序列化与持久化重放全路径上的父版本归属规范缺口。

### 1.2 权责边界

1. **Owner G（Memory Context）** 拥有 `ContextVersion`、`ContextHead` 与 `ContextChangeSet` 的父血缘不变量、显式父版本引用契约、拒绝语义及有界 `ParentResolver` 端口契约。
2. **Owner F / Storage** 拥有权威 `ContextVersion` 存储的持久化、比较并交换（CAS）头指针推进、崩溃恢复及持久化重放校验（`#1144`）。
3. **Owner I（AuthZ & Scope）** 保留对鉴权决策与 Scope 有效性的唯一权威；本契约不转移或削弱 Owner I 权责。
4. **Owner D（Memory Brain）** 保留对规范修订解析与遗忘现势性的唯一权威。
5. **非目标**：本契约**不**裁决是否允许 Context 分叉（branching），**不**授权修改 `crates/**` 代码或 DDL，也**不**弱化任何必选 CI 检查或分支保护规则。

## 2. 规范性父版本身份与血缘不变量（`CVP-01` – `CVP-07`）

### `CVP-01` — 强制权威父版本解析

在接收任何非创世（non-genesis）后继 `ContextVersion` 之前，提交路径必须通过**权威 `ContextVersion` 存储**（经由按父版本标识查询的显式 `ParentResolver` / 权威存储接口）解析所引用的父 `ContextVersion`。调用方提供的 `ContextHead` 仅作为非信任并发/乐观检查令牌，绝不能作为父版本存在性、归属同一 Context 或序号一致性的权威证明。

### `CVP-02` — 同 Context 父版本身份绑定

对每个解析出的父 `ContextVersion`，提交路径必须强制满足：

- `resolved_parent.context_id == change_set.context_id`
- `resolved_parent.context_id == head.context_id`

一旦 `resolved_parent.context_id != change_set.context_id`，提交必须直接拒绝并返回显式跨 Context 父版本错误（`CrossContextParentRejected`），即便 `head.context_id == change_set.context_id` 且 `head.version == change_set.base_version` 亦不得放行。

### `CVP-03` — 严格单调序号连续性

对每个非创世后继版本，提交路径必须强制满足：

- `resolved_parent.sequence == head.sequence`
- `new_version.sequence == resolved_parent.sequence + 1`

任何序号不匹配、跳跃、回退或溢出均必须在任何状态变更前失效关闭（`ParentSequenceMismatch`）。

### `CVP-04` — 显式父版本引用与三重版本 ID 一致性

`ContextChangeSet` / 后继接收契约必须携带可解析的显式父版本引用（`base_version` / `parent_version_id`，落实 Owner 裁决 `#1146` C1），不得仅依赖外部调用方传入的头指针。对每个非创世后继版本，以下三处版本标识必须完全一致：

- `resolved_parent.version_id == head.version`
- `resolved_parent.version_id == change_set.base_version`
- `new_version.parent_version_id == Some(resolved_parent.version_id)`

若所引用的父版本在权威存储中不存在（`ParentVersionNotFound`）或与权威当前头指针不一致（`StaleContextHead`），必须拒绝提交。

### `CVP-05` — 创世版本与后继版本边界

1. **创世版本（Context 初始版本）**：
   - 必须要求 `head.version == None`、`change_set.base_version == None`、`head.sequence == 0`，且 `new_version.parent_version_id == None`、序号符合 `06-memory-context/context-version-contract-convergence.md` 的初始序号规则（严格无父版本）。
   - 必须经权威存储确认 `change_set.context_id` 尚无已提交历史版本；否则以 `StaleContextHead` / `GenesisAlreadyExists` 拒绝。
   - 任何携带非空父版本或非零头序号的创世请求均必须拒绝（`InvalidGenesisParent`）。
2. **非创世后继版本**：
   - 必须提供 `Some(parent_version_id)` 且解析为属于同一 `context_id` 的权威 `ContextVersion`（`CVP-01` – `CVP-04`）。
   - 缺失、跨 Context、过期或序号不一致的父版本必须在提交前全部拒绝。

### `CVP-06` — 失效关闭原子性与幂等状态隔离

任何违反 `CVP-01` – `CVP-05` 的请求均必须以零可观测副作用失效关闭：

- 不得推进任何 `ContextHead`（权威或缓存）。
- 不得持久化或暴露任何部分/被拒的 `ContextVersion`。
- 不得创建、修改或污染按 Context 隔离的幂等记录（`#1143`）。

### `CVP-07` — 反序列化、持久化重放与崩溃恢复强制校验

父版本身份与血缘不变量（`CVP-01` – `CVP-06`）绝不能仅在内存构造函数或 API 入口处执行。持久化 `ContextVersion` 记录的反序列化、持久化日志重放及崩溃恢复重建（`#1144`）必须同样强制验证：

1. 每个非创世 `ContextVersion` 引用的父 `ContextVersion` 真实存在且 `context_id` 与自身完全一致。
2. 序号相对解析后的父版本严格单调递增 `+1`。
3. 重放或恢复期间若遇到损坏或跨 Context 拼接记录，必须失效关闭并中止恢复，严禁静默重建受污染的 Context 头指针。

## 3. 规范 Context 历史拓扑

在本契约约束下，单个 `Context` 的规范已提交历史是由唯一创世 `ContextVersion` 生根、形态良好的单 Context 父链，所有 `parent_version_id` 边严格位于同一 `context_id` 内部。未来治理是否批准单 Context 内的显式受控分叉模型不属于 `#1146` 的裁决范围；即便未来引入受控分叉模型，跨 Context 父边仍无条件禁止。

## 4. 约束性对抗一致性与红线用例矩阵

声称满足 `#1146` 的 Stage 2 实现 PR 必须同时提供覆盖 Owner G 有界 `ParentResolver` 语义与 Owner F/Storage 持久化重放（`#1144`）的自动化对抗测试，且必须包含 Owner 绑定的红线用例 `commit_rejects_parent_from_other_context`：

| 用例 ID | 对抗场景 | 预期规范结果 |
|---|---|---|
| `commit_rejects_parent_from_other_context`（**Owner 绑定红线用例**） | Context `A` 已提交 `V-A1`；调用方构造 `ContextHead { context_id: B, version: Some(V-A1), sequence: 1 }` 并提交 `base_version = Some(V-A1)` 的 `B` 变更集。 | 拒绝（`CrossContextParentRejected`）；`A` 与 `B` 头指针均不推进；幂等状态不变。 |
| `commit_rejects_missing_parent_version` | 调用方为 Context `B` 提交后继变更集，其 `base_version` 在权威存储中不存在。 | 拒绝（`ParentVersionNotFound`）；零状态与零幂等副作用。 |
| `commit_rejects_wrong_parent_sequence` | 调用方提供合法同 Context 父版本 `V-B1`（序号 `1`），但伪造 `head.sequence = 5` 或 `0`。 | 拒绝（`ParentSequenceMismatch`）；零状态与零幂等副作用。 |
| `commit_rejects_stale_head_version` | Context `B` 已推进至 `V-B2`；调用方仍基于 `V-B1` 提交 `ChangeSet`。 | 拒绝（`StaleContextHead`）；头指针保持 `V-B2`。 |
| `commit_rejects_genesis_with_parent_or_nonzero_sequence` | 创世提交携带 `base_version = Some(...)` 或 `head.sequence != 0`，或目标 Context 已有创世版本。 | 拒绝（`InvalidGenesisParent` / `GenesisAlreadyExists`）。 |
| `replay_rejects_cross_context_parent_splice` | 持久化重放 / 反序列化遇到 `B` 的 `ContextVersion` 其 `parent_version_id` 解析指向 Context `A`。 | 重放/恢复失效关闭，禁止重建受污染头指针。 |
| `commit_accepts_valid_same_context_chain` | Context `B` 依次提交创世 `V-B1`（`parent=None`）与后继 `V-B2`（`parent=Some(V-B1)`，`sequence=parent.sequence+1`）。 | 接收；权威头指针正常推进，重启重放结果完全一致。 |

## 5. 验证范围与可追溯性

- **本 PR 交付范围**：Stage 1 纯架构契约（`06-memory-context/context-version-parent-identity-and-lineage-contract.md`）、同步的 EN/ZH-CN 双语镜像，以及 1 对 1 Work Item `AID-2027-1078`（`14-ai-development/work-items/AID-2027-1078/manifest.yaml`、`prompt-v1.md`、`session-evidence.md`）。
- **延期至 Stage 2 / Storage 轨道（`#1144`）**：`crates/memory-context/**` 的 Rust trait/实现改动、持久化 `ContextVersion` 存储 CAS/恢复实现及可执行 Rust 一致性测试。本纯架构 PR 不声称已完成任何运行时代码改动或测试执行。
