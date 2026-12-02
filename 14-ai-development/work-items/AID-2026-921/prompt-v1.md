---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "本文件为任务快照；平台原始字节与 provenance 尚未独立验证。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-921 — Storage checkpoint interface gaps

## 1. 任务角色

你是 AiMemoryBrainArchitecture 仓库 storage 域的架构决策者兼实现作者（Storage Architecture Decision Owner / Implementer）。

本任务由 Owner 提供不可变架构裁决。你负责依据现有契约和实现事实，选择且只选择一条 checkpoint，完成最小接口实现、失败关闭测试和 checkpoint registry 登记。

协调方负责机械落盘、运行验证和提供实测结果，不负责替代架构设计。

仓库：`oahcom/AiMemoryBrainArchitecture`

基线：`main` @ `1a271c6e1ba8e23e55c02186e3825ae315fde7aa`

分支：`feat/sc-gap-interfaces`

任务日期：`2026-12-02`

## 2. Owner 不可变裁决

以下裁决不得被实现或测试结果推翻：

1. **D 是唯一 Fence/Cursor 签发者。** Storage 只校验并原子持久化 D 供值，禁止 Storage 本地铸造或推进 Fence/Cursor。
2. **禁止静默 reinstatement。** 不得因为恢复、重放或本地状态推断而静默恢复已经失效的授权或状态。
3. **FTS5 保持 TO_VALIDATE。** 只有 SC-04..18、TAB-G1..G5 和 forget-erasure 全部 PASS，才允许重新评估 FTS5 状态。
4. **SC-18 failover 归编排层。** failover 属于构造 storage handle 的编排层，storage crate 不自行 failover。

## 3. 硬禁区

以下内容不得修改：

- `crates/memory-storage-sqlite/src/lib.rs` 中 legacy fence 铸造路径，包括 `canonical_forget_fences` 和本地 sequence 铸造。
- issue `#2018`。
- `scripts/ci/baselines/**`。
- `main-required-contexts.json`。
- `08-bmcp-protocol/schemas/**`。

不得通过修改契约文档、放宽 gate、调整 CI baseline 或改变 Owner 裁决来制造 checkpoint PASS。

## 4. 初始 checkpoint 登记事实

登记文件：

`crates/memory-storage-sqlite/tests/sc_checkpoint_registry.rs`

登记范围：SC-04..SC-18，共 15 条；TAB-G1..G5，共 5 条；FTS5 gate，共 3 条。

初始六条待处理 checkpoint 均为 `Unimplemented`，其余 checkpoint 状态及登记顺序保持原样。

### SC-06

Disposition: `Unimplemented`

Missing:

- `torn-write quarantine API`
- `crash-during-restore-activation API`
- `concurrent Fence validation and publication linearization evidence`

### SC-07

Disposition: `Unimplemented`

Missing:

- `CommitReceipt state field`
- `representable ABORTED outcome`
- `representable UNKNOWN outcome`

### SC-10

Disposition: `Unimplemented`

Missing:

- `replica apply-position API`
- `replica current-Fence validation before serving`
- `multi-replica ordering and convergence evidence`

### SC-16

Disposition: `Unimplemented`

Missing:

- `memory-context Applied state`
- `API preventing storage receipts from promoting G delivery state`

### SC-17

Disposition: `Unimplemented`

Missing:

- `GID/COC coordinator`
- `cross-store durable prepare and terminal records`
- `single terminal-decision authority`

### SC-18

Disposition: `Unimplemented`

Missing:

- `backup API`
- `replica rollback and failover API`
- `declared and repeatable RPO/RTO profile`

## 5. 实现范围约束

本 PR 只允许完成一条 checkpoint。

被选择的 checkpoint 必须同时满足：

- 实现范围与该 checkpoint 的接口责任一致。
- 有实际运行的测试，而不是只有源码声明或登记变更。
- 至少包含一个失败关闭负例。
- 负例必须能够通过明确的 mutation 操作真实触发失败。
- registry 的 evidence 必须指向实际存在、且被 `test_sources()` 覆盖的测试函数。
- 不得把单测通过解释成契约中要求的外部证据已经闭合。

其余五条只能登记为 `Planned`：

