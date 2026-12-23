---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "3da70efdfbdab7576d68edf1901e6df20b142b956b2211777f65b75ac0bf6998"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-110/restore-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "语言镜像已按 Issue #2877 收敛：移除已过期的 DEREFERENCED 缺失声明，改为指向根目录 Canonical 规范源及 PR 基线 Blob，并补齐与英文镜像一致的 Authority boundary 边界说明。历史审批记录保留为 Not-Applicable-To-Current-Version / Pending-Reapproval；独立语义审查与 CI 仍待完成。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "Compiler State Machine and D Producer Admission Interface"
    canonical_scope_id: "memory-compiler/compiler-state-producer-admission"
    canonical_scope_keywords:
      - "compiler-state-producer-admission"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-state-and-producer-admission.md"
    en: "docs/en/04-memory-compiler/compiler-state-and-producer-admission.md"
    zh-CN: null
---
# Compiler 状态机与 D Producer Admission 接口

- 文档 ID：E-PRODUCER-ADMISSION-001
- 版本：1.0
- 规范根源文件：[`04-memory-compiler/compiler-state-and-producer-admission.md`](../../../04-memory-compiler/compiler-state-and-producer-admission.md)（`release/2026-12-08` 观测快照 `d53fea4e74cbb71e5f9f8bbebf2ad49b4c3cf742` 根 Blob：`fd85dab5c5aa9a0d3ce6d55b2a60329d91d7643e`；本文为 Non-Canonical 简体中文镜像；历史源分支 `session-e-memory-compiler-2026-11-16` 历史 Blob `e59f517fff161ab882aa0ddc4a5bda513964ae1a` 仅作溯源参考）。
- 对应英文：[Compiler State Machine and D Producer Admission Interface](../../en/04-memory-compiler/compiler-state-and-producer-admission.md)
- **状态：** CANDIDATE E 生命周期/适配器契约；D 语义操作契约与线性化已 DECIDED；可调用传输/API 绑定与 Storage 原子实现仍为 OPEN。
- **Owner：** Session E — Memory Compiler。
- **权威边界：** E 拥有编译器内部 work/attempt/stage 状态。D 拥有 Producer Registration 账本、Forget Barrier 与规范发布门禁语义。I 拥有授权/PermissionEpoch 与全局 Forget 策略。H 拥有经认证的传输绑定。Storage 仅在明确达成一致时拥有物理事务/可见性实现。Owner C 在可见性/恢复决策表中的参与状态已在 Issue #2914 中记录为待决；本文不断言任何 C 侧接受结论。

## 1. 身份层级

| Identity | 稳定性 | 含义 |
|---|---|---|
| EventRef | 不可变 | 一个已接收来源 Event |
| AcceptedReceiptId | 不可变 | E 对可靠 Ingress 的证据 |
| CompileIntentId | Retry 期间稳定 | 逻辑 Compilation Intent |
| ProducerWorkItemId | 同一逻辑 Work 的 Retry 期间稳定 | D 可见的 Producer Registration/Barrier 身份 |
| DerivationRunId | 每个 Run 一个；Recompile 时新建 | 特定 Compiler/Model/Schema 执行血缘 |
| AttemptId | 每次 Attempt 新建 | Retry/Worker 执行尝试 |
| LeaseId | 每次 Lease 新建 | 有时限的 Worker 所有权 |
| DerivedArtifactRef/version | 每个输出版本不可变 | 私有 Staged Derivative 身份 |
| DependencyRegistrationId | 稳定幂等 Key | D Dependency Registration 协调身份 |
| PublicationOperationId | 稳定幂等 Key | Final Gate/Visibility 协调身份 |

ID 必须不透明并持久分配。不得信任 Payload 提供的 ID 作为权威。从终态父工作项触发的 Recompile 创建新的 DerivationRunId 并重新检查授权/Fence，且必须签发不同子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘、保持终态父工作项不可变（已关闭 `OPEN-D-RECOMPILE-01` / `OPEN-RECOMPILE-01`，`#4459`；区别于非终态 Retry/Replay 复用原 `ProducerWorkItemId`）。无论哪种方式，都不得绕过原始 Source Lineage 或 Barrier。

Owner C 对可见性/恢复决策表的参与仍记录为 Issue #2914 中的待决事项；本文不声称 C 已接受。

## 2. 唯一规范编译与发布状态机

本文将下表所列的 D 侧标签映射到 §2。`03-memory-brain/forget-fence-operation-and-publication-gate.md` 仍是 D 语义的权威来源。如果本文映射与该文档不一致，应以 D 文档为准，直至 D Owner 另行记录。本文不暗示 D Owner 已确认该映射。本文映射的 Phase 3.6 和 Phase 3.6.2 标签仅为兼容标签，不定义独立的转换体系。`Prepare-Hidden` 是跨权威的**架构目标**，不代表仓库或已部署系统已经实现该能力。

```text
RECEIVED -> VALIDATING -> ACCEPTED -> D_REGISTRATION_PENDING -> REGISTERED
  -> QUEUED -> LEASED -> RUNNING -> STAGED_PRIVATE
  -> DEPENDENCY_REGISTRATION_PENDING -> DEPENDENCIES_COMPLETE
  -> PREPARE_HIDDEN -> DECISION_PENDING
  -> COMMIT_DECIDED -> OWNER_COMMIT_PENDING -> PUBLISHED -> TERMINAL
```

唯一允许的替代/恢复转换如下：

