---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "08bec22487c5b3292e4fe4a87457cb0f3fef1fa085c52074d9748bc1f56c1ab7"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-versioning.md"
    en: "docs/en/06-memory-context/context-versioning.md"
    zh-CN: null
  steward: "Architecture Governance"
---


# 上下文版本与变更集

- 源规范：[规范性原文](../../../06-memory-context/context-versioning.md)
- 源版本： 3e43e8d2c37b4ad60b90ac91e31fbc9148250e53

**状态：** 不变量与 `ContextSnapshotCanonicalization-V1` Profile 已裁定；Transport/Wire Encoding 为候选
**负责人：** Session G  
**相关：** INT-P1-01、INT-P1-05、C review P2-05/P2-06

需求 ID `CV-01`..`CV-48` 是本文档中 48 处 MUST 出现位置的稳定引用。它们仅为标签；规范文本未作更改。其他文档应当（SHOULD）引用 `CV-nn`，而不是章节编号，因为章节编号可能发生变化。

## 1. 保证

上下文版本不可变，并标识一个完整的、期望的受管区域状态。每个上下文都有一个权威的、单调递增的序列。每个已提交的变更集都标识基础版本和目标版本。并发变更不能静默覆盖；提交使用 CAS 或等效的逐上下文串行化机制。快照和增量表示相同的目标状态；增量本身不具有独立权威性。适配器已应用状态与上下文头版本相互独立。

## 2. Context Version 对象

| 字段 | 含义 |
|---|---|
| context_version_id | 全局唯一、不透明且不可变的版本 ID |
| context_id | 所属上下文 |
| sequence | 逐上下文单调递增的整数；永不复用 |
| parent_version_id | 直接前一版本；仅创世版本为 null |
| snapshot_ref / snapshot_hash | 不可变的完整条目快照及其规范摘要 |
| schema_version | 上下文领域模式 |
| scope_fingerprint | 与已解析的 Scope/身份/策略 epoch 绑定的不可逆指纹 |
| canonical_watermarks | 每个来源/分区的规范修订水位 |
| policy_epoch | 提交时使用的授权/策略 epoch |
| committed_change_set_id | 创建此版本的变更集 |
| committed_at | Brain 提交时间 |
| actor_ref / reason | 已认证主体/服务及其理由 |
| entry_count / budget_summary | 可复现的聚合元数据 |

快照包含完整且有序的条目状态，以及必需的成员关系墓碑。载荷仍保持为不可变引用或受治理的投影；每次使用时都要重新检查权限。

## 3. ContextEntry 版本

条目在每个不可变的上下文版本内部进行版本化。稳定身份的作用域限定于上下文；每次出现都有一个条目修订版本：
- entry_id, context_id；
- memory_id 和精确的 memory_version（绝不隐式使用最新版本）；
- rendering_ref/projection_schema_version；
- tier, priority, position；
- activation_reason 和 activation_correlation_refs；
- epistemic_status, lifecycle_state, trust 和 classification；
- source_refs/evidence_refs（带类型并经过权限检查）；
- content_hash, token_estimate, byte_size；
- activated_at, expires_at, valid_time；
- entry_revision, created_by_change_set_id, last_changed_by_change_set_id；
- entry_state 和 invalidation_reason。

版本固定可防止内容静默漂移，但不能覆盖撤回、Forget 或权限撤销。

## 4. ContextChangeSet 对象

| 字段 | 含义 |
|---|---|
| change_set_id | 唯一且不可变的变更请求 ID |
| context_id | 目标上下文 |
| base_version | 精确的预期上下文版本 |
| target_version | 仅在成功提交后分配 |
| operations | 带有稳定操作 ID 的有序类型化操作 |
| reason | 触发原因/业务理由，而非任意指令 |
| actor_ref | 已认证的调用方/服务 |
| created_at | 请求创建时间 |
| idempotency_key | 作用域限定的重试身份标识 |
| payload_hash | 规范化请求的哈希 |
| policy_epoch | 已检查的授权 epoch |
| status | Prepared、Committed、Rejected、Conflict 或 Aborted |
| correlation_id / causation_id | 跨系统追踪关联 |
| result_ref | 不可变的操作结果/诊断信息 |

提交前不存在目标版本；调用方不能通过基础版本加一来猜测目标版本。

## 5. MemoryContext 必需对象

必需字段：context_id、scope、agent_instance_id、task_id、environment_id、context_version、applied_version、status、budget、created_at、updated_at、expires_at。

必需的语义扩展：agent_id、session_id、principal_scope_ref、project_scope_ref、purpose/profile、schema_version、policy_epoch、canonical_watermarks、last_reconciled_at。

applied_version 字段仅是一个便利性投影。权威的应用历史按 ContextDelivery/Adapter/Context Session/Inference Request 记录；一个上下文可以有多个处于不同版本的使用者。

## 6. ContextDelivery 必需对象

必需字段：delivery_id、context_id、change_set_id、base_version、target_version、status、timestamps 和 error。

语义扩展：adapter_id、agent_instance_id、agent_context_session_id、inference_request_id、capability_epoch/tier、applied_coverage、managed_region_hash、final_request_hash 或隐私安全的 attestation ref、boundary_id/timestamp、correlation_id、forget_clear_state 和 application authorization epoch。

Applied 要求适配器明确确认：精确的目标版本已完整物化到受控管理区域中，并且该区域属于提交给推理运行时的最终请求。**CV-01、CV-02** — 如果适配器无法观察该最终请求边界，它必须（MUST）报告 Unknown 或更低能力；不得（MUST NOT）声称达到 Tier 1。除非 H/C 定义了规范化、捕获和关联方式，否则摘要并不足够。

## 7. 快照与增量

- **快照：** 目标版本的完整期望状态。创世、缺口恢复、基础版本未知、能力变化或不安全的增量协调时必须使用快照。每个规范引用仍要求当前授权。
- **增量：** 从精确基础版本到目标版本的有序操作，包含基础/目标哈希、操作 ID 和模式版本。必须原子应用；重复的 Delivery ID 返回先前结果。基础版本不匹配时拒绝并请求快照。
- 增量不是尽力而为：默认情况下，未知操作、缺失条目、哈希不匹配或授权失败都会拒绝整个更新。
- 将变更集重放到不同的头版本时，必须重新规划并创建新的变更集，不得盲目重放。

### 7.1 确定性 Delta 到 Full-Snapshot 回退与三维保留窗（Issue #3200）

当以下六个显式谓词的逻辑或（OR）为真时，Delta 重放必须（MUST）回退至 **Full Snapshot**，按确定性短路顺序求值：

`Fallback = C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`

| 顺序 | 谓词 | 度量与单位 | 比较边界 | Fail-Closed 行为 |
|---|---|---|---|---|
| 1 | `C_fence` | 活跃 `ForgetFence` 或 `PermissionEpoch` 撤销与基础版本或任意保留 Delta 谱系相交 | 布尔值（命中或权威未知均为 `true`） | **立即截断 Delta 并回退 Full Snapshot**；任何保留 Delta 不得跨越 `ForgetFence` |
| 2 | `C_integrity` | 基础/目标 `snapshot_hash` 校验、操作 ID 连续性、规范摘要配置校验 | 任意哈希/配置不匹配或操作缺失/损坏 | 拒绝 Delta 链；要求 Full Snapshot |
| 3 | `C_schema` | Delta 模式版本与规范化配置兼容性 | 未知或不兼容的模式/配置 | 拒绝 Delta 链；要求 Full Snapshot |
| 4 | `C_span(>50)` | 版本跨度 `target_sequence - base_sequence`（整数版本数） | 严格 `> 50` | 改发 Full Snapshot，避免重放超过 50 个 Delta |
| 5 | `C_bytes(>=0.70)` | `sum(delta_serialized_bytes) / full_snapshot_serialized_bytes`（比例；`full_snapshot_serialized_bytes == 0` fail-closed 为 `true`） | `>= 0.70` | Delta 链累计字节达到全量快照 ≥70% 时改发 Full Snapshot |
| 6 | `C_replay(>50ms)` | 实测或预算估算的 Delta 重放延迟（毫秒） | 严格 `> 50` ms | 重放超过 50ms 预算时改发 Full Snapshot |

- **三维 Delta 保留窗（最早命中限制生效）：** 按 Context 保留 Delta，上限为 **100 条**、提交时间起 **24 小时**、累计序列化字节 **`max(4 * full_snapshot_bytes, 16 MiB)`**。`ForgetFence` 立即截断受影响 Delta 并优先于全部保留限制。
- **链接、重放水位与原子切换：** 每条 Delta/Snapshot 链接固定绑定 `(base_version_id, target_version_id, base_snapshot_hash, target_snapshot_hash, replay_watermark, forget_fence_cursor)`。重放必须（MUST）校验 `Exact Base Snapshot -> Apply Ordered Operations -> Recompute SHA-256 == target_snapshot_hash` 后再通过原子 CAS 推进可见头；任何不匹配或不可验证的栅栏一律 fail-closed，零部分可见性。
- **验收门禁（`GATE-CTX-03`）：** 边界测试必须（MUST）覆盖全部六个 OR 谓词（`>50` 跨度、`>=0.70` 字节、`>50ms` 重放、模式、完整性、栅栏）、`100 条 / 24h / max(4xSnapshot, 16MiB)` 保留上限，以及立即 `ForgetFence` 截断且零跨栅栏 Delta。

## 8. CAS、并发与幂等性

建议的初始策略：按上下文串行化提交，并将基础版本上的 CAS 作为防御性检查。

1. 规范化请求并计算载荷哈希。
2. 在主体 + 上下文 + 操作族/保留窗口范围内解析幂等键。
3. 已存在的键 + 相同哈希：返回原始结果/目标版本。
4. 已存在的键 + 不同哈希：返回 IDEMPOTENCY_KEY_REUSE。
5. 验证当前头版本是否等于基础版本；否则返回 BASE_VERSION_MISMATCH 并重新读取/规划。
6. 针对同一个暂存快照验证所有操作。
7. 原子提交变更集、不可变版本、审计记录和 outbox。
8. 头版本只推进一次；不得部分提交。