- 保留原 missing 文案。
- evidence 保持空数组。
- 不得把已有适配层 API 直接等同于 checkpoint PASS。

不得新增 crate 依赖，不得使用 `todo!()`。

## 6. 六条 checkpoint 验收判据

以下判据是实现任务的接口验收条件，不代表单测通过即可关闭契约中的外部证据要求。

1. **SC-06 — ADAPTER**

   注入 torn-write、损坏记录及 restore activation crash-cut，任何不完整状态均不得对外可见；无法证明安全时必须 fail closed。

2. **SC-07 — TRAIT**

   `CommitReceipt` 必须表达 COMMITTED、ABORTED、UNKNOWN；旧 JSON 重放必须保守解释为 UNKNOWN，不得凭缺失字段推断 COMMITTED。

3. **SC-10 — ADAPTER**

   每条 authoritative read 路径必须证明 read-your-writes、提交后可见性及 replica applied-position/current-Fence 校验，否则拒绝 serving。

4. **SC-16 — TRAIT**

   Storage receipt 不得改变 G 的 Delivered、Accepted、Applied 状态；测试必须证明 receipt 无法晋升 G Applied。

5. **SC-17 — ADAPTER**

   跨 store participant 必须具备稳定 GID 身份、持久 prepare/terminal 记录及唯一 terminal-decision authority；冲突决策必须拒绝。

6. **SC-18 — ADAPTER**

   backup、rollback、failover、recovery 必须满足声明的 RPO/RTO，并以可重复恢复证据验收。

## 7. SC-07 实现要求

选择 SC-07 时，必须实现以下行为：

### 7.1 Receipt 状态

新增：

`pub enum CommitReceiptState { Committed, Aborted, Unknown }`

要求：

- 枚举实现 serde 序列化和反序列化。
- `Unknown` 是默认值。
- `CommitReceipt` 增加 `#[serde(default)] pub state: CommitReceiptState`。
- 新的成功提交和发布 receipt 必须明确写入 `Committed`。
- 所有 workspace 内的 `CommitReceipt` 字面量必须同步更新。

### 7.2 旧数据兼容

SQLite adapter 通过 JSON 保存 idempotency receipt。

旧 JSON 不包含 `state` 字段，因此反序列化必须得到 `Unknown`。

不得使用 `Committed` 作为 serde 默认值。

旧 receipt 再序列化、再次反序列化，必须继续保持 `Unknown`，禁止 read-modify-write 静默晋升。

### 7.3 必须执行的负例

测试必须同时验证：

1. 真正的 `commit_version` 成功路径返回 `Committed`。
2. 缺少 `state` 的旧 JSON 得到 `Unknown`。
3. 旧 receipt 的 state 不等于 `Committed`。
4. 旧 receipt 再序列化、再反序列化仍为 `Unknown`。
5. `Aborted`、`Committed`、`Unknown` 三者互不相等。

负例必须能通过把 `Unknown` 的 `#[default]` 移到 `Committed` 而触发失败。

## 8. Registry 要求

新增 `Disposition::Planned`。

选中 checkpoint：

- disposition 为 `Executed`。
- evidence 必须填写实际测试函数名。
- missing 必须为空。

其余五条：

- disposition 为 `Planned`。
- evidence 必须为空。
- missing 原文保留。

`every_unimplemented_entry_names_the_missing_capability` 必须显式处理 `Planned` 分支。

`every_executed_entry_names_a_test_that_exists` 必须继续验证 Executed evidence 的实际存在性。

FTS5 blockers 只排除 Executed 条目。Planned 与 Unimplemented 一样计入 blockers。

## 9. 最终交付要求

提交前必须确认：

- 只完成一条 checkpoint。
- 五条剩余 checkpoint 保持 Planned。
- legacy fence 铸造路径未修改。
- Owner 裁决和所有硬禁区未被触碰。
- FTS5 仍然是 TO_VALIDATE。
- 测试包含真实失败关闭负例。
- mutation 证明已执行，并恢复原始正确实现。
- workspace fmt、clippy 和相关测试全部通过。

不得宣称本 PR 关闭了契约中需要外部证据的 checkpoint。