- `VALIDATING -> REJECTED`：拒绝项没有 Accepted Receipt，不得进入普通执行。`REJECTED` 不存在任何发布路径，只有在 D 记录拒绝处置后才到达 `TERMINAL`。
- 当 ACK、权威查询或参与者结果不可用时，`D_REGISTRATION_PENDING / DEPENDENCY_REGISTRATION_PENDING / DEPENDENCIES_COMPLETE / PREPARE_HIDDEN / DECISION_PENDING / OWNER_COMMIT_PENDING -> UNKNOWN_RECONCILIATION`。必须沿用同一 Operation ID/Digest；保持私有，绝不能根据超时、行缺失、进程退出或陈旧副本推断提交或中止。丢失的准入或依赖 ACK 仍按稳定身份查询其所属权威；若该查询不可达或超时，必须进入并保持 `UNKNOWN_RECONCILIATION`，同时 Fail-closed。
- 必须按未决操作的**权威归属**解析 `UNKNOWN_RECONCILIATION`，不得把所有 UNKNOWN 一律导向 Coordinator 决议。对于 Storage Participant / Coordinator 决议类未决操作，按同一 Operation ID、Digest、Participant 集合和 Owner Boundary 回读持久化 Coordinator 决议：COMMIT -> 幂等前滚提交完全相同的已 Prepare 参与者，并验证 Visibility / PublicationReceipt 证据；ABORT -> 回滚并清理 Prepare-Hidden 暂存产物。对于 Owner D Registration / Dependency Registration 未决操作，使用稳定幂等键查询 Owner D 权威登记目录：已注册 -> 绑定权威回执并推进至 `REGISTERED` / `DEPENDENCIES_COMPLETE`；权威确认未注册 -> 安全终止准入，并回滚/清理未绑定暂存产物，不得用 Coordinator 决议替代 Owner D 权威。对于 Owner I Authorization 未决操作，使用请求凭证查询 Owner I 权威策略/决策记录：已批准且未撤销 -> 在绑定的 PermissionEpoch 下继续；拒绝、撤销或权威确认不存在 -> Fail-closed 抑制/终止，并回滚/清理私有产物。若相应权威查询本身不可达或超时，必须保持 `UNKNOWN_RECONCILIATION`、私有和 Fail-closed；不得提升可见性或伪造终态。
- 存在持久协调器决议时，`DECISION_PENDING -> COMMIT_DECIDED` 或 `DECISION_PENDING -> ABORT_DECIDED`；持久中止不要求先经过 `UNKNOWN_RECONCILIATION`。
- 只有幂等完成所有必要参与者，并重新读取匹配的持久化 Visibility Pointer 与 PublicationReceipt 后，`COMMIT_DECIDED -> OWNER_COMMIT_PENDING -> PUBLISHED` 才合法。协调器的 `COMMIT_WON` 本身不代表已发布。
- 只有所有已 Prepare 参与者均已持久回滚，且不存在任何后续发布/重放路径后，`ABORT_DECIDED -> SUPPRESSED_QUARANTINED -> TERMINAL` 才合法。仅仅没有提交决议或发生超时不能证明中止；必须取得权威的中止/未准入结果。
- `RUNNING / STAGED_PRIVATE / DEPENDENCY_REGISTRATION_PENDING -> RETRY_QUEUED`：保留 WorkItemId 和血缘，分配新的 AttemptId/LeaseId，并在读取源或执行前重新验证当前 D Fence 与 I 授权。
- `RETRY_QUEUED -> DLQ_PARKED` 在仍可能重放或发布时属于非终态；仅重试预算耗尽或 DLQ 停泊绝不自动转为 `TERMINAL`。`LEASE_EXPIRED` 是 Attempt/Lease 条件，不是 Work 终态。
- Lease 过期时允许 `LEASED -> RETRY_QUEUED`；保留相同 WorkItemId 和血缘，分配新的 AttemptId/LeaseId，并在读取源或执行前重新验证当前 D Fence 与 I 授权。
- 只有经过授权的重放才允许 `DLQ_PARKED -> RETRY_QUEUED`；保留相同 WorkItemId 和血缘，分配新的 AttemptId/LeaseId，并在 Dispatch 前重新验证当前 D Fence 与 I 授权。
- `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`（**受活跃 `ForgetFence` 覆盖时的自动收敛路径，Issue #3094**）：只要活跃 `ForgetFence` 覆盖某 `DLQ_PARKED` 工作项的源血缘，E 绝不得等待人工重放 DLQ；经受权栅栏血缘抑制校验后，E 撤销全部 DLQ/outbox 重放路径并隔离暂存数据，先转为 `DLQ_PARKED -> SUPPRESSED_QUARANTINED`，提交 `CompleteProducerWork`，并在取得 D 的不可变 `ProducerWorkTerminalReceipt` 后进入 `TERMINAL`（若栅栏、授权或回滚校验不可用，则 Fail-Closed 保持 `UNKNOWN_RECONCILIATION` / `DLQ_PARKED`），避免 `BARRIER_OPEN` 永久死锁。
- Fence/Permission 拒绝或已接受的中止可使私有 Work 转为 `SUPPRESSED_QUARANTINED`；只有持久化证明未来不可能发布且 D 接受后才能终结。
- `QUEUED / LEASED / RUNNING / STAGED_PRIVATE / DEPENDENCIES_COMPLETE -> SUPPRESSED_QUARANTINED` 覆盖取消、策略抑制与永久拒绝处置（例如 `CANCELLED_NO_OUTPUT`）。只有在取得“未来不可能再发布”的持久证明并获得 D 接受后才到达 `TERMINAL`；本状态机不另设 Cancelled 状态。

| 规范状态 | 必需证据/可见性规则 | 提交准入/后继状态条件 |
|---|---|---|
| `REJECTED` | 无 Accepted Receipt 且无发布路径；拒绝原因已持久化 | D 记录拒绝处置后进入 `TERMINAL` |
| `STAGED_PRIVATE` | 不可变暂存字节保持私有且不可查询 | 完整登记直接/传递依赖及 D 回执 |
| `DEPENDENCIES_COMPLETE` | 完整血缘/依赖集已持久登记 | 验证当前 D Fence、I PermissionEpoch/授权、WorkItem/Attempt/Lease 及不可变 Digest |
| `PREPARE_HIDDEN` | 所有已 Prepare 参与者均保持隐藏；任何 Reader、Index、Cache、Snapshot 或 Delivery 均不得暴露 | Phase 1 限定单一 I Policy Domain（单一 I 策略域 JF-10 v2 架构级已接受边界，JF-10 P0 实现与一致性仍 OPEN）；在请求终态决议前持久化同一 Operation ID/Digest 与参与者身份 |
| `DECISION_PENDING` | 所有受影响数据保持隐藏；必要时阻塞冲突操作 | 仅由经过认证的权威持久 Coordinator 决议解除决议待定状态 |
| `UNKNOWN_RECONCILIATION` | 所有受影响数据保持隐藏；必要时阻塞冲突操作 | 按未决操作的权威归属解析：Storage Participant / 决议类查询 Coordinator 持久决议；丢失的 Owner D Registration / Dependency Registration ACK 按稳定幂等键查询 Owner D 权威登记目录；Owner I Authorization 未决按请求凭证查询 Owner I 权威策略/决策记录。权威查询不可达或超时则继续保持 `UNKNOWN_RECONCILIATION` 并 Fail-closed。 |
| `COMMIT_DECIDED` | 已记录持久提交决议，但数据仍隐藏 | 前滚提交完全相同的已 Prepare 参与者，不得创建替代 ID |
| `ABORT_DECIDED` | 已记录持久中止决议；数据仍隐藏 | 回滚完全相同的已 Prepare 参与者，并证明不可见 |
| `OWNER_COMMIT_PENDING` | 部分参与者工作可能已完成，但操作仍不可见 | 完成并重新读取所有必要参与者提交及准确 PublicationReceipt |
| `PUBLISHED` | 所有必要提交均已持久化；Visibility Pointer 与匹配的 PublicationReceipt 已重新读取 | 只有在所有 Attempt 与重放路径完成协调后，D 才接受终态证据 |
| `SUPPRESSED_QUARANTINED` | 禁止普通读取/发布；暂存数据已隔离 | 持久证明不可能再发布，然后由 D 接受终态 |
| `TERMINAL` | D 已接受持久化最终处置 | 不允许进一步转换或发布 |

**Prepare-Hidden 崩溃/恢复决策表（四个必需场景）：**