不假设存在自动或隐式合并。**SSOT-4 并发提交裁定（Issue `#4245`）：** **`STRICT_CAS_REJECT`（`max_retries = 0`）为唯一默认且 Phase 1 强制提交模式**——每当当前头版本与 `Base Version` 不一致时，提交必须（MUST）立即 fail-closed 返回 `BASE_VERSION_MISMATCH`（暂定 `#3116` 族：`VERSION_CONFLICT` / `CAS_CONFLICT_ABORT`）并要求调用方重新读取/重新规划。有界服务端不相交三路对账（`EXPLICIT_DISJOINT_RECONCILE`，`max_retries > 0`，见 `06-memory-context/context-version-contract-convergence.md` Commit 1 §4 中的 `RECONCILE_CONFLICT_RETRY`）**严格仅限显式选择加入（opt-in）**（默认禁用；绝非隐式合并或静默自动变基），仅当策略与调用方契约显式协商启用且满足形式化槽位不相交 `D_head ⊥ D_req`、`ForgetFence` 未变化以及零 `pinned_set`/预算冲突时方可允许。

## 9. 交付生命周期与迟到确认

跨 `06-memory-context` 与 `07-agent-integration` 的唯一权威投递生命周期状态机、合法转换表、`Unknown` 收敛语义、`TerminalConflict` fail-closed 覆写以及旧版割裂定义废止对照表均定义于 **§14.2**（Issue #3144）。主路径摘要：`Prepared -> Dispatched -> Received -> Accepted -> Applied`（终态替代：`Rejected`、`Expired`、`Superseded`；非终态不确定性：`Unknown`；只读冲突覆写：`TerminalConflict`）。超时为 `Unknown`，绝非 `Rejected` 或 `Applied`。被取代版本的迟到 `Applied` 仅为历史证据，不得回退期望头版本。

## 10. 回滚、取代与重放

已提交的版本永远不会通过修改/删除来回滚。回滚是在重新授权并验证当前规范状态之后创建一个新的补偿性变更集。取代操作会创建一个新版本，并将尚未交付的过期交付标记为 Superseded。重放通过快照/变更集/审计/outbox 重建链；它绝不复用过期授权，也不绕过 Forget 墓碑。

## 11. 已应用覆盖范围

- **Full：** 受管区域中包含完整目标版本；已观察到精确的最终请求边界；请求/会话/能力关联有效。
- **Partial：** 已应用可识别的子集；绝不等同于完整版本已应用。
- **Bypassed：** 推理未使用 Brain 管理的区域，或使用了非受管回退路径。
- **Unknown：** 可见性不足、超时、证据丢失、适配器离线或边界不明确。

在严格语义下，只有 Full 可以将 Delivery 状态设为 Applied。Partial/Bypassed/Unknown 都是非 Applied 的覆盖结果。Applied 并不能证明模型关注或使用了这些内容。

## 12. 决策登记表

- **DECIDED：** 不可变版本、单调递增序列、单一权威头版本、明确的基础/目标版本、CAS/串行化、原子变更集、可重放审计。
- **DECIDED：** Applied 将交付 + 会话 + 请求 + 能力 epoch + 最终边界证明关联起来。
- **CANDIDATE：** 每个上下文使用串行化写入器并结合 CAS。
- **DECIDED：** 有序 SHA-256 `ContextSnapshotCanonicalization-V1`（Issue #3010；正式否决无序 FNV-1a 草案）。
- **DECIDED：** 单一权威 8 态 + `Unknown` + `TerminalConflict` 投递生命周期状态机（§14.2，Issue #3144）；冲突草案 `zz-draft-snapshot-hash-canonicalization.{en,zh-CN}.md` 已废止并移除。
- **DECIDED：** 确定性 6 条件 OR 的 Delta 到 Full-Snapshot 回退与三维保留窗（§7.1，Issue #3200）。
- **TO_VALIDATE：** 快照/增量大小、重试保留期限和竞争情况。
- **OPEN：** 证明/摘要字段（C/H）；规范修订水位模式（D/E/F）。
## 13. Phase 3.5 类型化游标、生产者和证明扩展

### 13.1 G 消费的类型化游标注册表

| 字段/引用 | 权威方 | 语义与约束 |
|---|---|---|
| CanonicalCommitCursor | D | 同一 tenant/shard 分区内的提交排序位置；不是跨分区协调水位 |
| ForgetFenceCursor | D | 用于标识 ForgetOperation、栅栏代次和目标集摘要的不透明元组 |
| ProducerRegistrationSequence / ProducerRegistrationHighWater | D | D 生产者工作账本的准入顺序，以及每个操作的屏障截止位置 |
| ProducerRegistryVersion | D | 已启用生产者类别的版本 |
| PermissionEpoch | I | 不透明的策略域授权/撤销纪元，并带有当前有效性验证 |
| ProducerDomainInventoryEpoch | I | 全局生产者/接收方清单修订版本 |
| TargetInventorySeal / TargetId | I | 不可变清单封印和稳定目标身份；G 绝不创建其中任何一项 |
| IndexWatermark | F，按索引和分区 | 对该确切分区的连续规范发布覆盖范围 |
| ContextVersion sequence | G，按上下文 | 仅用于期望的上下文状态排序 |
| DeliveryId / DeliveryAttemptId | G | 逻辑投递身份和彼此不同的尝试身份 |
| CapabilityEpoch | H | 适配器实例能力/证明纪元 |
| InferenceRequestId / FinalRequestBoundaryId | C/H | 实际最终请求及边界证据 |

这些值是不透明的、类型化的，并且受权威域约束。跨命名空间进行算术运算、max()、比较或游标替代均无效。特别是，F 的最大分区水位线不能替代按分区划分的水位线向量，D 的 ProducerRegistrationHighWater 不能替代 CanonicalCommitCursor，I 的清单纪元也不能替代 D 针对每次 Forget 的工作屏障。

### 13.2 生产者工作和工件发布字段

对于具备派生能力的 G 工作，保留：
- producer_class_id 和 producer_registry_version；
- producer_work_item_id 和 canonical_request_digest；
- registration_receipt_ref 和 producer_registration_sequence；
- 适用时的 attempt_id / lease_id 和 derivation_run_id；
- source_memory_refs，包含精确的 MemoryVersionRefs 以及传递性血缘摘要/引用；
- scope_refs 和 context_id；
- observed_forget_fence_cursor 和 canonical_commit_cursor；
- permission_epoch 和 authorization_decision_ref；
- derived_artifact_ref/version、dependency_registration_receipt_refs；
- publication_operation_id/receipt_ref 和可见性处置；
- 完整/未知依赖状态以及终态工作处置。

G 的生产者工作注册必须先于排队、租约分配、受保护源数据解引用和执行。重试必须保留 WorkItemId/digest。D 的语义操作回执由其所有者控制；本文档不臆造其线格式或存储模式。

### 13.3 受保护可见性与存储原子性

#### 规范性来源与血缘

本节是 G Claim/Fact 受保护可见性的根级规范性
来源。

双语 EN/ZH Claim/Fact Context Visibility
Addendum 已合并到本节。其规范性要求不是一个
独立且相互竞争的协议。

**CV-03** — 配对的 EN/ZH 文档必须（MUST）与本节保持同步。
如果发生文本漂移，在配对文档得到
修正之前，以本根级章节为准。

血缘：合并后的要求源自
Phase 3.8.27 G Claim/Fact Context Visibility
Addendum 和 AID-2026-014 R5 修正。

#### 1. 所有权与精确引用

逻辑上下文提交仍由 G 所有，
并创建一个不可变的 ContextVersion。

**CV-04** — 引用 ClaimRevision、
FactRevision 或派生工件的 ContextVersion 必须（MUST）绑定精确的
不可变修订引用以及适用的 ForgetFenceCursor。

**CV-05** — G 不得（MUST NOT）以当前 Claim head 替代
已固定的 ClaimRevisionRef。

#### 2. 必需的受保护排序

共享的受保护发布顺序如下：

1. 解析授权和 Scope。
2. 在串行化准入边界下评估 D Forget Fence 并执行 Producer
   Admission。
3. 持久化注册完整依赖集。
4. 将 E 工件暂存为私有状态。
5. 提交规范 ClaimRevision/FactRevision。
6. 将依赖注册和 Publication Intent
   与已提交的修订关联。
7. 以幂等方式完成 E 发布。
8. 只有在确认所需的规范证据和依赖证据之后，
   才推进 Storage 可见性。
9. 使用精确的规范修订引用提交 G ContextVersion。
10. 只有在满足所有
    必需的可见性条件之后，才标记逻辑完成。

#### 3. T17 — 栅栏优先

**CV-06** — 如果 Forget Fence 在线性化顺序上先于 Producer
Admission，则不得（MUST NOT）准入受影响的工作。

任何暂存、规范提交、发布意图、
E 发布或 Storage 可见性转换
都不得绕过 Fence 决策。

#### 4. T18 — 参与者优先

**CV-07** — 一旦 Producer Admission 成功线性化，
就必须（MUST）将该确切操作持久记录
为权威参与者。

**CV-08** — 成功的 Producer Admission 与对
该确切已准入参与者的持久记录，必须（MUST）在权威的串行化
Fence/Admission 边界下构成一个不可分割的
操作。

**CV-09** — 后续 Forget Fence 在该屏障能够持久可见地看到已准入
参与者记录之前，不得（MUST NOT）线性化或完成
其参与者屏障评估。

**CV-10** — 参与者记录失败必须（MUST）阻止 Admission
报告成功。

**CV-11** — Fence 不得（MUST NOT）忽略参与者记录尚未完成或仍未解决的
已准入操作。

**CV-12** — UNKNOWN 必须（MUST）保持非终态。

**CV-13** — 恢复必须（MUST）使用原始 Operation 身份。

**CV-14** — Fence 必须（MUST）为每个已准入参与者
记录可审计的完成或抑制处置。

