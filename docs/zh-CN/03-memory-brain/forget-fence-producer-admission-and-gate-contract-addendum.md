---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-123/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Issue #3376 拟议规范性架构增补目标；合入并通过 Owner 批准前非最终 SSOT；不宣称运行时实现或 CI 已执行。"
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "D-E closed-world producer inventory seal, work admission linearization, lease/DLQ fence guard, transitive dependency closure, and typed D/I publication gate addendum"
    canonical_scope_id: "memory-brain/forget-fence-producer-admission-and-gate-contract-addendum"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
      - "closed-world-inventory"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/forget-fence-producer-admission-and-gate-contract-addendum.md"
    en: "docs/en/03-memory-brain/forget-fence-producer-admission-and-gate-contract-addendum.md"
    zh-CN: null
---
# 遗忘栅栏生产者准入、线性化与发布门禁增补规范

- 状态：**Under-Review / Non-Canonical 镜像**（Issue #3376 拟议规范性架构目标；待 Owner 批准；不宣称运行时实现或 CI 已执行）。
- 源规范：[规范性原文](../../../03-memory-brain/forget-fence-producer-admission-and-gate-contract-addendum.md)
- 源版本：dd1fd9f0b31eaf2b110522ac8fc91d9199b45054
- 范围：对 [forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md) 的零碰撞增补；零触碰 `#3050` 锁定文件、`INDEX.md` 或 `crates/**`，并严格遵守 24 条规范不变量（`I-01..I-24`）。

## 1. 权威边界与 RFC 2119 规范约定

Owner D 负责规范 `ForgetFence`、`ProducerRegistry`、屏障账本、依赖清单与发布门禁语义；Owner E 负责编译器工作/尝试/租约/重试/DLQ 执行；Owner I 负责 `PermissionEpoch`、授权决策、防回滚 Witness 与全局 Forget 完备性。Owner A–I 之外无第十 Owner。关键词 `必须`（`MUST`）、`不得`（`MUST NOT`）、`须`（`SHALL`）、`应当`（`SHOULD`）与 `可以`（`MAY`）遵循 RFC 2119。本规范不得解释为宣称运行时已实现或测试已执行。

## 2. 六组跨权威契约（FFG-AG-01）