| 场景 | 解决前的可见性 | 确定性恢复动作 | Fail-closed 条件 |
|---|---|---|---|
| 1. 已 Prepare；尚无提交决议 | 所有参与者继续隐藏 | 超时触发确定性对账/清理流程，但数据继续隐藏。只有取得权威 ABORT 或权威的“从未准入”证明后才能回滚并释放已 Prepare 参与者；否则保留 UNKNOWN 状态，并使用原 ID/Digest 继续对账 | 超时、无响应或本地行缺失均不证明中止；绝不暴露 |
| 2. 隐藏态数据尚未发布 | 任何 Reader 均不可观察已 Prepare 数据 | 持久决议为 COMMIT 时，幂等完成相同参与者提交并重新读取 PublicationReceipt；为 ABORT 时，回滚并隔离 | 决议未知/不可用或参与者结果不完整时，数据继续隐藏 |
| 3. 一方参与者成功、另一方尚未确认 | 任何参与者均不得独立暴露数据 | 先解析唯一协调器决议；COMMIT 时统一前滚所有原参与者，ABORT 时统一回滚所有参与者 | 部分成功、结果冲突或参与者未决均保持隐藏；禁止半可见状态 |
| 4. 双方/所属权威结果均未知 | 隔离该操作；拒绝受影响的读取与发布 | 使用原操作身份、Digest、幂等键或请求凭证，查询拥有该未决操作的权威：Storage Participant / 决议查询 Coordinator；Registration / Dependency Registration 查询 Owner D；Authorization 查询 Owner I。仅执行该权威持久结果对应的前滚或回滚/清理动作 | 所属权威不可达时保持 `UNKNOWN_RECONCILIATION`；不得提升可见性、推断结果或伪造终态 |

普通并发读取在进入 `PUBLISHED` 前必须保持**零可见**。后续成功读取不得把 Prepare、本地参与者成功、Outbox 事件或 `COMMIT_WON` 当作已发布。

Phase 1 限定单一 I Policy Domain。跨多个 I Policy Domain 的原子性属于 Phase 2 候选，不由本契约暗示已经具备。Phase 3.6.2 Owner Disposition（Owner I）仅对单一 I Policy Domain JF-10 v2 边界给予架构级接受（附约束性澄清），该边界继续适用，但 JF-10 P0 实现与一致性仍为 OPEN；多 I Policy Domain 原子性仍处于阻塞状态（本活跃澄清同时适用于受 DM-14 冻结保护的 `phase-3.6.2-jf10-cross-authority-recovery-protocol.md`、`phase-3.8-e-publication-orchestration-retry-recovery-contract.md` 及其 `.zh-CN.md` 历史归档文件，相关历史归档文件按 DM-14 规则保持原样不修改）。Agent Applied 证据、分区游标顺序及 Forget 防回滚仍由各自契约权威负责，本节不重新定义。

## 3. Admission 与 Barrier 映射

| E 事件/状态 | 规范状态（§2） | D Ledger 必须表达的含义 |
|---|---|---|
| Accepted | `ACCEPTED` | 不意味着 D Admission |
| D_Registration_Pending | `D_REGISTRATION_PENDING` | 请求可能已提交；E 必须按稳定 ProducerWorkItemId/Digest 查询 |
| Registered | `REGISTERED` | D Registration Receipt 已存在；Barrier High-water/Registration Identity 已持久化 |
| Queued / Retry / DeadLettered | `QUEUED` / `RETRY_QUEUED` / `DLQ_PARKED` | 同一个 D Registration 仍然开放；仅 Retry/DLQ 不会从 Barrier 消失。当活跃 `ForgetFence` 覆盖 `DLQ_PARKED` 条目的源血缘时，E 执行受权自动收敛 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` 并提交 `ProducerWorkTerminalReceipt`，无需人工重放 |
| Leased / LeaseExpired | `LEASED` | D 可以关联活动/过期 LeaseId + AttemptId；过期不是终态 |
| Running / Staged | `RUNNING` / `STAGED_PRIVATE` | D Registration 仍然开放；E 进度只是遥测，不代表 Barrier 完成 |
| DependencyRegistered | `DEPENDENCIES_COMPLETE` | D Dependency Inventory 已有所有必需的直接/传递 Edge Receipt |
| Published / CanonicalCommitted | `PUBLISHED` | Durable Gate 和/或 Canonical Commit 证据独立记录；`CanonicalCommitted` 是独立 D 证据，不是生命周期状态 |
| Cancelled / Rejected / Terminal | `SUPPRESSED_QUARANTINED` / `TERMINAL` | E 提交持久化 Terminal Disposition；D 只有在验证证据且确认不可能再发布后才关闭 Barrier Item |

D 的 Forget 契约要求：Fence 的 Producer Registration High-water 之前接纳的每个 Work Item 都必须达到持久化 Terminal Disposition。E 绝不能删除 Registration、隐藏 DLQ Item，或把丢失的 Worker 当成已完成。

## 4. D 所需语义操作（不是 API 名称）

### 4.1 Producer Registration

E 需要一个 D 操作，在 Enqueue/Execution 前持久化登记逻辑 Producer Work。最低请求字段：
- ProducerWorkItemId、Producer Class 和已认证 ProducerIdentity Binding；
- Source EventRef，以及可用时的 Canonical Source Ref/准确 Version；
- Source/Transitive Lineage Digest 或获批的不透明 Dependency Token；
- ScopeRefs 和 Security Domain Binding；
- Operation、Correlation 和 Causation ID；
- Admission CanonicalCommitCursor（D 签发的当前 Authority Position；若尚无 Canonical Commit，则使用 D 明确定义的 Genesis/Empty 值）；
- 已观察 ForgetFenceCursor 和 I PermissionEpoch；
- Request Digest、适用时的初始 AttemptId/LeaseId、Producer Schema/Version。

最低结果：持久化 ProducerRegistrationReceipt、Registration Ledger Sequence/High-water Token，以及 Accepted/Rejected Disposition。按 ProducerWorkItemId + Digest 查询 Receipt 必须幂等。

**OPEN：** D 必须定义在尚无 Canonical MemoryRef 的 EventRef-only Ingress 场景下如何登记。（Retry 与 Recompile 的身份登记规则已在 `OPEN-D-RECOMPILE-01` / `OPEN-RECOMPILE-01`（`#4459`）中关闭：非终态 Retry/Replay 复用原 `ProducerWorkItemId` 并分配新 `AttemptId`，而从终态父工作项重编译必须登记不同子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘。）

### 4.2 Dependency Registration

E 需要 D 操作，在可见之前持久化登记每个 DerivedArtifactRef/Version 及完整来源祖先。最低请求：Artifact Ref/Version、ProducerWorkItemId、DerivationRunId、直接/传递 Source Ref 或 I 批准的不透明 Token、准确 Source Version、ProvenanceRef、ScopeRefs、Lineage Digest、已观察 Fence 和幂等身份。结果为持久化 DerivedRegistrationReceipt 和 Inventory Position。

相同 Key/Digest 的重复 Registration 返回原 Receipt；相同 Key/不同 Digest 冲突。部分 Registration 保持不可见。D 必须定义 Source Reference Class，以及由 D 本身还是 D 指定的 Inventory Service 拥有权威。