D memory-versioning.md §16.1 中的六组件受保护发布失败
矩阵，对于源自受保护 Claim/Fact 内容的
G ContextVersion 提交具有规范效力。

**CV-15** — 在相应的参与者屏障
和 Storage 可见性条件得到解决之前，
G 不得（MUST NOT）提交或暴露 ContextVersion。

**CV-16** — 后续 Forget Fence 不得（MUST NOT）悄然跳过、
擦除或错误分类该参与者。

**CV-17** — Fence/Admission 屏障必须（MUST）核算
该参与者，并保留其精确身份、
依赖闭包和可审计处置。

**CV-18** — 最终完成或抑制决策
必须（MUST）遵循已声明的 Forget 策略。

**CV-19** — 在权威结果得到解决之前，
UNKNOWN 必须（MUST）保持非终态。

#### 第二阶段 Admission 拒绝与受保护 ContextVersion 可见性

**CV-20** — 当 PublicationParticipant Admission 未能针对权威 ForgetFence/Admission 排序锚点成功线性化时，G 不得（MUST NOT）将相应 ContextVersion 提交或发布为该次发布的可见结果。

**CV-21** — 不得（MUST NOT）将成功的 Producer Admission 视为 PublicationParticipant Admission 成功的证据。**CV-22** — 在提交或发布相应的可见 ContextVersion 之前，G 必须（MUST）独立确立与适用的 StorageVisibilityParticipantRef 和发布元组身份绑定的确切 PublicationParticipant 已成功完成第二阶段 Admission。

**CV-23** — 对于任何已经提交、且引用了一个第二阶段 Admission 未成功发生的发布对象的 ContextVersion，必须（MUST）应用 D memory-versioning.md §16.1 中 Forget 终态 × 组件处置矩阵所规定的适用终态处置；该矩阵涵盖七个逻辑组件的四种 Forget 终态。**CV-24, CV-25, CV-26** — 相应 G Context Commit 的处置必须（MUST）与适用的 Forget 终态一致：在 Failed 和 Cancelled 状态下，G 不得（MUST NOT）提交 ContextVersion；在 CompletedWithPolicyException 状态下，只有当该例外已获得具名批准且满足所有适用前置条件时，G 才可以（MAY）提交 ContextVersion；在 Completed 状态下，G 必须（MUST）在提交 ContextVersion 之前满足完整完成要求。**CV-27** — 不得（MUST NOT）仅仅因为其规范提交此前已成功，就将该 ContextVersion 保留或暴露为成功的可见发布。

**CV-28** — 在每次读取时，恢复和重放都必须（MUST）重新评估权威的第二阶段 Admission 证据、ForgetFence 处置和 Storage 可见性结果。**CV-29** — 历史 ContextVersion 提交不得（MUST NOT）赋予永久可见性，不得绕过后续 ForgetFence 处置，也不得替代所要求的第二阶段 Admission 成功。**CV-30** — 缺失、冲突或 UNKNOWN 证据必须（MUST）以失败关闭方式处理。**CV-31** — 在权威终态结果和经授权的可见性条件得到证明之前，相应 ContextVersion 必须（MUST）保持不可见。

**CV-32** — 在提交、恢复、重放和读取时的可见性评估全过程中，G 必须（MUST）保留精确的发布身份，以及该身份与相应 Producer participant、PublicationParticipant、规范依赖闭包和 Forget 终态处置之间的关系。

**CV-33** — 这些要求是 §16.1 下的实现符合性门禁，不得（MUST NOT）将其解释为改变 §13.3 中定义的准入排序或参与者优先要求。

#### 5. G 受保护提交要求

**CV-34** — G 必须（MUST）：

- 重新验证当前 I 授权。
- 重新验证适用的 D Forget Fence。
- 验证所有被引用的 Claim/Fact 修订。
- 验证完整的依赖注册回执。
- 当上下文包含已发布工件时，
  验证确切的 Storage 可见性结果。
- 通过受保护可见性协议提交
  不可变的 ContextVersion。
- 只有在权威提交结果得到确认后才发布。

**CV-35** — G 不得（MUST NOT）仅依据本地预检查，
随后再执行独立且不受保护的 head 更新，
就暴露新的 ContextVersion。

#### 6. 历史可见性

在后续 Forget 发生之前提交的 ContextVersion
并不授予永久访问权限。

**CV-36** — 历史上下文读取和重放必须（MUST）
重新评估当前授权和 Forget
抑制状态。

**CV-37** — 被遗忘的 ClaimRevision 不得（MUST NOT）
通过现有 FactRevision 或历史
ContextVersion 泄露。

#### 7. UNKNOWN 与恢复

**CV-38** — UNKNOWN 提交或确认丢失
必须（MUST）保持非终态。

**CV-39** — 恢复必须（MUST）解决同一个操作和
确切的 ContextVersion 身份。

任何重试都不得创建重复的可见
ContextVersion 状态。

**CV-40** — 恢复必须（MUST）协调 Fence、Admission、
依赖注册、规范提交、
E 发布、Storage 可见性和 G 状态。

**CV-41** — 恢复不得（MUST NOT）根据缺失的证据
臆造成功的终态。

#### 8. 物理实现门禁

**CV-42** — 在启用公共可见性之前，必须（MUST）由 D 和 Storage/
Consistency 规定并独立证明跨越
G 可见性与 D 最终门禁的物理事务/CAS 或等效的
可恢复 prepare/commit 实现。

**CV-43** — 在该证明存在之前，G 可以私下暂存，
但不得（MUST NOT）暴露工件、推进
公共 head 或发送投递。

这是一个实现符合性门禁，
而不是尚未解决的规范性排序选择。

本节并不声称某个 API 或
生产实现已经存在。

#### 9. Storage 边界

现有 Storage L1 决策保持不变。

本协议定义逻辑排序、受保护
发布和可观察一致性。

本协议不选择或批准物理数据库、
部署拓扑、HA/PITR 策略或 Storage
L4 设计。

Storage L4 仍为 OPEN / NOT APPROVED。

### 13.4 Applied 证明证据

G Delivery 记录分别消费 H 的证据阶段：DELIVERED（传输端点回执）、MANAGED_REGION_MATERIALIZED（本地区域后置条件）以及 FINAL_REQUEST_SUBMITTED（确切的不可变请求已跨越可信交接边界）。EXECUTION_STARTED 是后续运行时生命周期证据，并非定义 Applied 所必需。

Full Applied 要求满足 C 的最终请求谓词，并且 H 证据记录绑定以下全部内容：
- 确切的 ContextRef 和不可变的目标 ContextVersion；
- 稳定的 DeliveryId 和唯一的 DeliveryAttemptId；
- 经认证的 Adapter Principal/Instance 以及 Agent Principal/Agent/Instance；
- Runtime Instance/Session 和确切的 InferenceRequestId；
- FinalRequestBoundaryId 和可验证的最终提交证据；
- ManagedRegion ID/revision/inventory 以及 FULL 覆盖范围；
- CapabilityEpoch、当前 I PermissionEpoch/授权决策；
- 适用于所有包含的源血缘的 D ForgetFenceCursor；
- 确切的 Managed Region 摘要以及带版本的规范化/摘要配置；
- 受保护区域完整性证据和时间戳/防重放身份。

该摘要的范围限定为从最终不可变请求中提取的声明管理区域；它排除 System/Developer/User 内容、凭据以及不相关的提示词内容。摘要本身不是证明。字段缺失、过期或不可验证时，必须判定为 Partial、Bypassed 或 Unknown，绝不能判定为 Full。Tier 2/3 只有在能够证明满足 C 的相同最终边界符合性谓词时，才可以声明 Full；否则适配器必须报告其较低层级的覆盖范围。

### 13.5 投递身份与状态

一个逻辑投递在重传期间保持稳定的 DeliveryId；每次尝试都具有唯一的 DeliveryAttemptId。每个实际提交的推理调用都具有唯一的 InferenceRequestId；创建了新推理调用的重试必须获得新的请求 ID 和新的最终提交证据。ACK 身份/摘要不可变；相同身份加相同摘要具有幂等性，相同身份加不同摘要则构成冲突。

投递生命周期严格遵循 §14.2 唯一规范状态机（废止历史术语 `Delivered`）：`Prepared`、`Dispatched`、`Received`、`Accepted`、`Applied`、`Rejected`、`Expired`、`Superseded`、`Unknown` 及 `TerminalConflict`。`Unknown` 表示超时、崩溃、离线或结果不明确；它不代表成功。迟到的 `Applied` ACK 必须（MUST）被 Fencing 隔离，禁止修改当前上下文或回退期望 head，必须（MUST）先作为不可变原始审计记录持久化留存（严禁静默丢弃），且仅当经认证的事件时间/序列与权威因果顺序证明其发生于失效之前时方可认定为有效历史 `Applied` 证据（否则按 §14.2 `CV-47` 及 `PG4-03` 保留 `Unknown`）。


## 14. Phase 3.5 — 规范性失效与证据对齐

### 14.1 上下文失效矩阵

该矩阵区分逻辑可用性与不可变审计记录的保留。**CV-44** — “Invalidate”（失效）意味着该对象不得（MUST NOT）用于规划、投递、重放或应用受保护内容；这并不意味着历史记录会被物理删除。

