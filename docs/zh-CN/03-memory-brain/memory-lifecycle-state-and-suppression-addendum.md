---
document_metadata:
  domain: memory-brain
  role: design-specification
  steward: "Architecture Governance（候选生命周期增补契约；待 Owner D/B/I 裁决；不声称运行时实现）"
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
        - "Issue #3377 (SR16-05)；对齐 PR #3209 (COG-20261209-02)；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选零碰撞架构增补；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "记忆生命周期状态与离线抑制栅栏增补的信息性候选记录"
    canonical_scope_id: "memory-brain/memory-lifecycle-state-and-suppression-addendum"
    canonical_scope_keywords:
      - "memory-lifecycle"
      - "rejected-terminal-state"
      - "consolidated-persisted-stage"
      - "offline-suppression-barrier"
      - "forget-fence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "03-memory-brain/memory-lifecycle-state-and-suppression-addendum.md"
---

# 记忆生命周期状态与离线抑制栅栏增补契约（SR16-05）

- 源规范：[03-memory-brain/memory-lifecycle-state-and-suppression-addendum.md](../../../03-memory-brain/memory-lifecycle-state-and-suppression-addendum.md)
- 源版本: 39196de2b43452d3474e306aa17a16b6e6c86a9b

**状态：** Draft / Candidate（Issue `#3377` 零碰撞独立增补；`03-memory-brain/memory-lifecycle-manager.md` 中的交叉引用后置于在途 PR `#3361` 与 `#3371` 合入）。  
**责任人：** Owner D（Memory Brain 与权威生命周期执行），与 Owner B（`02-domain-model/lifecycle-model.md`，PR `#3209` / `COG-20261209-02`）及 Owner I（遗忘授权、密钥吊销与合规策略）保持严格跨层一致。  
**关联既有不变量：** `I-01`、`I-05`、`I-16`、`I-20`、`I-23`、`I-24`（零新增顶层不变量；不新增 `I-25`）。

## 1. 目的、范围与跨层对齐

本独立增补规范在不触碰任何在途 PR 锁定文件的前提下，闭合 `03-memory-brain/memory-lifecycle-manager.md`（L53、L115、L167、L177–L178）中的 `OPEN` 执行缺口：

1. **`MLM-ADD-01`（`Rejected` 终态执行语义）：** 使 Memory Lifecycle Manager 与 Owner B 的 `02-domain-model/lifecycle-model.md`（`PR #3209` / `COG-20261209-02`）保持 100% 跨层一致，将 `Rejected` 冻结为独立生命周期终态，而非折叠为 `Candidate` 子属性或 `Archived`。
2. **`MLM-ADD-02`（`Consolidated` 持久化阶段崩溃恢复语义）：** 将 `Consolidated` 冻结为可持久化、可崩溃恢复、非终态且对默认 Runtime 读不可见的阶段，并强制实施 Fail-Closed 恢复完整性校验。
3. **`MLM-ADD-03`（离线/断连抑制栅栏）：** 闭合 L167 `OPEN`，为离线适配器、缓存与副本定义在线有界抑制确认、持久化 `SUPPRESSION_PENDING` 状态，以及重连强制 Fail-Closed `QUARANTINED` 围栏。

本文件为纯架构规范文档，不声称任何 Rust、SQL 或运行时实现，且不引入 `I-01..I-24` 之外的任何顶层不变量。

## 2. 权威生命周期词汇表对齐

严格对齐 `02-domain-model/lifecycle-model.md`（`PR #3209` / `COG-20261209-02`），Memory Lifecycle Manager 必须（MUST）强制执行精确的七态记忆生命周期词汇表：

`Candidate`、`Consolidated`、`Active`、`Superseded`、`Archived`、`Rejected`、`Forgotten`。

`Forgetting` 严禁（MUST NOT）作为记忆生命周期状态存储；它仅属于 `ForgetOperation` 的瞬态阶段。