### 4.3 最终 Publication Gate

E 需要一个 D 权威 Final Gate，检查最新 ForgetFenceCursor 和 Registration Inventory，并将结果与并发 Fence Installation 串行化。最低请求：PublicationOperationId、Artifact/Version、ProducerWorkItemId、DerivationRunId、AttemptId/LeaseId、全部 Dependency Receipt ID、当前 PermissionEpoch/Authorization Decision Ref、已观察 ForgetFenceCursor、ScopeRefs 和 Request Digest。

结果必须是持久化 PublicationReceipt，并绑定准确 Artifact/Version、Dependency Receipt、Fence Generation、Permission Epoch 和 Visibility Outcome。Storage 在 Gate 成功 Commit 被证明之前不得暴露 Artifact。

**OPEN：** D 必须定义 Gate 自己执行 Visibility Transition，还是签发一次性 Fence Token，由 Storage 在共享 Transaction/CAS 下消费。Token 后跟一个未协调的 Write 不足以保证安全。

## 5. 故障语义

- Admission ACK 丢失：查询相同 Work ID；未知时绝不 Enqueue。
- Worker 崩溃/Lease 过期：D Registration 继续开放；新 Attempt 必须刷新 Permission/Fence。
- Dependency ACK 丢失：查询稳定 Dependency Key；Artifact 保持 Private。
- Dependency 部分写入：幂等恢复；不得部分 Publication。
- Publication ACK 丢失：查明 Commit 前 Artifact 保持 Private。
- Fence 或 PermissionEpoch 推进：陈旧 Lease/Attempt 被拒绝；不能通过刷新 Generation 让同一个陈旧结果合法。
- DLQ：在明确 Terminal ACK 或授权 Replay 前保持 Barrier-open。
- 迟到结果：丢弃/隔离；不得覆盖更新或终态。
- Restore：任何 Staging/Derived Object 可查询之前先应用当前 Fence。

## 6. 可观测性

必须跟踪：EventRef、AcceptedReceiptId、CompileIntentId、ProducerWorkItemId、DerivationRunId、AttemptId、LeaseId、D Registration Receipt/High-water、DependencyRegistrationIds、PublicationOperationId/Receipt、已观察 CanonicalCommitCursor、AggregateRevision Ref、LifecycleEventCursor、ForgetFenceCursor、PermissionEpoch、状态转换、Retry Count、Terminal Disposition、Correlation/Causation ID 和结构化故障类别。绝不记录已遗忘内容或敏感 Locator。

## 7. 一致性用例（NOT RUN）

- D Registration 先于 Queue/Lease；Admission Timeout 阻止执行。
- Fence Install 与 Registration 竞争时，只有一个串行化结果获胜。
- D Barrier 包含 Queue Pending、Leased、Expired、Retry、DLQ 和 Replay。
- Lease Expiry 不得被计为 Terminal。
- Final Gate 前必须完成 Dependency Registration。
- Staging 到 Gate 期间 Fence/Permission 变化必须拒绝 Publication。
- 每个边界的 ACK 丢失都能解析为相同 Receipt。
- Recompile 创建新的 Provenance/Run Identity，不能绕过 Source Fence。
- Terminal/Cancel 后的迟到结果不能发布。
- 崩溃/Restore 后 D/E 状态能够协调。

**本文不声称存在任何运行时接口或实现。**

## Phase 3.5 — Producer Work Lifecycle 与 Admission 细化

**状态：** E 拥有的 Lifecycle 语义为 CANDIDATE；D Operation Schema 和 D/E/Storage 线性化仍为 OPEN。本文不声称已有运行时实现。

### A. Producer Class Registration 与 Work Item Registration

两者是不同概念：
- **ProducerClass：** 标识可产生派生物的 Producer 边界，包括 Compiler Ingress、Extraction/Consolidation、Retry Scheduler、DLQ Replay Worker、Operator Replay/Recompile Worker，以及任何可能触发派生 Work 的 E-owned Outbox Dispatcher。
- **ProducerClassRegistration：** D 拥有的封闭世界 Inventory 声明，绑定稳定 Class ID/Version、Owner Module、认证 ProducerIdentity Class、Source/Derivative Capability、Scope Coverage、Enabled/Disabled State 和 Registration Schema。D 未确认 Class 已登记并 Active 前，E 不得执行可产生派生物的路径。
- **ProducerWorkItem：** 在已登记 Class 下接纳的一个逻辑、持久化 Work 单元。其稳定 ProducerWorkItemId 必须在 Queue Insert、Lease Acquire 或 Execution 之前持久化。
- D 契约将 RegisterProducerWork 用于单个 Work 登记。Class Registration 是否有独立 D Operation，以及准确 Request/Response/Version Transition 仍为 **OPEN-D-CLASS-01**。E 不得自行发明该 API。

### B. E 必须遵循的 Lifecycle/Identity 规则

| Lifecycle 场景 | E 规则 | 对 D Barrier 的影响 |
|---|---|---|
| 初始 Admission | 持久化 CompileIntent + 稳定 ProducerWorkItemId，再获得 D Durable Registration Receipt 后才 Enqueue | D Ledger 在执行前包含该 Work |
| Lease Acquire | 新 LeaseId + AttemptId；绑定 Worker Identity、Expiry、Observed PermissionEpoch 和 ForgetFenceCursor | 原 Work 继续开放；Lease 是证据，不是新 Admission |
| Lease Renew | 保留 LeaseId/AttemptId；重新验证当前授权/Fence 后才续租，并持久化结果 | 续租不能让 Admission 越过 Fence，也不能抹去 Barrier Membership |
| Lease Expiry | 标记 Lease 过期；保留 Work Item 和 Attempt History；接管前协调 Owner/Heartbeat | 过期绝不是 Terminal，不能关闭 Barrier |
| Retry | 相同 ProducerWorkItemId/CompileIntentId；新 AttemptId/LeaseId；重新授权/检查 Fence | 同一 Barrier Member 继续开放 |
| DLQ | 持久化 Parked Record，包含 Reason、Source Lineage 和 Replay Policy；D Registration 仍开放 | 只要可 Replay，DLQ 就不是 Terminal |
| DLQ Replay | 新 AttemptId/LeaseId，相同 ProducerWorkItemId；Dispatch 前按同 ID/Digest 解析 D Registration | Replay 不能逃离原 Barrier |
| Operator Replay | 已认证/授权操作；保留 Source Lineage 和 Work ID；审计 Operator/Reason | 不得有未登记旁路 |
| Recompile | 新 DerivationRunId 和不可变 Output Identity；检查当前 Policy/Fence；链接原 Intent/Run。从终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘（关闭 `OPEN-D-RECOMPILE-01`）；非终态 retry/replay 复用原 `WorkItemId` | 永远不得绕过 Source Ancestry 或先前 Fence |
| Terminal Disposition | 持久化“不再发布”声明，并协调所有 Output/Dependency/Publication Outcome | 只有 D 接受 Terminal Evidence 后才关闭 Barrier Item |