| 触发条件 | ContextEntry | ContextVersion / Snapshot | Delta | Delivery / Pending Delivery | Applied Context Reference |
|---|---|---|---|---|---|
| D ForgetFence 覆盖源数据或传递性血缘 | 立即拒绝/墓碑化匹配条目；不得再次纳入 | 快照包含受影响血缘的任何版本都变为不可服务；仅保留受治理且不可重构的审计元数据 | 任何新增/更新/重排受覆盖条目的 delta 均不得应用；拒绝重放 | `Prepared`/`Dispatched`/`Received`/`Accepted` 尝试（废止历史术语 `Delivered`）在支持的情况下变为 `Superseded` 或 `Rejected`/Cancelled；不得进一步应用；已经提交的结果仍作为历史记录保留 | 标记为当前用途下的 Invalidated；保留历史证明，绝不作为当前引用 |
| I PermissionEpoch 撤销/拒绝或纪元缺口 | 阻止受影响条目及所有受保护解引用；不得推断为规范 Forget | 版本在结构上可能仍然有效，但在旧纪元下未经授权/不可服务；只有在重新获得授权后才可重建 | 在重新确立当前授权和确切基准之前拒绝 | 待处理尝试被取消/取代；离线/未知状态仍为 Unknown，绝不能是 Applied | 标记为 AuthorizationStale/Unknown；旧 Applied 证据仅保留为历史记录 |
| 来自 D 的规范取代/修订/撤回 | 按权威结果标记为 StaleRevision/Superseded/Retracted；固定精确的旧引用，不得悄然浮动到最新版本 | 受影响快照对当前规划而言变为过期；只有在后继版本得到明确验证时才重建 | 基于旧源/版本的 delta 不得应用；从当前安全基准创建新的 delta | 待处理投递被取代；迟到的 ACK 不能使旧目标变为当前目标 | 标记为当前用途下的 Stale/Invalidated；保留历史证明 |
| Scope 变更、Scope 退役或绑定不匹配 | 在精确所有权/适用性 Scope 重新解析并获得授权之前阻止该条目 | 旧 Scope 指纹不能授权新的 Scope；完整重新授权后创建新版本 | 如果 Scope 指纹/基准/接收方不同，则拒绝 | 待处理投递被取消/取代；不得将旧投递重新定向 | 标记为 ScopeStale/Unknown；新会话/目标需要新的证明 |
| F IndexWatermark 滞后、截断或检索不完整 | 必须针对 D/I 检查现有的精确引用；不得仅仅因为索引中缺失就移除 | 将源覆盖范围标记为 Stale/ReconcileRequired；不得声称完整 | 任何 delta 都不得根据缺失推断删除 | 不得发布其正确性依赖于不完整候选覆盖范围的投递 | Applied 历史保持不变；当前可用性必须独立检查 |
| Adapter 能力/会话/管理区域发生变化 | 如果仍获授权，条目可以继续作为期望内容 | 版本保持不可变；投递包可能需要重新物化 | 根据确切的当前基准和模式重新协商/重建 | 旧尝试不得升级；新尝试使用当前 CapabilityEpoch | 旧证据仍绑定旧会话/区域/CapabilityEpoch；新的应用需要新证据 |
| Context Remove（G 操作） | 在新的 ContextVersion 中设置成员关系墓碑 | 旧版本保持不可变；新版本省略该成员关系 | 重新添加该成员关系的旧 delta/snapshot 被拒绝/取代 | 包含已移除成员关系的待处理投递被取代 | 历史 Applied 引用仍是历史记录；它不会变成 Canonical Forget |

规则：
1. Forget 抑制和权限拒绝在协调工作之前生效；任何读取/规划/编辑/快照/delta/重放/投递/应用路径都不得等待新的 ContextVersion。
2. 规范取代和 Scope 变更需要精确的所有者解析；G 不得臆造后继身份或扩大 Scope。
3. Context Remove 只改变 G 的成员关系。**CV-45** — 它不得（MUST NOT）创建 D ForgetOperation、推进 D ForgetFence，或被报告为规范删除。
4. 历史 ContextVersion、ChangeSet、Delivery 和 ACK 记录只能按照 I 策略保留，并且不得保留可重构的已遗忘明文。
5. 新的安全 ContextVersion 是一个新的不可变版本，具有新的序列号、提交时观察到的 parent=head、经过重新授权的精确引用、当前类型化权威向量以及新的依赖/发布回执。绝不修改旧版本或重置序列号。

### 14.2 投递状态机与证据

本小节是 `06-memory-context` 与 `07-agent-integration` 的**唯一规范投递生命周期状态机**（Issue #3144）。逻辑 `DeliveryId` 标识一次期望投递；`DeliveryAttemptId` 标识一次传输/应用尝试；完整身份三元组为 `(delivery_id, attempt_id, context_version_id)`。**CV-46** — 重试可以复用 DeliveryId，但每当创建新的尝试时，必须（MUST）使用不同的尝试身份。每次实际推理调用都需要一个新的 `InferenceRequestId`。

| 状态 / 标记 | 类别 | 进入条件 / 最低证据 | 允许的后续状态 | 禁止的解释 |
|---|---|---|---|---|
| `Prepared` | 非终态 | G `DeliveryIntent` 与不可变目标包已私下暂存；发送前已验证当前 I/D 授权/栅栏、D 依赖注册与最终可见性门禁 | `Dispatched`、`Rejected`、`Expired`、`Superseded`、`Unknown` | 尚未发送；不是 `Applied` |
| `Dispatched` | 非终态 | 绑定 `(delivery_id, attempt_id, context_version_id)` 的 H 传输交接记录已持久化（取代旧术语 `Delivered`） | `Received`、`Rejected`、`Expired`、`Superseded`、`Unknown` | 仅表示传输交接；不是 Adapter 回执或 `Applied` |
| `Received` | 非终态 | 绑定完整三元组的 H/Adapter 经认证回执 | `Accepted`、`Rejected`、`Expired`、`Superseded`、`Unknown` | 仅表示收到；不是校验通过或 `Applied` |
| `Accepted` | 非终态 | Adapter 已校验 scope、版本、能力、预算与操作，且经 G 独立边界/证据校验（映射 Bug-05 `Verified`） | `Applied`、`Rejected`、`Expired`、`Superseded`、`Unknown` | 仅表示校验通过；不是最终推理物化 |
| `Applied` | 终态（正向） | C 签发的不可变 `AppliedAttestation`（`coverage = FULL` / `COMPLETE`）及 H 完整性证据经 G 在最终边界独立验证 | 该尝试为终态；后续失效附加独立 `InvalidatedForCurrentUse` / 跨版本 `SupersededByNewerVersion` 关系，不改写历史 | 绝不能从 `Dispatched`/`Received`/`Accepted`、HTTP 200、缓冲区写入或单独摘要推断 |
| `Rejected` | 终态（失败） | 带类型化原因的经认证否定 ACK、校验失败或 C/H 边界拒绝（映射 Bug-05 `ApplyFailed`） | 该尝试为终态；重试须在修正并重新授权后使用新 `attempt_id` | 不是可重试成功；不得推进 Applied 指针 |
| `Expired` | 终态（失败） | 有效 Full `Applied` 前 TTL/截止时间已过；时间源与过期证据已记录 | 该尝试为终态；须在重建目标后发起新 `DeliveryId` 或经授权的新尝试 | 单纯超时属 `Unknown`；迟到 ACK 不可晋升为当前 `Applied` |
| `Superseded` | 终态（过时） | 更新的权威 `ContextVersion`、`ForgetFence`、权限撤销或 Scope/能力变更在有效应用前使待处理尝试失效 | 该尝试为终态；从当前安全版本创建新投递 | 不得回到 `Prepared`/`Dispatched`/`Applied`-current |
| `Unknown` | 非终态不确定性 | 超时、崩溃、Adapter 离线、ACK 丢失或证据不完整/不可验证；fail-closed | 仅当经认证且因果序可证的证据证明应用早于失效时收敛为 `Applied`；否则对账后收敛为 `Rejected`/`Expired`/`Superseded` | 绝非成功；超时绝不晋升；无当前 `Applied` 指针 |
| `TerminalConflict` | 只读 fail-closed 覆写 | 同一 `(delivery_id, attempt_id, context_version_id)` 观测到互斥终态事实（如 `Applied` 与 `Rejected`） | 冻结该尝试；保留全部冲突事实；推进须显式审计并使用新 `attempt_id` | 非第 9 个常规状态；严禁按到达序、LWW 或静默覆盖裁决 |

**6 套旧版割裂状态机的废止与映射表（Issue #3144）：**

| 旧来源 | 原有形态 | 规范处置 |
|---|---|---|
| `context-versioning.md` §9（旧 6 态） | 缺少 `Dispatched`/`Received`/`Accepted`/`Unknown`/`TerminalConflict` | **已废止**；§9 直接指向 §14.2 |
| `context-versioning.md` §14.2（旧 7 态） | 使用歧义术语 `Delivered`；缺 `Received`/`Accepted`/`TerminalConflict` | **已取代**，由上表收敛（`Delivered` -> `Dispatched`） |
| `07-agent-integration/inference-boundary-model.md` §5/§8 | 8 态且缺失 `Unknown`/`TerminalConflict`；使用 `Delivered` | **已对齐**至 §14.2（`Delivered` -> `Dispatched`；显式补齐 `Unknown` 与 `TerminalConflict`） |
| `07-agent-integration/applied-evidence-contract.md` Bug-05 §4 | 8 态只读派生视图 + `TerminalConflict` | **1-to-1 映射**（`DeliveryIntended`->`Prepared`、`Dispatched`->`Dispatched`、`Received`->`Received`、`Verified`->`Accepted`、`Applied`->`Applied`、`ApplyFailed`->`Rejected`、`Unknown`->`Unknown`、`SupersededByNewerVersion`->历史 `Applied` 跨版本关系 / 待投递 `Superseded`） |
| `crates/memory-context/src/delivery_lifecycle.rs` | 5 态 Rust 枚举 | **NON_CONFORMANT / DEPRECATED_TARGET**（留待 Phase 2 crate 对齐；纯架构 PR 不改 `crates/**`） |
| `crates/agent-integration` | 7 态与 5 态双 Rust 枚举 | **NON_CONFORMANT / DEPRECATED_TARGET**（留待 Phase 2 crate 对齐） |

状态转换按每次尝试分别进行，并在审计日志中保持单调。只有当经过认证的事件时间/序列及权威排序证明其发生在 Expired、Superseded、ForgetFence 或撤销之前时，才接受迟到的 ACK 作为历史证据。如果无法证明排序，则保留 Unknown 并阻止当前用途。**CV-47** — 旧目标的迟到 ACK 不得（MUST NOT）覆盖 Context head、当前 Applied 引用或较新尝试的状态。