| 源状态 | 目标状态 | 是否允许 | 必需守卫 / 语义 |
| :--- | :--- | :---: | :--- |
| `Candidate` | `Consolidated` | 允许 | 结构校验、溯源/作用域检查、重复/冲突评估，以及持久化 `consolidation_epoch` + `consolidation_checkpoint_ref` 提交（`MLM-ADD-02`）。 |
| `Candidate` | `Rejected` | 允许 | 经授权的校验/策略拒绝；独立可擦除拒绝原因载荷 + 不可变非内容审计信封（`MLM-ADD-01`）。 |
| `Candidate` | `Forgotten` | 允许 | 经授权的遗忘工作流与栅栏安装。 |
| `Consolidated` | `Active` | 允许 | 显式生命周期策略批准、授权、已验证崩溃恢复完整性且无阻断性治理栅栏（`MLM-ADD-02`）。 |
| `Consolidated` | `Candidate` | 允许 | 显式返工原因、操作者/策略引用，以及关联已持久化 `Consolidated` 版本的持久化 `LifecycleEvent`（`MLM-ADD-02`）。 |
| `Consolidated` | `Archived` / `Forgotten` | 允许 | 保留/策略归档或经授权遗忘。 |
| `Active` | `Superseded` / `Archived` / `Forgotten` | 允许 | 后继引用、保留策略或经授权遗忘。 |
| `Superseded` | `Archived` / `Forgotten` | 允许 | 保留策略或经授权遗忘。 |
| `Archived` | `Active` / `Forgotten` | 允许 | 显式恢复并重验（追加新 Revision/溯源，严禁静默复活）或经授权遗忘。 |
| `Rejected` | `Forgotten` | **允许（唯一出边）** | 经授权遗忘；MAY/MUST 擦除或脱敏独立存储的拒绝原因载荷，同时保持不可变非内容审计信封不变（`MLM-ADD-01`）。 |
| `Rejected` | `Candidate` / `Consolidated` / `Active` / `Superseded` / `Archived` | **禁止（Forbidden）** | MUST 返回 `INVALID_TRANSITION` / `ALREADY_REJECTED` 拒绝（`MLM-ADD-01`）。 |
| `Forgotten` | 任意状态 | **禁止（终态）** | MUST 返回 `ALREADY_FORGOTTEN` 拒绝；重新引入须创建全新 `MemoryId` 与新溯源。 |

## 3. `MLM-ADD-01`：`Rejected` 终态执行契约

### 3.1 终态边界与反复活规则
1. `Candidate -> Rejected` 必须（MUST）作为原子权威生命周期转移提交。
2. 记忆一旦进入 `Rejected`，其**唯一合法出边**为经授权遗忘触发的 `Rejected -> Forgotten`。任何试图执行 `Rejected -> Candidate`、`Consolidated`、`Active`、`Superseded` 或 `Archived` 的请求均必须（MUST）Fail-Closed 拒绝并返回 `INVALID_TRANSITION`（重复拒绝返回 `ALREADY_REJECTED`）。
3. `Rejected` 记忆必须（MUST）被排除在默认 Runtime 检索、激活与上下文装配读路径之外；仅显式授权的审计或治理审查路径可以（MAY）检查其非内容审计元数据。
4. 重新提交此前被拒绝的内容时，必须（MUST）分配全新 `CandidateId`（及新 `MemoryId`）并绑定新溯源。Memory Lifecycle Manager 严禁（MUST NOT）复用原 `CandidateId` 或静默重新激活 `Rejected` 记录。

### 3.2 审计信封与拒绝原因载荷严格隔离
为同时满足可审计性（`I-05`）与受控擦除（`I-20`），Memory Lifecycle Manager 在执行 `Candidate -> Rejected` 时必须（MUST）在物理与逻辑上严格分离两条记录：

- **不可变非内容审计信封（`RejectedAuditEnvelope`）：**
  - 必填字段：`transition_event_id`、`memory_id`、`candidate_id`、`prior_state = Candidate`、`new_state = Rejected`、`committed_at`、`canonical_sequence`、`actor_ref`、`policy_ref`、`policy_version`、`rejection_reason_code`（有界非内容枚举），以及可选的 `reason_payload_ref`（仅不透明引用）。
  - 不可变规则：严格只追加。经授权遗忘（`Rejected -> Forgotten`）严禁（MUST NOT）修改、覆写或擦除 `RejectedAuditEnvelope`。