Attempt Identity 不可变且只追加。Retry/Recovery 不复用 AttemptId；Lease Renewal 不创建新逻辑 Work Item。WorkItem Identity 不从 Payload 文本重新计算，也不能删除来隐藏卡住的 Item。

### C. Terminal Disposition 词汇

E 可以向 D 提交以下明确 Terminal Disposition 和 Evidence：
- PUBLISHED_ALL_OUTPUTS：每个 Output 都有 Durable Dependency Receipt 和 PublicationReceipt；没有未核算 Staged Output。
- CANONICAL_COMMITTED：D CanonicalCommitReceipt 已为指定 Canonical Operation 持久解析；不意味着派生 Projection 已发布。
- CANCELLED_NO_OUTPUT：取消已持久化，且没有 Output 已产生或仍可能产生。
- SUPPRESSED_NO_PUBLICATION：Fence/Authorization Denial 已持久化；Staged Output 已隔离/不可见，所有 Publication Attempt 均被禁用。
- REJECTED_PERMANENT：Policy/Schema/Source 拒绝已终结，不再存在启用的 Replay 路径。
- FAILED_PARKED：只要仍可能 Replay/Recovery 就不是 Terminal；仅作为非终态 DLQ 状态。

Terminal Assertion 必须包含 ProducerWorkItemId、Registration Receipt、Terminal Disposition、所有 DerivationRunId/AttemptId、Output Inventory Digest、Dependency/Publication/Canonical Receipt 引用、最新观察 Fence/Permission Decision Ref、Timestamp、Reason 和 Evidence Digest。D 拥有 Terminal Evidence 的接受权。E 不能只凭本地状态关闭 D Barrier Item。

### D. 崩溃/恢复不变量

1. Dispatch 前恢复 Accepted/CompileIntent/Outbox；不得从本地 Queue Row 推断 D Registration 已成功。
2. RegisterProducerWork ACK 丢失时，按 ProducerWorkItemId + Request Digest 查询；结果未知期间不得 Lease/Execute。
3. Dependency Registration ACK 丢失时，按相同 DependencyRegistrationId + Digest 查询；Staged Artifact 保持 Private。
4. Publication ACK 丢失时，按相同 PublicationOperationId 查询；证明 Commit 成功前不得暴露。
5. D Registration 后进程崩溃时，从 Durable Intent + D Receipt 重建 Work；保留相同 Work Identity。
6. Worker 崩溃时，过期/撤销 Lease；只有当前 Auth/Fence 检查通过后才创建新 AttemptId。
7. Restore 时，在任何 Staged Artifact/Replay 可查询之前协调当前 D Fence 和 I PermissionEpoch。
8. Outbox/DLQ Replay 是 At-least-once；依靠稳定 Identity/Idempotency，而不是假设 Queue Exactly-once。

### E. E 之外 Owner 的 OPEN 项

- OPEN-D-CLASS-01：D ProducerClass Registration、Class Disable/Revocation 和 Class Registry Version 的 Operation/Schema/顺序。
- OPEN-D-REG-02：RegisterProducerWork 准确 Request/Response、High-water Token、Duplicate/Conflict Error，以及与 InstallForgetFence 的串行化。
- OPEN-D-RECOMPILE-01（**已闭环，已折叠 `CM15-05` / `CM16-03`，`#4459`**）：从终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘；非终态 retry/replay 复用原 `WorkItemId`。
- OPEN-D-TERMINAL-01：D 接受的 Terminal Disposition Schema 和 Evidence Validation Rule。
- OPEN-I-AUTH-01：已认证 ProducerIdentity/ActorRef/ScopeRef Binding 仍需 B/I/H 协议；B Fact/Claim 仍 ADR-BLOCKED。
- OPEN-STORAGE-01：Durable Lease、Staging、Outbox、Dependency 和 Visibility Transaction 实现尚未选型/测试。

## Phase 3.5 补充 — D Registry 与 Barrier Snapshot 消费

E 的 ProducerClass Registration 不只是本地配置。在接纳可产生派生物的 Work 之前，E 必须持有 D ProducerClassRegistrationReceipt，证明该 Class 在已提交 ProducerRegistryVersion 下为 ENABLED。本地 Allow-list 不能替代 D 的封闭世界 Registry。禁用 Class 会阻止新 Work，但不会删除或终结既有 Work。

D 的 ProducerWork RegistrationReceipt 包含 ProducerRegistrationSequence 和 ProducerRegistryVersion。Sequence/High-water 属于 Producer Ledger Namespace，不是 CanonicalCommitCursor、AggregateRevision、LifecycleEventCursor 或 ForgetFenceGeneration。E 必须原样保存，并仅按 D 的语义使用。

D InstallForgetFence 在 Fence 生效的同一个持久化线性化点捕获 ProducerRegistryVersion 和 ProducerRegistrationHighWater。CaptureProducerRegistrationHighWater 返回与该 Installation 绑定的不可变 BarrierSnapshotReceipt；它是验证/读取操作，不是第二个或可移动的 Cutoff。

E Recovery 使用原始 ProducerWorkItemId 和 Registration Digest 调用 D ResolveProducerWork。D ReconcileForgetBarrier 是 D 对不可变 Barrier/Dependency/Target Checkpoint 的权威本地汇总。E 提供 Receipt 和 Terminal Evidence，但不能自行断言 DRAINED 或 Global Completion。

D 的规范 Operation 集还包括 RegisterProducerClass、CaptureProducerRegistrationHighWater、ResolveProducerWork 和 ReconcileForgetBarrier，以及 RegisterProducerWork、InstallForgetFence、RegisterDerivedDependency、PublishDerivedIfFenceCurrent 和 CompleteProducerWork。精确 D 语义操作由 D 的 Operation-level Specification 定义；API Transport Schema 仍为 OPEN。

## Phase 3.5 补充 — Producer Admission OPEN 项修正

D 当前 Operation-level Specification 已定义 ProducerClass/ProducerWork Registration 的输入、输出、幂等、语义错误和线性化，也定义 InstallForgetFence 捕获 ProducerRegistryVersion + ProducerRegistrationHighWater、CaptureProducerRegistrationHighWater 不可变 Snapshot Receipt、ResolveProducerWork 和 ReconcileForgetBarrier。因此，任何暗示 D 尚未定义这些语义元素的旧 OPEN 表述都已被 SUPERSEDED。

剩余 OPEN 工作仅包括：
- 可调用 API/Transport Schema 和已认证 B/I/H Identity Serialization；
- D 本地 ProducerClass Registry 与 I/A Producer/Recipient Inventory 的全局完整性协调；
- Storage/Consistency 实现 Owner 的指定，以及共享 Serialization/Visibility Boundary；
- 可执行 Crash/Race/Fault 测试和证据留存。

E 必须原样消费 D 的语义字段。特别是 ProducerRegistrationSequence 是 Barrier Inclusion 的排序位置；ProducerRegistryVersion 标识 Class Registry Snapshot。两者都不是 CanonicalCommitCursor 或 ForgetFenceGeneration。