### 14.3 Applied 证据映射（G 消费 C/H；不定义其线格式）

只有当以下所有行均存在、完整性有效、彼此一致，并且在最终提交边界仍然有效时，G 才可以将某次尝试设为 Full Applied。

| 证据维度 | 必需绑定/来源 | G 验证 |
|---|---|---|
| Context | 精确的 ContextRef + 不可变的 ContextVersion ID/sequence + 目标快照哈希 | 必须等于投递目标；不得从当前 head 推断目标 |
| Delivery | DeliveryId + 唯一的 DeliveryAttemptId + payload digest + 尝试状态 | 同一次逻辑投递和确切尝试；对重复 ACK 去重 |
| Agent/Adapter 身份 | 经认证的 Agent Principal/instance 和 Adapter Principal/instance；签发方/传输绑定 | 必须匹配已注册接收方，而不是依赖载荷自我声明 |
| Runtime | Runtime instance + 经认证的 Runtime Session | 会话必须确切，并且对该请求有效 |
| Inference request | 确切的 InferenceRequestId + FinalRequestBoundaryId | 必须标识跨越可信交接边界的实际不可变请求 |
| Managed region | ManagedRegion ID/revision/inventory + FULL 覆盖范围 | 必须是声明的 G 管理区域；不得包含不相关的提示词区域 |
| Permission | I PermissionEpoch + 授权决策/引用 | 在最终提交时必须是当前且已授权的；不得存在过期/有缺口的纪元 |
| Forget | 适用于所有源血缘的 D ForgetFenceCursor/Generation | 必须是当前的，且目标中不得包含受覆盖的源；仅由所有者进行不透明验证 |
| Content integrity | 确切的管理区域摘要 + 带版本的规范化/摘要配置 | 摘要必须匹配提取的管理区域；摘要本身不足以构成证明 |
| Capability | H CapabilityEpoch + 协商后的能力配置 | 必须匹配 Adapter 实例/会话和证明层级 |
| Final boundary | C 最终请求证明和 H 传输/完整性证据 | 证明最终不可变请求已提交，而不仅仅是准备好或已缓冲 |
| Anti-replay | ACK/证明身份、单调序列/nonce、时间戳和完整性证明 | 相同身份+摘要的重复项具有幂等性；相同身份+不同摘要则构成冲突 |

覆盖结果：
- **Full：** 每个目标条目和所需的管理区域组件都存在；所有证据行均通过验证。只有此结果映射为 Applied。
- **Partial：** 存在一个已识别的子集；记录精确覆盖范围，但不得设置 Applied。
- **Bypassed：** 推理未使用 Brain 管理区域，或通过非管理回退路径继续执行；不得设置 Applied。
- **Unknown：** 证据缺失、过期、矛盾、不可验证、离线或边界不可观测；不得设置 Applied。

Applied 仅证明在边界处包含了内容。它不证明模型注意到了内容、理解了内容、使用了内容、响应质量或行为遵从性。能力层级本身不能提升证据等级：如果无法证明满足 C 的最终边界谓词，则记录为 Partial/Bypassed/Unknown。

### 14.4 已经 Applied 的引用失效

Applied 是不可变的历史观察结果，而不是永久授权租约。当发生 Forget、Permission Revocation、Canonical Supersession、Scope Change 或能力/会话中断时：
- 将原始证明及其确切目标/请求/会话绑定保留为历史证据；
- 在当前用途投影中将其引用标记为 Invalidated，并记录触发因素、权威令牌和生效观察时间；
- 阻止旧 Applied 引用满足后续推理请求或当前投递要求；
- 对任何替代项，都要求新的 ContextVersion 以及新的 DeliveryAttempt/InferenceRequest/Applied 证据；
- 绝不改写历史，声称旧请求从未提交。

### 14.5 幂等性与提交不变量

- ChangeSet 幂等性以经过认证的 Principal + Context + 操作族 + key/保留窗口为作用域。相同 key/相同规范化载荷哈希返回原始结果和 TargetVersion；相同 key/不同哈希则为 IDEMPOTENCY_KEY_REUSE。
- Delivery ACK 幂等性以经过认证的 Adapter 实例 + DeliveryId + AttemptId + ACK 身份为作用域。相同身份/相同摘要返回先前结果；相同身份/不同摘要则构成冲突/安全信号。
- 重复 ACK 不会创建新的 Applied 记录，也不会改变当前指针。
- 每次成功提交的 ChangeSet 都使 Context head 前进一次。在默认且 Phase 1 强制的 **`STRICT_CAS_REJECT`** 模式（`max_retries = 0`，Issue `#4245`）下，过期的 `BaseVersion` 立即返回 `BASE_VERSION_MISMATCH`（`VERSION_CONFLICT`）并要求调用方重新读取/重新规划，零隐式合并；服务端有界不相交对账（`EXPLICIT_DISJOINT_RECONCILE`，`max_retries > 0`，见 `context-version-contract-convergence.md` Commit 1 §4 中的 `RECONCILE_CONFLICT_RETRY`）严格仅限显式选择加入（默认禁用），且必须满足形式化槽位不相交 `D_head ⊥ D_req` 与 `ForgetFence` 未变化。
- 派生自规范内容的工件，其 G head/version 可见性转换仍受 D 的依赖注册和 PublishDerivedIfFenceCurrent 语义约束。**CV-48** — 物理事务/可恢复实现受 §13.3 作为从属约束进行治理：排序是规范性的且已 DECIDED，而物理实现仍然是一个实现符合性门禁，D 和 Storage/Consistency 必须（MUST）在启用公共可见性之前予以规定并独立证明。在该证明存在之前，必须私下暂存，不得发布/发送。§13.3 控制这种关系；本小节不将其重新表述为尚未解决的规范性选择。

### 14.6 ChangeSet 准入与事务完整性

准入和提交完整性是两项独立要求。通过入口准入不得（MUST NOT）被视为事务、版本图或投递状态完整或有效的证明。
- 在 `commit_change_set` 入口处，准入必须（MUST）在任何提交副作用发生之前，验证经过认证的 Principal 以及适用的 Context/操作权威性。该检查不得（MUST NOT）替代事务或版本图验证。Enforcement: **not yet enforced**。
- 在事务边界处，提交 ChangeSet 必须（MUST）以原子方式持久化已提交记录、不可变的 TargetVersion 及其父级关系，以及 Context-head 转换。失败或过期的提交不得（MUST NOT）留下部分提交状态。Enforcement: **not yet enforced**。
- 在投递状态机中，ACK 必须（MUST）根据经过认证的 Adapter 实例、DeliveryId、AttemptId 和 ACK 身份进行验证；ACK 处理必须（MUST）保持幂等性，并且不得（MUST NOT）自行创建新的 Applied 记录或推进 Context head。Enforcement: §14.5。

### 14.7 Phase 1 核心 MVCC 契约收敛（Issue #3010）

本小节冻结 `06-memory-context` 的最小完备 Phase 1 Local-first MVCC 契约，并与 `01-system-architecture/system-boundaries.md`、`03-memory-brain/commit-cursor-semantics.md`、`05-memory-runtime/working-set-and-cache.md` 及 `07-agent-integration/applied-evidence-contract.md` 严格对齐：