- **独立存储的可擦除拒绝原因载荷（`RejectionReasonPayloadRecord`）：**
  - 存储于不可变 `RejectedAuditEnvelope`、`LifecycleEvent` 与 `MemoryVersion` 之外，仅通过 `reason_payload_ref` 寻址。
  - 自由文本诊断、被拒候选摘录或敏感策略说明必须（MUST）专门路由至 `RejectionReasonPayloadRecord`，严禁（MUST NOT）拷贝进 `RejectedAuditEnvelope`、`LifecycleEvent` 或 `MemoryVersion`。
  - 执行 `Rejected -> Forgotten` 时，经授权的遗忘策略必须（MUST）脱敏或加密擦除 `RejectionReasonPayloadRecord`，同时保持 `RejectedAuditEnvelope` 完好且可核验。

## 4. `MLM-ADD-02`：`Consolidated` 持久化阶段崩溃恢复契约

### 4.1 持久化与单调检查点绑定
`Consolidated` 冻结为**持久化阶段（Persisted Stage）**（非瞬态内存缓冲，亦非终态）。每次 `Candidate -> Consolidated` 提交必须（MUST）在单次原子权威提交中持久化：
- `consolidation_epoch`：绑定至权威写者的严格单调递增整型纪元；
- `consolidation_checkpoint_ref`：指向已提交结构化巩固评估、重复/冲突判定与溯源绑定的持久化摘要/指针；
- 不可变 `MemoryVersion` 快照与只追加 `LifecycleEvent`。

### 4.2 默认 Runtime 不可见与合法出边
1. 处于 `Consolidated` 的记忆必须（MUST）对默认 Runtime 检索与激活投影保持不可见。
2. 仅显式策略授权的审查、编译器返工或生命周期激活路径可以（MAY）读取 `Consolidated` 记录。
3. 晋升 `Consolidated -> Active` 必须（MUST）同时满足：(a) 显式生命周期策略批准与授权，(b) 无未解除的阻断性治理或遗忘栅栏，(c) `consolidation_epoch`、`consolidation_checkpoint_ref`、版本快照与溯源绑定的崩溃恢复完整性校验通过。仅凭置信度或相关性分数严禁（MUST NOT）触发 `Consolidated -> Active`。
4. 回退 `Consolidated -> Candidate` 返工必须（MUST）提供显式返工原因、`actor_ref`/`policy_ref` 以及关联已持久化 `Consolidated` 版本的持久化 `LifecycleEvent`。

### 4.3 Fail-Closed 崩溃恢复
在启动或分区恢复期间，Memory Lifecycle Manager 必须（MUST）逐条核验持久化 `Consolidated` 记录的 `consolidation_epoch`、`consolidation_checkpoint_ref` 与权威 `MemoryVersion` 摘要一致性。若任一绑定缺失、损坏、乱序或不可核验，系统必须（MUST）Fail-Closed（`FAIL_CLOSED`）：
- 拒绝默认 Runtime 可见性；
- 阻断 `Consolidated -> Active` 晋升并返回结构化错误 `RECOVERY_INTEGRITY_FAILED`；
- 保留可审计恢复失败记录以待运维或策略处置，严禁静默丢弃或自动晋升。

## 5. `MLM-ADD-03`：离线与断连抑制栅栏契约

### 5.1 在线有界 ACK 与 `SUPPRESSION_PENDING`
1. 当经授权的遗忘操作在 `required_epoch` 安装抑制栅栏时，Memory Lifecycle Manager 必须（MUST）先持久化提交权威栅栏，并在有界确认窗口 `suppression_ack_timeout_ms`（`TO_VALIDATE`）内向所有已注册在线目标（Runtime 投影、Context 缓存、Adapter 与副本）传播抑制通知。
2. 若任一可达或不可达目标未能在 `suppression_ack_timeout_ms` 内返回经核验的抑制确认，Memory Lifecycle Manager 必须（MUST）持久化记录 `SUPPRESSION_PENDING(forget_operation_id, target_ref, required_epoch, deadline_exceeded_at)`，严禁（MUST NOT）伪造完成确认。
3. `CanonicalSuppressionComplete` 必须（MUST）仅代表 Owner D 的闭合生产者栅栏与权威域抑制证明；在仍有范围内目标处于 `SUPPRESSION_PENDING` 且无 Owner I 显式批准的残留例外时，严禁（MUST NOT）宣称全局遗忘策略完成或物理擦除完成。