| 契约 | 必填强类型字段 | 规范收口与 Fail-Closed 规则 |
|---|---|---|
| `ClosedWorldProducerInventorySeal` | `seal_id`、`inventory_epoch`（Owner I `ProducerDomainInventoryEpoch`）、`owner_d_registry_version`、`owner_i_inventory_digest`、`owner_a_reconciliation_ref`、`registered_domains[]`、`unregistered_or_unknown_domain_count`、`registration_policy=ZERO_AUTO_REGISTRATION`、`staging_isolation=PRIVATE_NAMESPACE_ENFORCED` | D/I/A 三方闭世界对账必须将 `inventory_epoch` 严格绑定至 Owner I `ProducerDomainInventoryEpoch`（全局域目录；不得与 Owner D `ProducerRegistrationHighWater` / `WorkItemBarrier` 互换）并强制 `unregistered_or_unknown_domain_count == 0`。未知、未注册或禁用类不得自动注册或准入工作。未提交产物必须保留于 `PRIVATE_NAMESPACE_ENFORCED`。任何缺失域或过期 epoch 必须按 `BLOCKED_REGISTRY_INCOMPLETE` Fail-Closed。 |
| `AuthoritySerializationAnchor` | `anchor_id`、`authority_scope`、`target_lineage_digest`、`op_kind (REGISTER_PRODUCER_WORK \| INSTALL_FORGET_FENCE)`、`serialization_order_token`、`work_seq`、`fence_generation`、`captured_high_water`（Owner D `ProducerRegistrationHighWater`）、`outcome (WORK_PRECEDES_FENCE \| FENCE_PRECEDES_WORK)` | `RegisterProducerWork` 与 `InstallForgetFence` 必须在同一线性化定序域串行；`captured_high_water` 必须严格绑定至 Owner D `ProducerRegistrationHighWater`（单次 ForgetOperation 准入工作账本；不得与 Owner I `ProducerDomainInventoryEpoch`、`FenceGeneration` 或 `PermissionEpoch` 互换）。`WORK_PRECEDES_FENCE` 下 `work_seq <= captured_high_water` 且工作必须纳入不可变屏障。`FENCE_PRECEDES_WORK` 下普通工作必须返回 `REJECTED_FENCED`（`CLEANUP_ONLY` 可以在无普通发布能力下运行）。无法证明顺序时必须返回 `IN_FLIGHT_UNKNOWN` 并保持 `PRIVATE_STAGED_ONLY`。 |
| `IdempotentResolutionEnvelope` | `idempotency_key`、`canonical_request_digest`、`resolution_state (COMMITTED_RECEIPT \| IN_FLIGHT_UNKNOWN \| ABSENT \| IDEMPOTENCY_CONFLICT)`、`authoritative_receipt_ref`、`observed_snapshot_cursor` | 所有重试与超时恢复必须显式返回四态之一。同键同摘要必须返回原回执；同键异摘要必须返回 `IDEMPOTENCY_CONFLICT`。权威侧不得将 `IN_FLIGHT_UNKNOWN` 或超时折叠为 `ABSENT`；调用方收到 `IN_FLIGHT_UNKNOWN` 时必须维持 Fail-Closed 且不得签发新键。 |
| `LeaseAndDlqFenceGuard` | `work_item_id`、`attempt_id`、`lease_id`、`lease_epoch`、`dlq_state (ACTIVE \| LEASE_EXPIRED \| DLQ_PARKED \| REPLAYING \| TERMINAL)`、`no_further_publication_proof_ref`、`barrier_membership (OPEN \| CLOSED)` | `LEASE_EXPIRED` 与 `DLQ_PARKED` 不得闭合 Forget Barrier。`lease_epoch` 必须严格单调递增；旧尝试必须在依赖、发布与终态边界被拒绝。仅当具备经核验的 `NoFurtherPublicationProof` 且全部输出对账完成时，工作项才可以转入 `TERMINAL` 并核销屏障。 |
| `DependencyRegistrationReceipt` | `dependency_registration_id`、`derived_artifact_ref`、`work_item_id`、`derivation_run_id`、`direct_parent_refs[]`、`transitive_lineage_digest`、`declared_edge_count`、`committed_edge_count`、`visibility_stage=PRIVATE_STAGED_ONLY` | 传递闭包注册必须原子强制 `declared_edge_count == committed_edge_count >= 1`。在全部直接与传递边持久化提交前，产物必须保持 `PRIVATE_STAGED_ONLY` 且不得暴露给任何索引、缓存或投递消费者。 |
| `PublicationReceipt` | `publication_operation_id`、`derived_artifact_ref`、`work_item_id`、`attempt_id`、`lease_epoch`、`dependency_receipt_ids[]`、`fence_evidence: TypedFenceEvidence`、`permission_evidence: TypedPermissionEvidence`、`visibility_commit_ref`、`disposition (PUBLISHED \| REJECTED_FENCED \| REJECTED_PERMISSION \| REJECTED_INCOMPLETE \| QUARANTINED)` | `TypedFenceEvidence`（Owner D：`forget_fence_cursor`、`fence_generation`、`ancestor_coverage_digest`）与 `TypedPermissionEvidence`（Owner I：`permission_epoch`、`authz_decision_ref`、`principal_scope_binding`）必须为独立且不可互换的封装类型。实现不得比较、转换、混用两者或以权限通过替代栅栏当前性证明。可见性切换必须与双校验原子线性化。 |

## 3. 确定性竞态与故障矩阵：FG-R01..FG-R22（FFG-AG-02）