- **冻结的 SHA-256（`ContextSnapshotCanonicalization-V1`）：** 规范级 Canonicalization Profile 由 §14.7.1 冻结；传输/线格式编码仍为 CANDIDATE。摘要采用精确的域分离规范字节和已提交 Entry 顺序计算 SHA-256。已否决的无序 FNV-1a 草案继续保持 Superseded。Delta 应用 MUST 验证 `Exact Base Snapshot -> Apply Ordered Operations -> Exact Target Snapshot -> Recompute SHA-256`；G 快照摘要与 H/C 托管区域摘要保持为独立摘要域。
- **局部幂等键与可续期心跳租约：** 唯一逻辑幂等作用域收敛为 `(principal, context_id, operation_family, caller_key)`。禁止跨 Context 全局唯一索引 `(principal, caller_key)`（当前 `crates/memory-context/src/lib.rs` 中 `commit_change_set` 的跨 Context 键显式标注为 **NON_CONFORMANT**，待 Phase 2 crate 修复），允许不同会话/Context 独立使用局部递增键（如 `turn-001`）而不产生误拒；每次查询必须（MUST）先认证 Principal 并完成 `context_id` 授权校验，严禁跨 Context 泄露或串扰。进行中的预留采用 Storage 权威时钟控制的**可续期心跳租约**，绑定 `(owner_id, lease_id, reservation_epoch)`，具备有界初始租约与有界单次续租上限。仅当前未过期且精确匹配 `(owner_id, lease_id, reservation_epoch)` 的活跃 owner 可原子执行 heartbeat 续租、commit 或 abort；接管仅允许在租约过期后执行，并分配新 `owner_id`/`lease_id` 且递增 `reservation_epoch`。过期、被接管或已 abort 的陈旧 owner MUST never commit。续租 MUST NOT 重置 `outcome_recorded_at` 或 `committed_outcome_recorded_at` 保留时间锚点。Lease 等待必须有界并 fail-closed；最大等待时间、重试预算、初始/最大退避、乘数和 jitter 是 §14.7.3 定义的实现可配置 CANDIDATE 参数。耗尽预算时返回冲突/重试错误，绝不返回未提交快照。
- **环境依赖 Fail-Closed 判定谓词（`EnvMatchFailClosed`）：** 所有 Context 读、规划、提交、快照/增量重放与投递准入必须（MUST）基于完整类型化环境身份（`tenant_id`、`workspace_id`、`environment_id`、`security_tier`）校验 `caller_env_ref == context.environment_ref`。环境绑定缺失、不匹配或不可验证时一律 fail-closed 拒绝（`ENVIRONMENT_MISMATCH` / `ENVIRONMENT_UNVERIFIED`），禁止降级放行或跨环境复用。
- **显式提交不变量：** 除 Genesis 为唯一无 Parent 例外，每次提交必须（MUST）原子强制 `Parent.context_id == Child.context_id`、`Child.sequence == Parent.sequence + 1`，并执行 Entry 级 Scope 包含校验：`context.effective_scope ⊆ entry.scope_refs`；校验必须（MUST）基于完整类型化身份的规范 `ScopeRef`（严禁字符串前缀匹配）。
- **Scope 来源与 V1 绑定：** `ContextCandidate.scope_refs` 是准入阶段从 `memory_version_id` 精确标识的不可变规范 `MemoryVersion` 中相关 Claim 所携带的 ScopeRef 解析得到的投影；调用方提供的 Scope 标签/提示及可变 `Memory` 记录均不具权威性。准入阶段必须（MUST）针对该固定版本解析并校验这些引用；提交阶段必须（MUST）按同一 `memory_version_id` 重新解析，并验证候选投影未发生变化。已提交的 `ContextEntryVersion` 通过既有 `memory_version_id` 绑定该不可变来源；冻结的 V1 16 字段结构有意不内联 `scope_refs`。读取方/协调方必须（MUST）解析同一固定 `MemoryVersion` 以恢复 Entry Scope 集合，然后再执行 `context.effective_scope ⊆ entry.scope_refs`。将 `scope_refs` 加入序列化/规范化 Entry 会改变 V1 profile，严格禁止；任何此类结构变更都必须另行版本化（例如 V2），不得静默修改 V1。
- **统一 `ContextReadFence`：** 类型化 fence 为 `ContextReadFence { consistency_mode, context_id, context_session_id, session_generation, min_context_sequence, commit_receipt_ref, permission_epoch, forget_fence_cursor }`；RYW 必须提供 `commit_receipt_ref`，`min_context_sequence` 必须从已验证回执派生。已认证 Session 身份、原子 Session `MonotonicReads` high-water 模型及 fail-closed 规则由 §14.7.2 规范性定义。I `permission_epoch` 与 D `forget_fence_cursor` 仍分别验证为不透明值；禁止跨权威 cursor 比较、算术或合并。
- **截断状态标记：** 每个渲染的上下文区域或内容片段必须绑定显式状态标记：`FULL`（完整内容；满足其他 C/H/I/D 证据条件时允许 Full Applied）、`COMPACTED`（保真压缩表示；不自动等同于 `FULL`）、`TRUNCATED`（内容被截断；禁止 Full Applied）或 `OMITTED`（内容未提供/省略；禁止 Full Applied）。不得（MUST NOT）仅以单一全局布尔值掩盖局部截断。
- **Local-first 与 Phase 2 边界：** Local-first 持久化仅确立 Stored/Materialized 状态，不构成 Applied 或绕过 D/I 权威；离线或无法验证最新 D/I 权威时，暂存内容保持私有/隔离且不可对外服务。未实现的高级规划能力——**Requirement Graph**、**Overflow Planner** 与 **Compact 保真优化器**——明确划归 **Phase 2**。

#### 14.7.1 冻结的 `ContextSnapshotCanonicalization-V1` 字节规范

`ContextSnapshotCanonicalization-V1` 是**规范级 Canonicalization Profile**，不是传输格式。每个摘要 MUST 持久化 Profile 标识。**Transport/Wire Encoding**（JSON、CBOR、protobuf 等）仍是实现级 `CANDIDATE`；解码器 MUST 构造下述精确类型模型，不同传输表示 MUST 产生完全相同的规范字节。不得直接哈希传输字节或序列化器输出。

**权威架构类型模型。** 本纯架构规范是规范快照字段模型（`ContextVersion`、`ContextEntryVersion`、`CanonicalWatermark`、`ContextBudgetSummary`、`ContextTier`、`EntryState`、`ContextVersionId`、`ChangeSetId`、`OpaqueId`、`ActorRef`、`TimeValue`、`TemporalRef`）的唯一规范权威；任何下游实现（含 `crates/memory-context` 与 `crates/memory-domain` 中的历史 Rust 原型）均须遵循本规范，不得反向作为规范权威。规范 Snapshot 是一个摘要投影：为避免自引用，排除 `ContextVersion.snapshot_ref` 与 `ContextVersion.snapshot_hash`，并将已提交的 `entries` Vec 作为最后一个字段。因此投影共 15 个字段。Rust `ContextEntryVersion` **实际只有 16 个字段，而不是 28 个**；旧 28 名称设计投影不再代表 Rust 类型（具体名称对照见下文）。

字节流必须以精确 ASCII 域分离前缀 `ContextSnapshotCanonicalization-V1` 开始，随后恰好一个 LF 字节（`0x0a`）；禁止 BOM、NUL、CR 或额外前缀。该摘要域与 `agent-integration/managed-region/v1+sha-256` 和 `agent-integration/applied-attestation/v1` 不同；不得跨域替换或拼接前缀/摘要。摘要为此前缀与 Snapshot 对象字节的 SHA-256。存储格式必须严格为 `sha256:` 加 64 位小写十六进制。摘要不能替代可信签发方、签名、授权、提交回执或 currentness 验证。

**SSOT-2 分层职责分离裁决（`Issue #4243`）：** `ContextSnapshotCanonicalization-V1`（下文 31 槽位二进制帧及其 819 字节固定测试向量 `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a`）冻结为 **Phase 1 唯一 Local-First MVCC 快照完整性摘要**（`ContextVersion.snapshot_hash`）。MVCC 读取与回退上的遗忘围栏（Forget-fence）强制校验通过 `ContextReadFence.forget_fence_cursor`（§14.7.2）独立承载；V1 31 槽位布局与 819 字节测试向量保持不可变。`06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`（`CM18-05` §3）中的 `aimba-ctx-snap-sha256-jcs-v1` 严格限定于独立分层——**跨运行时增量回退与遗忘围栏投影摘要（`CANDIDATE / NON-GRADUATED`，直至 `GRAD-01..05` 全部通过）**。两套配置不得（MUST NOT）互相替代、互为别名或作等价比较；校验器必须（MUST）严格按显式 profile/`algorithm_id` 分派，对跨 profile 替换一律 Fail-Closed 拒绝。

### 强制执行与实现状态

**强制执行状态：尚未实施。**

本节定义规范性的 V1 快照规范化与摘要契约。当前 `memory-context` 实现尚未符合本契约。

**当前实现（旧版）：** 当前已发布的 `snapshot_hash` 实现按 `entry_id` 对条目排序，使用 `serde_json` 序列化排序后的集合，并计算 FNV-1a 64 位摘要。其输出和顺序语义不得（MUST NOT）被表述为或解释为符合规范的 V1 SHA-256 摘要。

**规范取代关系：** 旧版与顺序无关的 FNV-1a 行为，作为规范目标，已由本节规定的有序、域分离 SHA-256 V1 契约取代。此取代关系不表示运行时实现已经完成迁移。

**迁移要求：** 运行时迁移由 [`AID-2027-067`](../../../14-ai-development/work-items/AID-2027-067/manifest.yaml) 独立跟踪。该工作项涵盖规范字节编码器、域分离、已提交 Entry 的精确顺序、固定 V1 测试向量、兼容性处理，以及对断言顺序无关性的测试进行替换。该工作项分别跟踪实现与验证，不改变本文档规范性决策的性质。工作项的存在不表示运行时迁移已经启动、通过验证或获得验收。

**兼容性边界：** 在该迁移完成之前，使用方 MUST 区分现有旧版摘要与规范性 V1 摘要。本文不暗示两种摘要格式之间存在兼容性或等价关系。

**完成标准：** 只有当实现及其测试符合本节规定的全部规范性 V1 字节级要求后，才能将强制执行状态标记为已完成。

**类型标签与标量编码（所有长度/计数均为大端无符号 64 位）：**

| 标签 | 类型 | 规范载荷 |
|---|---|---|
| `0x00` | Null | 无载荷 |
| `0x01` | String | UTF-8 字节长度 `u64`，随后为原始 UTF-8 字节 |
| `0x02` | 有符号整数 | 8 字节大端二进制补码 `i64` |
| `0x03` | 无符号整数 | 8 字节大端 `u64` |
| `0x04` / `0x05` | Boolean false / true | 无载荷 |
| `0x06` | Array | 元素数 `u64`，随后按顺序递归编码 |
| `0x07` | Map | 成员数 `u64`；每个键为 UTF-8 长度 `u64` + 原始键字节 + 类型化值；键必须唯一，并按原始 UTF-8 字节无符号字典序排序 |

对象标记：`0x53` Snapshot、`0x45` Entry、`0x57` CanonicalWatermark、`0x41` ActorRef、`0x42` ContextBudgetSummary、`0x54` TemporalRef。对象编码为标记 + 大端 `u16` 字段数 + 按表中固定顺序排列的字段槽。每个槽以 presence 字节 `0x01` 开始，随后是类型化值。**V1 中这些 Rust struct 的每个字段槽都必须存在。** `Option<T>::None` 编码为已存在的槽（`0x01`）后跟 Null（`0x00`），不能等同于缺失槽。presence `0x00` 在 framing 层用于区分缺失字段与显式 null，但对 V1 的任何 struct 字段都非法。未知、重复、缺失或类型错误字段 MUST 被拒绝。

**Snapshot 对象（`0x53`，恰好 15 个字段；固定顺序及权威 Rust 类型）：**