## Phase 3.5 重新验证 — Producer Lifecycle 与 D 语义消费

本节取代可能暗示 D 尚未定义语义 Operation 输入/输出、幂等、错误或线性化的旧措辞。D 的权威语义来源是 `03-memory-brain/forget-fence-operation-and-publication-gate.md`；Cursor 权威来源是 `03-memory-brain/commit-cursor-semantics.md`。E 消费这些语义，不得自行发明可调用 API 或 Wire Schema。

| Lifecycle 元素 | Identity/State | E 必需行为与 D Barrier 影响 |
|---|---|---|
| ProducerClass Registration | 稳定 ProducerClassId + Contract Version；D Registry Status | 与 WorkItem Registration 分离。只有 D 确认 ENABLED Class 才可接纳 Work。Unknown/Disabled/Registry 不完整时 Fail-closed。 |
| WorkItem Registration | 稳定 ProducerWorkItemId + Request Digest + D RegistrationReceipt | Enqueue/Lease/Protected Dereference/Execution 前持久化登记。相同 ID/Digest 返回相同 Receipt；不同 Digest 冲突。 |
| Lease Acquire/Renew | LeaseId + 单调 Lease Epoch/Expiry | 条件式当前 Owner Lease；重新验证 Identity、PermissionEpoch 和 ForgetFence。Lease 不是新的 Admission Authority。 |
| Lease Expiry | Attempt/Lease 已过期；WorkItem 仍开放 | 只使该 Attempt 失效；绝不 Terminal，也不关闭 Barrier。 |
| Attempt Identity | 每次 Execution Attempt 使用新的 AttemptId | 追加式审计身份；不能替代 WorkItemId。 |
| Retry | 相同 WorkItemId；新的 AttemptId | 复用 D Registration；重新检查当前 Authorization/Fence。Retry 不创建第二条逻辑 Registration。 |
| DLQ | 相同 WorkItemId/Lineage，持久化失败原因 | 只要仍可能 Replay/Publication，就保持 Barrier-open；仅 Park/Delete Queue Entry 不构成 Terminal。在活跃 `ForgetFence` 覆盖其源血缘时，受权自动收敛（`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` + `ProducerWorkTerminalReceipt`）无需人工重放即可排空屏障。 |
| Replay | 相同 WorkItemId、新 AttemptId、原始 Source/Receipt Ref | 重新认证/授权；在 Dereference、Staging、Dependency Registration 和 Publication 前重新检查 Fence。 |
| Recompile | 新 DerivationRunId 与经不可变 `parent_work_item_id` 关联的独立子 `ProducerWorkItemId != parent_work_item_id` | 从终态父工作项触发的 Recompile MUST 登记携带 `parent_work_item_id` 血缘的独立子 `ProducerWorkItemId`（关闭 `OPEN-RECOMPILE-01`）并保持终态父项不可变；非终态 retry/replay 复用原 `WorkItemId`。 |
| Terminal Disposition | D ProducerWorkTerminalReceipt + 全部 Output/Attempt Evidence | 只有每个 Output 都有 Publication Receipt，或已 Suppressed/Quarantined 且不存在后续发布可能时，才可 CompleteProducerWork。 |