### 5.2 离线重连强制 `QUARANTINED` 围栏
对于在遗忘操作期间断连的任何离线副本、端侧节点、Adapter 或本地缓存：
1. **强制进入 `QUARANTINED`：** 启动或重新连网时，若节点 `local_applied_epoch < required_epoch`（或无法向权威栅栏源加密核验当前性），该节点必须（MUST）立即进入 `QUARANTINED` 围栏态。
2. **Fail-Closed 拒绝读请求：** 处于 `QUARANTINED` 期间，节点必须（MUST）拒绝所有 Runtime 检索、激活、上下文服务与推测性预激活读请求，并返回无信息泄漏的不可用/隔离状态（对被遗忘目标 ID 零存在性预言机暴露）。
3. **退出 `QUARANTINED` 的唯一合法路径：**
   - **已验证栅栏追平：** 确定性应用全部抑制/遗忘栅栏直至 `local_applied_epoch >= required_epoch`，校验本地投影/缓存失效完整性并记录持久化追平确认；或
   - **策略授权清空 / 密钥吊销：** 按 Owner I 策略（`I-20`）执行本地缓存清空与加密密钥吊销，随后基于栅栏后快照执行全量洁净重建。
4. 断连节点严禁（MUST NOT）仅凭墙钟 TTL 过期绕过 `required_epoch` 校验，除非 Owner I 显式启用离线过期/密钥吊销策略并从密码学上保证密文不可读。

## 6. 可证伪纯架构验收门禁

| 门禁 / 向量 ID | 验证判据 | 预期结果 |
| :--- | :--- | :--- |
| **`MLM-DF-G01`** | `MLM-ADD-01`/`MLM-ADD-02` 与 `02-domain-model/lifecycle-model.md`（`PR #3209` / `COG-20261209-02`）跨层一致性。 | 七态词汇表、`Rejected` 唯一出边（`Rejected -> Forgotten`）与 `Consolidated` 持久化阶段语义 100% 一致，零跨层矛盾。 |
| **`MLM-DF-G03`** | 零碰撞与治理合规。 | 零触碰 `#3361`/`#3371`/`#3242` 锁定文件；EN/ZH 双语 1:1 等价；零 Rust/CI 改动；零新增 `I-25`。 |
| **`MLM-V01`** | 使用原 `CandidateId` 尝试执行 `Rejected -> Candidate` 或 `Rejected -> Active`。 | Fail-Closed 拒绝，返回 `INVALID_TRANSITION` / `ALREADY_REJECTED`。 |
| **`MLM-V02`** | 对带有 `RejectionReasonPayloadRecord` 的记忆执行授权 `Rejected -> Forgotten`。 | `RejectionReasonPayloadRecord` 被脱敏/擦除；`RejectedAuditEnvelope` 逐字节不变且可核验。 |
| **`MLM-V03`** | 分配全新 `CandidateId` 与新溯源重新提交此前被拒内容。 | 作为全新 `Candidate` 受理，不修改亦不复活原 `Rejected` 记录。 |
| **`MLM-V04`** | 对处于 `Consolidated` 阶段的记忆执行默认 Runtime 检索查询。 | 100% 排除在默认 Runtime 读结果之外。 |
| **`MLM-V05`** | 重启恢复时检测到 `Consolidated` 记忆的 `consolidation_checkpoint_ref` 损坏或缺失 `consolidation_epoch`。 | Fail-Closed（`FAIL_CLOSED`）：拒绝默认读、阻断 `Consolidated -> Active` 并输出 `RECOVERY_INTEGRITY_FAILED`。 |
| **`MLM-V06`** | 在线遗忘传播中某一已注册目标超过 `suppression_ack_timeout_ms` 未响应。 | 记录 `SUPPRESSION_PENDING(required_epoch)`；MUST NOT 宣称全局遗忘完成。 |
| **`MLM-V07`** | 离线副本在 `local_applied_epoch < required_epoch` 时重连并收到 Runtime 读请求。 | 立即进入 `QUARANTINED`；Fail-Closed 拒绝读请求，直至追平 `>= required_epoch` 或完成策略清空。 |
| **`MLM-V08`** | 离线节点断连后重启且无法连接权威栅栏源。 | 保持 `QUARANTINED` Fail-Closed；严禁将未校验本地旧缓存当作最新状态提供服务。 |