| # | 字段 | Rust 类型 | V1 值编码 | Presence / 可空性 |
|---:|---|---|---|---|
| 1 | `context_id` | `OpaqueId`（String newtype） | `0x01` String | 必需、非空 |
| 2 | `context_version_id` | `ContextVersionId`（String newtype） | `0x01` String | 必需、非空 |
| 3 | `sequence` | `u64` | `0x03` u64 | 必需、非空 |
| 4 | `parent_version_id` | `Option<ContextVersionId>` | `0x00` Null 或 `0x01` String | 槽必需；值可空 |
| 5 | `schema_version` | `String` | `0x01` String | 必需、非空 |
| 6 | `scope_fingerprint` | `String` | `0x01` String | 必需、非空 |
| 7 | `canonical_watermarks` | `Vec<CanonicalWatermark>` | `0x06` Array，元素为 `0x57` 对象 | 必需、非空；保持 Vec 顺序 |
| 8 | `policy_epoch` | `u64` | `0x03` 无符号 64 位 | 必需、非空 |
| 9 | `committed_change_set_id` | `ChangeSetId`（String newtype） | `0x01` String | 必需、非空 |
| 10 | `committed_at` | `String` | `0x01` String | 必需、非空 |
| 11 | `actor_ref` | `ActorRef` | `0x41` 对象：`actor_id: OpaqueId` String | 必需、非空 |
| 12 | `reason` | `String` | `0x01` String | 必需、非空 |
| 13 | `entry_count` | `usize`，规范化为 `u64` | `0x03` u64 | 必需；必须（MUST）可表示为 `u64` |
| 14 | `budget_summary` | `ContextBudgetSummary` | `0x42` 对象：`entry_count: usize`、`rendered_bytes: usize`，均规范化为 `0x03` u64 | 必需、非空；两值均须（MUST）可表示为 `u64` |
| 15 | `entries` | 已提交的 `Vec<ContextEntryVersion>` | `0x06` Array，元素为 `0x45` 对象 | 必需、非空；严格保持已提交 Vec 顺序 |

`ContextVersion.snapshot_ref` 与 `ContextVersion.snapshot_hash` 被有意排除在规范投影之外；它们是外部定位符/摘要字段，纳入任一字段都会产生自引用。除此之外，不省略任何 `ContextVersion` 字段。

**Entry 对象（`0x45`，恰好 16 个字段；固定顺序及权威 `ContextEntryVersion` 类型）：**

| # | 字段 | Rust 类型 | V1 值编码 | Presence / 可空性 |
|---:|---|---|---|---|
| 1 | `entry_id` | `OpaqueId` | `0x01` String | 必需、非空 |
| 2 | `memory_id` | `OpaqueId` | `0x01` String | 必需、非空 |
| 3 | `memory_version_id` | `OpaqueId` | `0x01` String | 必需、非空 |
| 4 | `revision` | `u64` | `0x03` u64 | 必需、非空 |
| 5 | `state` | `EntryState` 枚举 | `0x01` String：`Active`、`Retracted`、`Superseded`、`Expired` | 必需、非空 |
| 6 | `tier` | `ContextTier` 枚举 | `0x01` String：`P0`、`P1`、`P2`、`P3` | 必需、非空 |
| 7 | `priority` | `i32` | `0x02` 有符号 `i64`，从 `i32` 符号扩展 | 必需、非空 |
| 8 | `activation_reason` | `String` | `0x01` String | 必需、非空 |
| 9 | `rendered_content` | `String` | `0x01` String | 必需、非空 |
| 10 | `source_refs` | `Vec<OpaqueId>` | `0x06` String 数组 | 必需、非空；保持 Vec 顺序 |
| 11 | `evidence_refs` | `Vec<OpaqueId>` | `0x06` String 数组 | 必需、非空；保持 Vec 顺序 |
| 12 | `epistemic_qualifiers` | `Vec<String>` | `0x06` String 数组 | 必需、非空；保持 Vec 顺序 |
| 13 | `content_hash` | `String` | `0x01` String | 必需、非空 |
| 14 | `rendered_bytes` | `usize`，规范化为 `u64` | `0x03` u64 | 必需；必须（MUST）可表示为 `u64` |
| 15 | `valid_time` | `Option<TimeValue>` | Null 或 `TimeValue` Map（`0x07`） | 槽必需；值可空 |
| 16 | `temporal_ref` | `Option<TemporalRef>` | Null 或 `0x54` 对象 | 槽必需；值可空 |

**嵌套对象与枚举布局：** `CanonicalWatermark`（`0x57`）恰好依次包含 `source: String`、`partition: String`、`revision: u64`。`canonical_watermarks` Vec 必须（MUST）保持已提交顺序；`validate_watermarks` 会拒绝空白 source/partition 及重复 `(source, partition)`，但不会排序。`ActorRef`（`0x41`）恰好包含 `actor_id: OpaqueId`（String）。`ContextBudgetSummary`（`0x42`）恰好包含 `entry_count: usize`、`rendered_bytes: usize`（规范编码均为 `u64`）。`TemporalRef`（`0x54`）恰好按顺序包含 `occurred_at: TimeValue`、`valid_time: TimeValue`。`TimeValue` 是仅含一个成员的 Map：`Instant` -> String；`Interval` -> 含 `end`、`start` 两个成员的 Map（按原始 UTF-8 键顺序），值均为 String；`Unknown` -> Null。`EntryState` 与 `ContextTier` 使用精确 Rust variant 名称作为 String，不使用序号。`OpaqueId`、`ContextVersionId`、`ChangeSetId` 都是 String newtype。`usize` 必须范围检查并规范化为无符号 64 位，以保证跨架构 Profile 一致；`i32 priority` 符号扩展为 `i64`。这些 struct 不含浮点或布尔字段。所有数组严格保持 Vec 顺序；尤其不得对 `entries` 或 `canonical_watermarks` 排序。仅 Map 按原始 UTF-8 键字节排序。 字符串 MUST 是有效 UTF-8，并按原始字节参与哈希。V1 不执行任何 Unicode 规范化：禁止 NFC/NFD 转换、大小写折叠、trim、空白改写或换行转换。无效 UTF-8、整数溢出、重复 Map 键或声明的 entry_count 与实际 Entry 数量不一致时 MUST fail-closed。

**全部 28 个已废弃 Entry 投影名称的对照矩阵：** 这是一个包含 28 行的处置矩阵，并不表示 Rust 模型具有 28 个 Entry 字段槽。每个历史名称均映射到其权威 Rust 来源及 V1 编码；不存在对应字段的名称明确标记为不编码。规范 V1 投影仍严格为 15 个 Snapshot 字段加上实际 `ContextEntryVersion` 的 16 个字段（共 31 个槽位）。不得合成不存在的字段。

| # | 已废弃投影名称 | 权威 Rust 来源 / 处置 | Rust 类型 | V1 标签 / 编码 | Presence / 可空性 |
|---:|---|---|---|---|---|
| 1 | `entry_id` | `ContextEntryVersion.entry_id` | `OpaqueId` | `0x01` String | 必需、非空 |
| 2 | `context_id` | Snapshot 字段 `ContextVersion.context_id`（#1）；不是 Entry 槽位 | `OpaqueId` | Snapshot 层 `0x01` String；不在 Entry 中重复 | Snapshot 层必需、非空 |
| 3 | `memory_id` | `ContextEntryVersion.memory_id` | `OpaqueId` | `0x01` String | 必需、非空 |
| 4 | `memory_version` | 实际字段改名为 `ContextEntryVersion.memory_version_id` | `OpaqueId` | `0x01` String | 必需、非空 |
| 5 | `rendering_ref` | 无对应 Rust 字段；`rendered_content` 是内容而非引用 | — | 不编码 | 不是字段槽；不适用 Null |
| 6 | `projection_schema_version` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 7 | `tier` | `ContextEntryVersion.tier` | `ContextTier` 枚举（`P0`–`P3`） | `0x01` String，使用精确 variant 名称 | 必需、非空 |
| 8 | `priority` | `ContextEntryVersion.priority` | `i32` | `0x02` 有符号 `i64`，由 `i32` 符号扩展 | 必需、非空 |
| 9 | `position` | 有序 Snapshot `entries` Vec 中的隐式索引；不是结构体字段 | — | 无独立标签或槽位；由数组顺序表达 | 隐式、不可空 |
| 10 | `activation_reason` | `ContextEntryVersion.activation_reason` | `String` | `0x01` String | 必需、非空 |
| 11 | `activation_correlation_refs` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 12 | `epistemic_status` | 无对应字段；`epistemic_qualifiers` 是 Vec，不是状态枚举 | — | 不编码 | 不是字段槽；不适用 Null |
| 13 | `lifecycle_state` | 无独立字段；不得重复或重新解释 `state` | — | 不作为独立值编码 | 不是字段槽；不适用 Null |
| 14 | `trust` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 15 | `classification` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 16 | `source_refs` | `ContextEntryVersion.source_refs` | `Vec<OpaqueId>` | `0x06` Array，元素为 `0x01` String；保持 Vec 顺序 | 必需、非空 |
| 17 | `evidence_refs` | `ContextEntryVersion.evidence_refs` | `Vec<OpaqueId>` | `0x06` Array，元素为 `0x01` String；保持 Vec 顺序 | 必需、非空 |
| 18 | `content_hash` | `ContextEntryVersion.content_hash` | `String` | `0x01` String | 必需、非空 |
| 19 | `token_estimate` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 20 | `byte_size` | 无等价字段；`rendered_bytes` 衡量 rendered-content UTF-8 字节数，MUST NOT 改名为 `byte_size` | — | 不以此历史名称编码 | 不是字段槽；不适用 Null |
| 21 | `activated_at` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 22 | `expires_at` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 23 | `valid_time` | `ContextEntryVersion.valid_time` | `Option<TimeValue>` | `0x00` Null 或按 `TimeValue` 布局编码的 `0x07` Map | 槽必需；值可空；`None` 编码为显式 Null |
| 24 | `entry_revision` | 实际字段改名为 `ContextEntryVersion.revision` | `u64` | `0x03` 无符号 64 位整数 | 必需、非空 |
| 25 | `created_by_change_set_id` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 26 | `last_changed_by_change_set_id` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |
| 27 | `entry_state` | `ContextEntryVersion.state`（唯一持久化 Entry 状态） | `EntryState` 枚举（`Active`、`Retracted`、`Superseded`、`Expired`） | `0x01` String，使用精确 variant 名称 | 必需、非空 |
| 28 | `invalidation_reason` | 无对应 Rust 字段 | — | 不编码 | 不是字段槽；不适用 Null |