本节消费的 Work 生命周期是本文 §2 的唯一规范状态机；本 Phase 3.5 复述不新增状态、不新增转换。Retry 在相同 WorkItemId 下以新 AttemptId 重新进入 `RETRY_QUEUED`；仅 `DLQ_PARKED` 与 Lease Expiry 都不是终态，但当活跃 `ForgetFence` 覆盖其源血缘时，触发受权自动收敛 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` 并提交 `ProducerWorkTerminalReceipt`。Suppression/Quarantine Path 必须具备持久化的“未来不可能再发布”证据，并获得 D 终态接受。

**D 已 DECIDED：** ProducerClass/WorkItem 区分；RegisterProducerWork/InstallForgetFence 共享排序；不可变 ProducerRegistryVersion + ProducerRegistrationHighWater；Dependency 在 Visibility 前持久化；最终 Publish Linearization；Terminal/Reconciliation Receipt；终态父项 Recompile 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘（与复用 `WorkItemId` 的非终态 retry/replay 明确区分）。**OPEN：** 可调用 Transport/API 和 Wire Error；H/B/I Identity Serialization；I PermissionEpoch 当前决策绑定；I 全局 Inventory Reconciliation；指定 Storage Owner 和已验证原子实现；可执行一致性测试。本文不声称任何 Endpoint/Implementation 已存在或通过。

## Phase 3.6 — 由 Fence 强制执行的 Producer Work 协议

**状态：** E Producer Execution 契约已定义；消费 D 语义操作；Storage 串行化/可见性实现和 D/Storage Owner 确认仍为 OPEN。**实现 NOT VERIFIED。**

### 1. 稳定 Work Identity 与 Attempt 模型

逻辑 Producer Work Identity 在整个恢复/重新处理生命周期中不可变：

- **ProducerClass：** 由 D 登记、带版本且启用的 Producer Capability Class。E 的 Compiler Ingress、Extraction/Normalization、Consolidation、Retry Scheduler、DLQ Replay、Worker Recovery、Outbox Dispatcher、Rebuild/Recompile Initiator，按 D/I Inventory Policy 声明为独立能力。本地 E Allow-list 不是 Admission Authority。
- **WorkItemId / ProducerWorkItemId：** 一个逻辑 Source-to-Derived Work 义务的稳定身份。在 Dispatch 前创建并持久化。在非终态 Retry、DLQ、Replay、Outbox Replay、Lease Expiry、Worker Recovery 和进程重启期间保持不变。同一 ID 搭配不同语义请求必须 Conflict；新的 AttemptId 绝不创建新的 WorkItemId。与之区分，从终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘，同时保持终态父项不可变。
- **AttemptId：** 单次执行尝试的不可变身份；每次 Retry/Replay/Recovery 都创建新的 AttemptId。
- **DerivationRunId：** 一次 Extraction/Normalization/Consolidation Run 的不可变身份。非终态 Retry/Replay 复用原 `WorkItemId`，而从终态父工作项触发的 Recompile 在独立子 `ProducerWorkItemId != parent_work_item_id` 下创建新的 `DerivationRunId`，携带不可变 `parent_work_item_id` 血缘、已接收来源与完整祖先链。任何子 Recompile 登记都必须保留根来源/父血缘与 Barrier 祖先关系，并在 Dispatch 前由 D 明确确认。
- **RegistrationReceipt：** E 分别保存 D 签发的 ProducerClassRegistrationReceipt 和 ProducerRegistrationReceipt。后者绑定 WorkItemId、Canonical Request Digest、ProducerClass/Registry Version、Source Lineage、ScopeRefs、Admission Disposition 和 ProducerRegistrationSequence。它不是 AcceptedReceipt、Lease 或 Publish Permit。
- **Lease：** 有时限的 Worker Claim，绑定 WorkItemId、AttemptId、Worker Identity、LeaseId、Lease Epoch/Expiry、Observed ForgetFenceCursor 和 PermissionEpoch。Lease Acquire/Renew 必须是条件式且持久化。Lease 永远不是 Admission Authority；Expiry 只使该 Attempt 失效。
- **Source MemoryVersion：** 若存在 Canonical Memory，使用准确不可变 Source MemoryRef + MemoryVersionRef/Revision；Event-only Ingress 则保留 EventRef + 不可变 Payload Digest。每次 Recompile/Derivative-of-Derivative 都保留完整 Source Ancestry 和 Lineage Digest。
- **ScopeRef：** 类型化、已验证的 Scope Binding 和 Security Domain Ref。ScopeRef 不等于 Permission，Payload 声明不等于 Credential。
- **FenceGeneration / ForgetFenceCursor：** D 签发的类型化 Fence Generation/Cursor Tuple。E 原样保存，绝不与 PermissionEpoch 或其他 Cursor 做数值比较。
- **PermissionEpoch：** I 签发的不透明授权新鲜度值，带 Authorization Decision Ref。E 必须通过 I 重新验证；它本身不是 Grant。
- **Dependency Registration：** 稳定 DependencyRegistrationId + Canonical Digest，以及 D 签发的 DependencyRegistrationReceipt；该 Receipt 覆盖完整 Artifact/Version 和全部直接/传递 Source/Parent Edge。相同 ID/Digest 解析为原 Receipt；Digest 变化产生 Conflict。
- **Terminal Disposition：** 持久化、追加式的最终 Work 结果，通过 D CompleteProducerWork 提交，并且只有 D 返回 ProducerWorkTerminalReceipt 才被接受。E 本地完成不等于 D Barrier 关闭。

### 2. Admission 与 Execution 顺序

必需顺序如下：

1. 在 E 的 Durable Acceptance/Outbox 边界持久化不可变 Ingress/CompileIntent 和稳定 WorkItemId。
2. 解析已启用的 D ProducerClass Registration，以及当前已认证 Producer/Scope Binding。
3. 使用 WorkItemId + Canonical Request Digest 和准确 Source Lineage 调用 D RegisterProducerWork；任何 Timeout 都使用相同 Key 解析。
4. 只有确认收到持久化 ACCEPTED RegistrationReceipt 后才能 Dispatch/Queue。REJECTED、QUARANTINED、CLEANUP_ONLY、UNKNOWN、缺少 Receipt 或 Registry Gap 都不能进入普通 Compile Execution。
5. 在当前 I Authorization 和 D Fence 状态下获取新的 LeaseId/AttemptId。只有此后才允许解引用受保护 Source/Evidence/Provenance。
6. 在 Private Staging 中执行 Extraction、Normalization 和 Consolidation。记录 Source MemoryVersion、ScopeRef、FenceGeneration Observation、PermissionEpoch Observation 和 Provenance Digest。
7. 向 D 登记完整 Derived Dependency Set。部分/未知 Dependency Registration 必须保持 Private。
8. 调用最终 PublishDerivedIfFenceCurrent Operation；决定 Publication 的是最终 Visibility Commit，而不是之前的预检查。
9. 解析权威 PublicationReceipt，再向 D 提交 Terminal Evidence。只有所有 Output/Attempt/Replay Path 都协调完成后，Work 才算 Terminal。

任何 E Queue Insert、Lease、Source Dereference、Execution、Retry、DLQ Replay、Recompile、Rebuild 触发的 Compiler Work 或 Publication 都不得绕过 D Registration 和当前 Authorization/Fence 检查。

### 3. Lease、Retry 与 Terminal 规则

- Lease Renewal 保留 WorkItemId、AttemptId 和 LeaseId；只有在当前 Authorization/Fence 检查通过后才推进 Lease Epoch/Expiry。
- Lease Expiry 撤销旧 Lease/Attempt 的 Publication 能力。Recovery 保留 WorkItemId 和 Lineage，创建新的 AttemptId/LeaseId，并在访问 Source 前重新解析 D Work State、当前 I PermissionEpoch 和 D ForgetFence。
- 仅 Retry 和 DLQ Parking 不关闭 D Barrier Membership；只要仍可能 Replay/Publication，DLQ 就不是 Terminal。但当活跃 `ForgetFence` 覆盖 `DLQ_PARKED` 条目的源血缘时，E 必须执行受权栅栏抑制自动收敛（`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`），撤销全部重放路径并提交 `CompleteProducerWork` 以获取 `ProducerWorkTerminalReceipt`，无需等待人工重放 DLQ。
- DLQ Replay/Outbox Replay 使用相同 WorkItemId、CompileIntentId、Source EventRef/MemoryVersion 和 Request Digest；创建新的 AttemptId/Lease，再重新检查全部当前控制。
- 从终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id`，携带不可变 `parent_work_item_id` 血缘、原始 Source Lineage、新 `DerivationRunId` 及不可变的新 Output Artifact/Version ID，并保持终态父项不可变（而非终态 retry/replay 复用原 `WorkItemId`）。不得创建新的 `AcceptedReceipt`，也不得借子 `ProducerWorkItemId` 逃避旧 Fence；D 必须在保留根来源/父血缘与 Barrier 祖先关系的前提下明确确认子工作项登记。
- 只有在所有 Attempt 均已撤销/过期、所有 Output 均已带 Receipt 发布或被抑制/隔离、没有 Dependency/Publication UNKNOWN、没有 Outbox/DLQ/Replay Dispatch 路径，且 D 接受 CompleteProducerWork 后，才允许 Terminal Disposition。FAILED_PARKED 不是 Terminal。
- 旧 Worker 不得在新 Attempt/Lease 接管后发布或终结 Work。D Final Gate 必须校验活动 Attempt/Lease；Storage 必须将该校验与 Visibility 串行化。

### 4. 规范状态机映射（不构成独立状态机）

唯一规范 E 侧转换定义于 `compiler-state-and-producer-admission.md` §2，而 D 侧唯一权威 10 态 `ProducerWork` 枚举（`Registered`、`CapturedByBarrier`、`Staged`、`DependencyRegistered`、`PublishEligible`、`Published`、`Suppressed`、`Rejected`、`RetryPending`、`Terminal`）及其自 §2 的确定性多对一投影已冻结于 `03-memory-brain/forget-fence-operation-and-publication-gate.md` Phase 3.6 §3.1（与 `03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md` §3 对齐）。本阶段记录仅将其生命周期术语映射到 §2 与 D 侧 10 态枚举；不增加任何转换，也不另行定义终态规则。