| 编号 | 竞态 / 故障场景（主规范 §9 全覆盖） | 绑定契约 | 唯一确定性 Fail-Closed 预期结果 |
|---|---|---|---|
| `FG-R01` | `RegisterProducerWork` 与 `InstallForgetFence` 并发竞争（§9 #1） | `AuthoritySerializationAnchor` | 线性化为 `WORK_PRECEDES_FENCE` 时必须纳入开放屏障（`work_seq <= captured_high_water`）；线性化为 `FENCE_PRECEDES_WORK` 时必须返回 `REJECTED_FENCED`；顺序不可证明时必须返回 `IN_FLIGHT_UNKNOWN` 并保持 `PRIVATE_STAGED_ONLY`。 |
| `FG-R02` | 栅栏竞争下注册已提交，ACK 丢失并重试（§9 #2） | `IdempotentResolutionEnvelope`、`AuthoritySerializationAnchor` | 同键同摘要重试必须返回携带原已提交序号与处置结果的 `COMMITTED_RECEIPT`（不得创建新 `work_item_id`）；状态未决时必须返回 `IN_FLIGHT_UNKNOWN`。 |
| `FG-R03` | 依赖回执已持久化，发布前工作进程崩溃（§9 #3） | `DependencyRegistrationReceipt`、`IdempotentResolutionEnvelope` | 产物必须保持 `PRIVATE_STAGED_ONLY`；恢复必须按原 ID 解析并重验当前栅栏与权限。 |
| `FG-R04` | 发布已提交，ACK 丢失后调用方重试（§9 #4） | `IdempotentResolutionEnvelope`、`PublicationReceipt` | 相同 `publication_operation_id`/摘要必须返回原 `COMMITTED_RECEIPT`；可见性必须与已提交回执一次一致。 |
| `FG-R05` | 租约过期，旧工作进程恢复与新工作进程重试并发（§9 #5） | `LeaseAndDlqFenceGuard` | 屏障必须保持 `OPEN`；旧 `lease_epoch` 必须被拒绝；新尝试必须保留 `work_item_id` 并重验栅栏与权限。 |
| `FG-R06` | 工作项停驻 DLQ 后再次重放（§9 #6） | `LeaseAndDlqFenceGuard`、`PublicationReceipt` | `DLQ_PARKED` 不得闭合屏障；重放必须保留 `work_item_id`/血缘、递增 `attempt_id` 并重跑双门禁校验。 |
| `FG-R07` | 索引重建/回填重放历史暂存或已发布数据（§9 #7） | `DependencyRegistrationReceipt`、`PublicationReceipt` | 重建必须在重新校验 `TypedFenceEvidence` 与 `TypedPermissionEvidence` 后仅准入已提交 `PUBLISHED` 记录；受覆盖项必须被抑制。 |
| `FG-R08` | 产物在栅栏 `G` 暂存并注册依赖，发布前栅栏推进至 `G+1`（§9 #8） | `PublicationReceipt`、`AuthoritySerializationAnchor` | 最终门禁必须观测到 `G+1` 并返回 `REJECTED_FENCED` 且保持产物为 `PRIVATE_STAGED_ONLY`；暂存期 `G` 不得授权可见性。 |
| `FG-R09` | 准入观测 `PermissionEpoch P`，发布前 Owner I 撤销（§9 #9） | `PublicationReceipt` | 最终门禁必须返回 `REJECTED_PERMISSION`；产物必须保持私有；不得与 `fence_generation` 进行数值比较。 |
| `FG-R10` | `ProducerClass` 缺失、禁用或未知时尝试提交（§9 #10） | `ClosedWorldProducerInventorySeal` | 准入必须按 `ZERO_AUTO_REGISTRATION` 拒绝/隔离；盘点不完整必须阻断屏障闭合（`BLOCKED_REGISTRY_INCOMPLETE`）。 |
| `FG-R11` | 部分依赖回执（`committed_edge_count < declared_edge_count`）（§9 变体 1） | `DependencyRegistrationReceipt`、`PublicationReceipt` | 发布必须返回 `REJECTED_INCOMPLETE`；产物必须保持 `PRIVATE_STAGED_ONLY`。 |
| `FG-R12` | 同一幂等键复用但规范请求摘要不同（§9 变体 2） | `IdempotentResolutionEnvelope` | 权威侧必须返回 `IDEMPOTENCY_CONFLICT` 且不得篡改原回执或可见性状态。 |
| `FG-R13` | 准入或发布边界无法查询 `ForgetFence`（§9 变体 3） | `AuthoritySerializationAnchor`、`PublicationReceipt` | 查询不可用必须返回 `IN_FLIGHT_UNKNOWN` 并保持产物为 `PRIVATE_STAGED_ONLY`（严格区分于确定性 `REJECTED_FENCED`）；产物不得变为可见。 |
| `FG-R14` | `CompleteProducerWork` 提交终态成功但 ACK 丢失（§9 变体 4） | `IdempotentResolutionEnvelope`、`LeaseAndDlqFenceGuard` | 重试必须以同键同摘要解析 `COMMITTED_RECEIPT`；冲突终态摘要必须 Fail-Closed 且无静默降级。 |
| `FG-R15` | 先验屏障证明完成后发现迟到派生物（§9 变体 5） | `LeaseAndDlqFenceGuard`、`ClosedWorldProducerInventorySeal` | 产物必须立即隔离；先验屏障证明必须失效并重开审计对账。 |
| `FG-R16` | 同一血缘并发安装多个重叠 `ForgetFence`（§9 变体 6） | `AuthoritySerializationAnchor`、`PublicationReceipt` | 栅栏必须按严格单调 `fence_generation` 串行；发布门禁必须满足全部适用覆盖栅栏。 |
| `FG-R17` | 备份恢复重放包含过期工作/产物的旧快照（§9 变体 7） | `ClosedWorldProducerInventorySeal`、`PublicationReceipt` | 恢复状态必须以隔离态启动且在重新施加当前栅栏、Witness 与权限状态前不得对外服务。 |
| `FG-R18` | 发布可见性 CAS 与并发状态变更发生冲突（§9 变体 8） | `PublicationReceipt`、`IdempotentResolutionEnvelope` | 冲突 CAS 必须中止可见性切换、保持产物私有并通过 `IdempotentResolutionEnvelope` 解析状态而不得签发新键。 |
| `FG-R19` | 最终发布门禁查询 Owner I 权限决策超时（§9 变体 9） | `PublicationReceipt`、`IdempotentResolutionEnvelope` | 超时不得折叠为允许、`ABSENT` 或确定性 `REJECTED_PERMISSION`；门禁必须返回 `IN_FLIGHT_UNKNOWN` 并保持产物为 `PRIVATE_STAGED_ONLY`。 |
| `FG-R20` | 离线生产者于 `InstallForgetFence` 后重新接入（D36 §9 row 11） | `ClosedWorldProducerInventorySeal`、`LeaseAndDlqFenceGuard` | 重新接入生产者必须在访问源数据前解析原 `work_item_id` 与当前栅栏；过期任务必须拒绝/隔离且离线缺口必须阻断闭合。 |
| `FG-R21` | Forget 执行期间 Owner I 盘点 epoch 变更（D36 §9 row 12） | `ClosedWorldProducerInventorySeal` | 旧封印必须失效并重开全局对账；在满足 `unregistered_or_unknown_domain_count == 0` 的替代封印提交前完成判定必须阻断。 |
| `FG-R22` | `CanonicalSuppressionComplete` 后旧编译器任务恢复执行（D36 §9 row 13） | `LeaseAndDlqFenceGuard`、`PublicationReceipt` | 当前栅栏与单调 `lease_epoch` 必须抑制发布；任何迟到输出必须使先验 D 证明失效并重开对账。 |

## 4. 验收门禁与规范参考

- **FFG-AG-01 / FFG-AG-02 / FFG-AG-03**：全部 6 组契约须保持零 `OPEN` 语义悬空；全部 22 组向量 `FG-R01..FG-R22` 须按分支给出单一确定性 Fail-Closed 结果（严格区分查询超时/不可用 `IN_FLIGHT_UNKNOWN` 与确定性 `REJECTED_FENCED`、`REJECTED_PERMISSION`）；本 PR 须零触碰 `#3050` 锁定文件、零触碰 `crates/**`、严格遵守 24 条规范不变量（`I-01..I-24`），并保持 EN/ZH 1:1 等价。
- **外部一手权威对标**：Herlihy & Wing (TOPLAS '90) Linearizability；Burrows (OSDI '06) Chubby；Gray & Cheriton Leases；Stripe Idempotent Requests；Confluent Kafka Transactions；Temporal Activity Failure Detection；Uber Reliable Reprocessing；ACM Queue / Calypso。