因此，已废弃的 28 名称投影不是有效的 Rust-backed V1 Entry 结构。旧投影遗漏的七个实际 Rust 字段为 `memory_version_id`、`revision`、`state`、`rendered_content`、`epistemic_qualifiers`、`rendered_bytes` 和 `temporal_ref`；它们已由上方权威 16 字段 Entry 矩阵覆盖。明确标记为“不编码”的字段 MUST NOT 被虚构、猜测类型或纳入规范字节流。

**固定测试向量（一个 Rust 类型合法的 Entry；精确字节）：** Snapshot 值为 `context_id="ctx-α"`、`context_version_id="ver-1"`、`sequence=1`、`parent_version_id=None`、`schema_version="context-v1"`、`scope_fingerprint="scope-1"`、`canonical_watermarks=[{source:"zeta",partition:"p0",revision:3},{source:"alpha",partition:"p1",revision:4}]`（刻意不排序，必须保留 Vec 顺序）、`policy_epoch=9`、`committed_change_set_id="cs-1"`、`committed_at="2026-12-08T00:00:00Z"`、`actor_ref={actor_id:"actor-1"}`、`reason="test"`、`entry_count=1`、`budget_summary={entry_count:1,rendered_bytes:5}`。单个 Entry 为 `{entry_id:"entry-1",memory_id:"mem-1",memory_version_id:"mv-1",revision:1,state:Active,tier:P1,priority:-2,activation_reason:"test",rendered_content:"hello",source_refs:["src-1"],evidence_refs:[],epistemic_qualifiers:["observed"],content_hash:"sha256:2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",rendered_bytes:5,valid_time:Some(Instant("2026-12-01T00:00:00Z")),temporal_ref:Some({occurred_at:Unknown,valid_time:Interval{start:"2026-12-01T00:00:00Z",end:"2026-12-02T00:00:00Z"}})}`。字符串 `hello` 的 UTF-8 载荷为 5 字节；`content_hash` 按 `content_hash_for()` 要求为 `sha256:2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824`。15 个 Snapshot 与 16 个 Entry 字段槽全部存在；`parent_version_id` 编码为显式 Null。Genesis Snapshot 是第一个已提交的 ContextVersion（`sequence=1`、`parent_version_id=None`）；提交前的空 `ContextHead` 为 `(version=None, sequence=0)`。包含域前缀的完整输入共 819 字节：

```text
436f6e74657874536e617073686f7443616e6f6e6963616c697a6174696f6e2d56310a53000f010100000000000000066374782dceb1010100000000000000057665722d310103000000000000000101000101000000000000000a636f6e746578742d76310101000000000000000773636f70652d3101060000000000000002570003010100000000000000047a6574610101000000000000000270300103000000000000000357000301010000000000000005616c70686101010000000000000002703101030000000000000004010300000000000000090101000000000000000463732d3101010000000000000014323032362d31322d30385430303a30303a30305a01410001010100000000000000076163746f722d310101000000000000000474657374010300000000000000010142000201030000000000000001010300000000000000050106000000000000000145001001010000000000000007656e7472792d31010100000000000000056d656d2d31010100000000000000046d762d3101030000000000000001010100000000000000064163746976650101000000000000000250310102fffffffffffffffe01010000000000000004746573740101000000000000000568656c6c6f010600000000000000010100000000000000057372632d3101060000000000000000010600000000000000010100000000000000086f62736572766564010100000000000000477368613235363a3263663234646261356662306133306532366538336232616335623965323965316231363165356331666137343235653733303433333632393338623938323401030000000000000005010700000000000000010000000000000007496e7374616e74010000000000000014323032362d31322d30315430303a30303a30305a01540002010700000000000000010000000000000007556e6b6e6f776e00010700000000000000010000000000000008496e74657276616c0700000000000000020000000000000003656e64010000000000000014323032362d31322d30325430303a30303a30305a00000000000000057374617274010000000000000014323032362d31322d30315430303a30303a30305a
```

在 `vm-43-ubuntu` 上用 Python `hashlib.sha256(bytes.fromhex(hex_input)).hexdigest()` 实算得到 `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a`（64 位小写 hex）。该向量包含 Array `0x06` 类型的 `canonical_watermarks`、无符号 `u64` / `0x03` 类型的 `policy_epoch`、全部 Snapshot 字段槽、全部 16 个 Entry 字段槽及上述 Rust 嵌套类型。

**版本演进：** V1 字段集合、顺序、对象标记、类型标签、整数位宽、枚举标签、null/presence 规则、域前缀、UTF-8 处理及数组/Map 规则均不可变。任何语义或字节变化都必须使用独立的 `ContextSnapshotCanonicalization-V2` 和新域前缀。V2 MUST NOT 重写、重新标记或使 V1 历史失效。读取方 MUST 按存储的 Profile ID 选择验证器，保留历史快照的精确 V1 验证能力，并拒绝未知 Profile；禁止猜测 Profile、静默降级或用 V2 重算 V1 字节。
#### 14.7.2 可信 `ContextReadFence` 与 Session `MonotonicReads`

`ContextReadFence` 是权威一致性请求，不是客户端断言。`RYW` MUST 携带权威 G 提交边界签发的不透明 `commit_receipt_ref`。可信回执至少绑定 `receipt_id`、issuer/key ID、已认证 `principal_id`、`context_id`、`context_session_id`、`session_generation`、`context_version_id`、已提交 `sequence`、`committed_change_set_id` 和提交结果，并由可信签发方签名或等效完整性机制认证。G MUST 验证签发者/签名、提交结果、撤销/当前性规则和请求绑定；`min_context_sequence` 只能从已验证回执的 sequence 派生。客户端自报 cursor/sequence/version ID 或未验证回执对象绝非证明，MUST NOT 满足 RYW。缺失、伪造、过期、不匹配或无法验证的回执必须（MUST）拒绝该回执。

对于每次 RYW 读取，G MUST 在返回候选版本之前，将已验证回执作为实际权威候选 `ContextVersion` 的强制下界栅栏。G MUST 首先验证 `commit_receipt_ref`，并从中提取经过认证的 `context_id`、已提交的 `context_version_id` 和已提交的 `sequence`，作为 `min_context_sequence`；随后 MUST 解析并验证候选版本权威记录中的 `context_id`、`version_id` 和 `sequence`，包括三者之间的一致性。候选版本 MUST 属于回执绑定的 `context_id`，且 MUST 满足 `candidate.sequence >= min_context_sequence`。当 `candidate.sequence == min_context_sequence` 时，`candidate.version_id` MUST 与回执绑定的已提交 `context_version_id` 完全一致。当 `candidate.sequence > min_context_sequence` 时，只有在同一 Context 内权威验证候选版本自身的身份和 sequence 后才具备返回资格；回执绑定的 version ID 不得授权替换为其他 Context 或内部字段不一致的版本。候选版本低于下界、Context/version/sequence 任一不匹配，或无法完成回执/候选版本的权威验证时，MUST fail-closed：G MUST 拒绝读取，MUST NOT 返回较旧候选、缓存快照或任何回退快照。

RYW 下界的验收场景具有规范效力：
- **`candidate.sequence < min_context_sequence`：** 拒绝；绝不返回较旧快照。
- **`candidate.sequence == min_context_sequence`：** 仅当 `candidate.context_id` 与回执匹配，且 `candidate.version_id` 与回执绑定的 `context_version_id` 完全一致时允许；否则拒绝。
- **`candidate.sequence > min_context_sequence`：** 仅当权威验证候选版本的 `context_id`、`version_id` 和 `sequence`，且 Context 与回执一致时允许。

Context Session 身份为可信 Runtime/H 签发并由 I 授权的元组 `(tenant_id, principal_id, context_id, context_session_id, session_generation)`，不得由任意请求字段自报。它遵循 `05-memory-runtime/working-set-and-cache.md` §6 每 Runtime Session 独立命名空间边界；Agent、Agent Instance、Task、Session、Environment 之间不得隐式共享。新的 session generation 建立新命名空间；Session 关闭时退役其命名空间和 high-water 状态。

对于 `MonotonicReads`，G MUST 按完整 Session 身份维护权威 high-water 记录，至少包含 `(high_water_sequence, high_water_context_version_id, updated_at)`。该水位仅是 G 的逐 Context sequence，绝不（MUST NOT）与 I `PermissionEpoch` 或 D `ForgetFenceCursor` 比较、合并或替代。每次读取 MUST 验证 Session/Context 授权，通过 I 验证 permission epoch、通过 D 验证 Forget fence，并读取权威的不可变 ContextVersion。G MUST 在单个线性化事务/临界区内锁定或 CAS high-water：候选 sequence 低于现有水位则拒绝；否则原子推进到 `max(existing, candidate)` 并绑定精确 version ID。除非该事务成功提交，否则 MUST NOT 返回快照。并发读取因此会在同一 Session 键上串行化；CAS 竞争失败者 MUST 在有限预算内重读/重试，且 MUST 保证绝不返回更低 sequence。Session generation 不符、Context 未授权或 version ID/sequence 不一致均硬拒绝。

**Fail-closed：** 无法验证提交回执、建立可信 Session 身份、读取/原子推进 high-water 或获得 I/D 权威验证时，MUST 拒绝读取，MUST NOT 返回缓存、陈旧、未验证或低水位快照。RYW 和 MonotonicReads 均不得降级服务；禁止跨权威 cursor 算术或合并。

#### 14.7.3 有界 Lease 等待策略（参数为 CANDIDATE）

Lease 等待始终有界并 fail-closed。`max_wait_duration`、`retry_budget`、`initial_backoff`、`backoff_multiplier`、`max_backoff` 和 jitter 策略是实现可配置的 CANDIDATE 参数，而非跨实现语义常量。实现 MUST 设置有限值，同时执行时间截止和尝试次数预算；退避/jitter MUST 保持在配置的最大值以内。任一预算耗尽 MUST 返回冲突/可重试错误（例如 `LEASE_WAIT_TIMEOUT`），MUST NOT 返回未提交快照、报告成功、绕过 Lease 或削弱 owner/epoch fencing。具体参数可因部署而异，但 fail-closed 上界不可移除。