| Phase 3.6 标签 | 规范状态 | 说明 |
|---|---|---|
| `CANDIDATE_PRIVATE` / `STAGED_PRIVATE` | `STAGED_PRIVATE` | 仅私有字节；Reader 永不可见 |
| `DEPENDENCY_REGISTRATION_PENDING` | `DEPENDENCY_REGISTRATION_PENDING` | 未知/部分登记仍保持私有 |
| `DEPENDENCY_REGISTERED` | `DEPENDENCIES_COMPLETE` | 必须具备完整 D Dependency Receipt 集 |
| `PUBLISH_PENDING` | `PREPARE_HIDDEN` 或 `DECISION_PENDING` | 仅当每个必要参与者均已持久 Prepare 时使用 `PREPARE_HIDDEN`；否则继续 Pending/Private |
| `UNKNOWN_RECONCILIATION` | `UNKNOWN_RECONCILIATION` | 保留歧义前 D 状态（`PublishEligible` / `RetryPending` / `CapturedByBarrier` / Phase 3.6.2 `OUTCOME_UNKNOWN`）的 Fail-Closed 对账挂起态，并冻结尝试（禁止签发新 `AttemptId`/`LeaseEpoch`）；按所属权威使用相同 Operation ID/Digest 查询；不得根据超时推断 |
| `PUBLISHED` | `PUBLISHED` | 必须重新读取参与者提交与匹配的持久化 PublicationReceipt |
| `SUPPRESSED_QUARANTINED` | `SUPPRESSED_QUARANTINED` | 在证明未来不可能发布且 D 接受前仍为非终态 |
| `RETRY_QUEUED` / `DLQ_PARKED` | 相同规范状态（D `RetryPending`） | 仅 DLQ 在仍可 Replay 时不是终态；受活跃 `ForgetFence` 覆盖时自动收敛 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` 并提交 `ProducerWorkTerminalReceipt` |
| D `ProducerWork.ABSENT` | `RECEIVED` / `VALIDATING` / `ACCEPTED` / `D_REGISTRATION_PENDING` | D 侧准入前状态。如果登记请求可能已发送但 ACK 丢失，必须保持 `D_REGISTRATION_PENDING`，并按稳定 ProducerWorkItemId + Digest 解析；观察到记录缺失本身不能证明未准入 |
| D `ProducerWork.Registered` | `REGISTERED`（`QUEUED` / `LEASED` / `RUNNING` 为尝试子阶段） | D 权威登记已存在；执行子阶段归属 `AttemptId`/`LeaseId` |
| D `ProducerWork.CapturedByBarrier` | 被 `BarrierSnapshot` 捕获的栅栏前 `REGISTERED` / 在途 `RUNNING` | 规范顶层状态（`Registered -> CapturedByBarrier`，`ProducerRegistrationSequence <= ProducerRegistrationHighWater`，仅限既有栅栏前 `AttemptId`/`LeaseId`；不赋予发布许可）；后续非终态（`Staged`、`DependencyRegistered`、`PublishEligible`、`RetryPending`）作为 `barrier-open` 快照成员继续追踪，从而每个规范 E 状态均无歧义地投影到单一 D 枚举值 |
| D `ProducerWork.Staged` | `STAGED_PRIVATE` / `DEPENDENCY_REGISTRATION_PENDING` | 私有暂存；依赖集不完整时不可见 |
| D `ProducerWork.DependencyRegistered` | `DEPENDENCIES_COMPLETE` | 完整直接/传递依赖回执集已持久 |
| D `ProducerWork.PublishEligible` | `PREPARE_HIDDEN` / `DECISION_PENDING` / `COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` | 仅可撤销预提交评估；在原子可见性提交与 `PublicationReceipt` 回读前保持隐藏 |
| D `ProducerWork.Published` | `PUBLISHED` | 已提交 `PUBLISHED` 回执与可见性标记已回读 |
| D `ProducerWork.Suppressed` | `ABORT_DECIDED` / `SUPPRESSED_QUARANTINED` | 已抑制/隔离；仅在取得无后续发布证明并获 D 接受后进入 `Terminal` |
| D `ProducerWork.Rejected` | `REJECTED` | 已持久拒绝；D 记录拒绝处置后进入 `Terminal` |
| D `ProducerWork.Terminal` | `TERMINAL` | 不可变 D `ProducerWorkTerminalReceipt` 已提交 |
| D Phase 3.6.2 `OUTCOME_UNKNOWN` | `UNKNOWN_RECONCILIATION` | 保留歧义前 D 状态（`PublishEligible` / `RetryPending` / `CapturedByBarrier`）的 Fail-Closed 对账挂起态，并冻结尝试（禁止签发新 `AttemptId`/`LeaseEpoch`）；必须使用相同 Operation ID/Digest 对账，不得根据超时或本地状态缺失推断提交或中止 |
| D `Publish.PRIVATE_STAGED` | `STAGED_PRIVATE` | D 侧投影标签，指同一私有暂存状态 |
| D `Publish.DEPENDENCIES_DURABLE` | `DEPENDENCIES_COMPLETE` | D 侧投影标签；完整集合已持久 |
| D `Publish.FINAL_GATE_PENDING` | `PREPARE_HIDDEN` / `DECISION_PENDING` | D 侧投影标签，指开放的 Prepare/决议窗口 |
| D `Publish.VISIBLE` | `PUBLISHED` | D 侧投影标签；同一回读谓词，绝不从本地行推断 |

`COMMIT_WON` 是协调器决议，不是 `PUBLISHED`。在满足规范 `PUBLISHED` 证据谓词前，`OWNER_COMMITTED` 也不是 Compiler 终态。Phase 1 Prepare-Hidden 仍是单一 I Policy Domain 架构目标；不声称已经实现，也不声称具备多域原子性。

### 5. E/D 证据分离

E 的本地状态（Queued、Leased、Running、Candidate、Staged、Retry、DLQ）是 Execution Telemetry。D 的 RegistrationReceipt、DependencyRegistrationReceipt、PublicationReceipt 和 ProducerWorkTerminalReceipt 才是权威 Ledger Evidence。本地 Row、Queue ACK、Object Store 存在、Lease Heartbeat 或 Worker Success Log 都不能替代 D Receipt。

D Producer Registration Sequence/High-water、D ForgetFenceGeneration、D CanonicalCommitCursor 和 I PermissionEpoch 属于不同类型化 Namespace。E 必须分别存入各自类型字段，并将 Currentness/Coverage 评估交给签发方。

## 收敛增补 — Recompile 子工作项身份与三方 Stage FSM 对齐（`#4459`）

- **终态父项 Recompile 身份（已折叠 `CM15-05` / `CM16-03`）：** 从任何终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘（关闭 `OPEN-RECOMPILE-01` 与 `OPEN-D-RECOMPILE-01`）；终态父回执与工作记录保持严格不可变。
- **统一五阶段编译器 FSM（`CM14-03` / `CM15-03` / `CM18-04`）：** 规范编译器阶段 1:1 映射为 `S1=INGESTION -> S2=EXTRACTION -> S3=NORMALIZATION -> S4=STAGING -> S5=PUBLICATION_GATE`，重试上限 `[1, 5] [TO_VALIDATE]`。`SUPPRESSED_QUARANTINED` 明确为**非终态**，直至 Owner D 签发终态 `CompleteProducerWork` 回执（保持 Forget 屏障完备性）。
- **`PublicationReceipt` 归属（`CM19-03`）：** Owner D 为 `PublicationReceipt` 的唯一规范 Schema 所有者与签发权威。
