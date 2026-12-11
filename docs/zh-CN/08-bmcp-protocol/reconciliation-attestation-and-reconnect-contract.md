---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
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
        - "Issue #3224 — architecture contract requirements"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract; no implementation, Owner approval, exact-head CI, or production conformance is asserted."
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
    canonical_scope: "H Reconciliation Attestation, D/I/G rejection mapping and reconnect CAS evidence"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "reconciliation-attestation"
      - "offline-reconnect"
      - "fence-cas"
      - "error-mapping"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md"
    en: "docs/en/08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md"
    zh-CN: null
---
# Reconciliation Attestation 与离线重连协议契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md)
- 源文件版本：0a17b261007de53154d540a70d7ad11522f1793c

- 文档 ID：H-RECONCILIATION-ATTESTATION-001；版本 0.1.0。
- 状态：**Draft / Candidate / Informative / Non-Canonical**。仅为 H 侧架构提案；不代表 Owner 批准、BMCP Wire Schema 已采纳、实现或生产符合性。
- 权威归属：H 拥有 BMCP 协议、Adapter 本地重连状态、传输 ACK 证据及 H Reconciliation Attestation。D 拥有 Fence 真值；I 拥有授权真值；G 拥有 Context Delivery 与 Applied 真值。
- 相关：Issue #3224；G 配套契约 07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md；#3223；#3116。

## 1. 目的与权威

本文件是 G 重连状态机的 H 侧配套契约，定义 H Reconciliation Attestation 证据、唯一 D/I/G 拒绝映射表、CAS 绑定和幂等崩溃恢复。

| 事项 | 唯一权威 | H 边界 |
|---|---|---|
| ForgetOperation、目标集、Fence 代际和当前性证明 | D | 解析/验证 D 证据；不得创建、推进、清除或重新解释。 |
| Principal、Issuer/Key 信任、当前授权、撤销及 PermissionEpoch | I | 消费当前 I 决定/Epoch；签名有效本身不等于授权。 |
| ContextVersion、DeliveryIntent、Delivery 投影及 Applied 决定 | G | 验证精确 G 证据；不得制造或修改 G Applied。 |
| Adapter 协议、重连、传输 Attempt、ACK 和 H Reconciliation Attestation | H | 仅拥有协议侧证据和本地隔离状态。 |

H ACK、传输回执和 Reconciliation Attestation 是不同证据类别。任何一项均不得替代 G AppliedAttestation、D Fence Proof、I Authorization Decision、Forget 完成或物理擦除证明。既有 C/G Applied Evidence、D Fence 和 I Authorization 契约继续拥有其权威及 Schema。

## 2. 验证顺序与必需关联

H MUST 实现 G 配套契约定义的精确顺序：

**QuarantinedOnReconnect → VerifyingD → VerifyingI → VerifyingG → Reconciling → Attesting**

顺序必须严格执行并 Fail-Closed。每个结果绑定同一 Adapter 实例、重连 Epoch、逻辑 Delivery、Delivery Attempt 和对账快照。不得复用较早重连 Epoch 的检查结果。

1. **D 关联：** 解析 D 签发的当前性 Proof 和 Digest；验证规范 `fence_scope_key`（来自 `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`）、命名空间、ForgetOperation/目标适用性、该精确作用域内的 Fence 代际及权威当前性。游标字段缺失、跨作用域不匹配或 D 权威不可用一律 Fail-Closed 拒绝。
2. **I 关联：** 针对已认证 Adapter Principal 和精确 Action/Scope/Audience 解析当前授权；验证 Issuer/Key 状态及当前 PermissionEpoch。历史签名或缓存 ALLOW 不足以通过。
3. **G 关联：** 解析精确 G DeliveryIntent、ContextVersion 和 DeliveryAttempt。声明 Applied 时，验证现有 G 所有的 AppliedAttestation 及其 C/H 证据关联。H MUST NOT 合成或降级 G 判定。
4. **对账：** 将待处理 H 传输/ACK 记录与 G 权威 Delivery 投影对账。ACK 到达顺序不改变 G 状态。
5. **Attestation：** 最终 D 高水位核验与 H Reconciliation Attestation 持久提交必须在 `#3223` 定义的唯一跨进程线性化权威（单调 `fencing_token` + 五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`）下执行，并以绑定精确规范 `fence_scope_key` 的 `(fence_scope_key, fence_generation, fencing_token)` 作为原子条件提交谓词。仅在获得权威提交确认时才允许持久化并签发不可变 H Reconciliation Attestation；权威不可用或提交结果不确定时一律 Fail-Closed 维持 `QuarantinedOnReconnect`。

## 3. Reconciliation Attestation 证据配置

这是候选语义证据配置，不是冻结的 Wire Schema。精确序列化、密码算法、规范 Digest 配置和 Key Registry 编码仍受已接受的 H 协议配置与 I 信任规则约束；本文件不自行发明。

| 语义字段 | 必需含义 |
|---|---|
| attestation_id | 一次成功对账结果的稳定不可变身份。 |
| attestation_schema | 显式 Schema/Profile 标识；未知配置 Fail-Closed。 |
| adapter_id、adapter_instance_id | 已认证的 H Adapter 身份和具体实例；不得仅依赖 Payload 声明。 |
| disconnect_epoch | G 排序键使用的持久化 H 重连周期 Epoch。 |
| reconciliation_id | 精确对账尝试/结果的稳定身份。 |
| delivery_id、delivery_attempt_id | 精确 G 逻辑 Delivery 和具体 Attempt。 |
| context_version_id、context_version_sequence | 精确 G ContextVersion 身份及序号；H 不得修改。 |
| d_currentness_proof_ref、d_currentness_proof_digest | D 签发 Proof 和 Digest 的引用；H 不签发。 |
| fence_scope_key | 来自 `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` 的精确规范 D 作用域分区键，`fence_generation` 仅在该精确键内单调递增；H 不得签发该键，严禁跨不同 `fence_scope_key` 比较代际。 |
| fence_namespace_ref、fence_generation | D 所有的命名空间容器引用（不可替代 `fence_scope_key`）及绑定到该精确 `fence_scope_key` 的已验证代际。 |
| forget_operation_id、target_set_digest | Proof 覆盖的精确 D ForgetOperation 和完整目标集绑定。 |
| fencing_token | 受前置依赖 `#3187` 约束、由 `#3187` / `#3223` 唯一跨进程线性化权威签发的单调递增串行令牌（H 不得自行签发），与 `fence_scope_key` 和 `fence_generation` 共同构成原子条件提交谓词 `(fence_scope_key, fence_generation, fencing_token)`，且与 Phase 2+ 协调者任期 `fencing_epoch` 严格不可互换、不可同域比较。 |
| i_authorization_decision_ref、permission_epoch | 当前 I 决定及 PermissionEpoch 的引用；H 不签发。 |
| g_applied_attestation_ref | 对账结果声称 Applied 时引用 G 所有的 AppliedAttestation；缺失不得解释为 Applied。 |
| reconciliation_result_digest | 按协商配置对规范对账证据集计算的 Digest。 |
| issued_at | 证据时间戳；时间本身不能建立当前性。 |
| issuer_key_ref、signature | H 签发 Key 引用及完整性保护，按 I 信任/撤销策略验证。 |

Attestation 必须不可变并绑定完整语义元组。不得包含已 Forget 明文，也不得授权其他 Adapter 实例、目标集、Delivery、Attempt、ContextVersion、Fence 代际、PermissionEpoch 或 Audience。任一必需源证据缺失、无效、陈旧或不可用时，不得签发成功 Attestation。

## 4. D 高水位 CAS 与 Attestation 线性化

仅在验证 D 当前性 Proof 后，才能捕获 D 权威 `(fence_scope_key, fence_generation)`（保留精确规范 `ForgetFenceCursor` 作用域身份，`fence_namespace_ref` 不得替代 `fence_scope_key`）及 `#3223` 单调 `fencing_token`。H 不自建第二套跨进程存储锁或事务协议，而是严格委托并参与 `#3223` 定义的唯一跨进程线性化权威（单调 `fencing_token` + 全局五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`，见 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md:67-75`）。H 强制执行两个语义明确区分的 D 高水位边界——离开 Reconciling 时的早失败权威预提交检查点读取（明确不是 CAS 或串行化屏障），以及在 Attesting 持久提交点消除 TOCTOU 窗口的唯一强制原子条件提交 CAS：

| 边界 | 必需线性化 / 条件提交语义 | 失败动作 |
|---|---|---|
| 离开 Reconciling（权威预提交检查点读取——非 CAS） | 在单次权威 D 读取中，针对精确相同的规范 `fence_scope_key` 核验捕获的 `(fence_scope_key, fence_generation, fencing_token)` 在 `#3223` 线性化域内仍等于 D 当前权威值（严禁跨作用域比较）。该边界仅为早失败检查点读取，不构成原子 CAS 或阻断并发 D 推进的跨进程串行化屏障。 | 对账结果失效并返回 QuarantinedOnReconnect。 |
| Attesting 持久提交（唯一强制原子条件提交 CAS） | D–H 条件提交必须参与 `#3223` 唯一跨进程线性化权威（单调 `fencing_token` + 五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`），以绑定精确规范 `fence_scope_key` 的 `(fence_scope_key, fence_generation, fencing_token)` 为原子条件谓词，由唯一串行权威在提交点原子校验确认；禁止以普通读取后写入或进程内锁宣称 CAS 成功。 | 条件谓词失配、`#3223` 权威不可用或提交结果不确定时，均须 Fail-Closed 拒绝持久提交，不得持久化/签发任何 Attestation；保持或退回 QuarantinedOnReconnect 并从 VerifyingD 重启。 |

当前 `fence_generation` 或 `fencing_token` 更高、更低、未知或不可用均不得规范化为成功。在离开 Reconciling 与 Attesting 原子条件提交边界之间交错发生的任何 D `fence_generation` 推进或 `fencing_token` 推进，均必须中止条件提交。崩溃或提交结果不确定时，恢复必须针对精确规范 `fence_scope_key` 回读权威 D 高水位 `(fence_scope_key, fence_generation, fencing_token)` 与 H 持久化证明；结果不确定一律维持 `QuarantinedOnReconnect` 并从 `VerifyingD` 重启，严禁静默晋升为 `Ready` 或 `Active`。TTL、本地时间戳、缓存 Fence、G Watermark 和 I PermissionEpoch 均不能替代以 `#3223` 为锚点的 D–H 条件提交 CAS。

**显式 `#3187` 前置依赖与 `fencing_epoch` / `fencing_token` 权威边界：** Issue `#3187`（`fencing_token`）是本契约 D–H 条件提交 CAS 的显式前置规范顺序依赖，须先于下游消费/落地本契约前确立（不得仅引用 `#3223` 而省略 `#3187`）。`fencing_epoch`（定义于 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §2.5，系 Phase 2+ 分离式 D1/D4 提交恢复中由线性化租约权威分配、持久化且严格单调递增的协调者任期 epoch，仅在协调者故障切换时推进、绑定于 D1/D4 协调者任期，并在 D1/D4 `commit`/`visibility_transition`/`compensation`/`abort` 事务内原子校验 `presented_fencing_epoch == store_accepted_epoch`）与单调 `fencing_token`（由 `#3187` / `#3223` 唯一跨进程线性化权威推进、绑定于 D–H 对账 Attestation 尝试，并在 Attesting 原子条件提交 CAS 谓词 `(fence_scope_key, fence_generation, fencing_token)` 与崩溃恢复高水位回读中校验的跨进程串行令牌）分属完全独立的权威域、生命周期阶段与比较域。二者**严格不可互换、不可同域比较（non-interchangeable / non-comparable across domains）**：任一方均不得替代、转换为另一方，或与另一方（及 `fence_generation`、`disconnect_epoch`）进行跨域数值比较。

## 5. 唯一 D/I/G 拒绝映射——单一事实源

本表是 Issue #3224 的唯一六行候选映射。它对齐 #3223 D/I SSOT，且仅从 Issue #3116 提议的 27 个候选 Wire Code（当前 Issue #3116 仍为 OPEN，待在 01-system-architecture/system-architecture-specification.md 正式规范确立）以及 09-security-governance/principal-actor-and-authorization-contract.md:258 列出的 13 个建议 Logical Error（待正式规范注册表确立的暂定候选）中选取。每行对外字段恰好只有一个值。

| 验证阶段 / 拒绝 | 内部状态或触发条件 | 候选 #3116 Wire Code | 唯一建议 Logical Error | 固定 Structured Reason |
|---|---|---|---|---|
| VerifyingD → RejectedD | D Fence 代际不匹配或推进 | STALE_FENCE_ABORT | FORGET_FENCE_ACTIVE | FENCE_GENERATION_ADVANCED |
| VerifyingD → RejectedD | D Proof 签名/格式无效（D_PROOF_INVALID） | SIGNATURE_INVALID | AUTHORIZATION_INDETERMINATE | D_PROOF_INVALID |
| VerifyingI → RejectedI | I 权限 Epoch 已撤销或陈旧 | GRANT_INVALID | PERMISSION_EPOCH_STALE | PERMISSION_EPOCH_STALE |
| VerifyingI → RejectedI | H 内部映射标签 `I_UNCERTAIN`（映射 Domain I §12 `uncertain` / §10 `Unknown`：撤销事件缺失、序列断档、Issuer 不匹配或离线/不可用） | GRANT_REVOCATION_UNAVAILABLE | AUTHORIZATION_INDETERMINATE | REVOCATION_AUTHORITY_UNCERTAIN |
| VerifyingG → RejectedG | Adapter 能力降级或协议版本不兼容（G_CAPABILITY_DOWNGRADE） | VERSION_DENIED | PERMISSION_DENIED | G_CAPABILITY_DOWNGRADE |
| VerifyingG → RejectedG | G AppliedAttestation 签名/证明无效或伪造（G_ATTESTATION_INVALID） | SIGNATURE_INVALID | AUTHORIZATION_INDETERMINATE | G_ATTESTATION_INVALID |

G §2 `RejectedD` 完备性闭合映射（针对 D 权威不可用与目标不适用的确定对外候选映射；仅从候选 #3116 Wire Code 与 09-security-governance/principal-actor-and-authorization-contract.md:258 的 13 个建议 Logical Error 中选取，待正式规范注册表确立，零备选歧义）：

| 验证阶段 / 拒绝 | 内部状态或触发条件 | 候选 #3116 Wire Code | 唯一建议 Logical Error | 固定 Structured Reason |
|---|---|---|---|---|
| VerifyingD → RejectedD | D 权威或当前性 Proof 不可用 | WATERMARK_UNAVAILABLE | AUTHORIZATION_INDETERMINATE | D_AUTHORITY_UNAVAILABLE |
| VerifyingD → RejectedD | D Proof 目标不适用（`fence_scope_key` / 命名空间 / ForgetOperation / target_set_digest 不匹配或缺失规范游标字段） | SCOPE_INVALID | SCOPE_MISMATCH | D_TARGET_INAPPLICABLE |

分类约束：

- D_PROOF_INVALID、D_AUTHORITY_UNAVAILABLE、D_TARGET_INAPPLICABLE、G_CAPABILITY_DOWNGRADE 和 G_ATTESTATION_INVALID 仅是内部重连拒绝状态 / Structured Reason，均不是顶层 #3116 Wire Code。
- `I_UNCERTAIN` 仅是 H 内部映射标签（对应 Domain I 权威的 §12 `uncertain` 状态，见 `09-security-governance/scope-and-revocation-policy.md:281`，以及 §10 `Active | RevocationPending | Revoked | Expired | Unknown` 撤销枚举中的 `Unknown` 值，见 `09-security-governance/scope-and-revocation-policy.md:263`）；它并非既有 Domain I 权威枚举名，既不是顶层 #3116 Wire Code，也不是 Structured Reason。
- 全部八个 Structured Reason（六行核心 #3224 映射与两行 G §2 `RejectedD` 闭合映射）均为固定值，不是自由文本。任何行不得包含备选项、斜杠分隔选择、"or" 或第二个 Logical/Wire Code。
- 每次失败都必须保持在所属拒绝状态。持续失败按 G 配套契约显式重试策略收敛至 BLOCKED；任何失败均不得推进到下一验证阶段。
- Issue #3116（当前仍为 OPEN，待在 01-system-architecture/system-architecture-specification.md 正式规范确立）提议了 27 个候选 Wire Code；§5 仅从中选取适用于六类核心 #3224 失败与两类 G §2 `RejectedD` 闭合失败的候选代码，不声称该 Wire Code 注册表已完成规范性确立。同样，09-security-governance/principal-actor-and-authorization-contract.md:258 的 13 项建议 Logical Error 列表在此不予扩展，在正式规范确立前保持暂定候选状态。

## 6. 崩溃恢复与幂等

- Attestation 持久签发前崩溃，必须丢弃在途验证进度。H MUST 保持隔离并从 VerifyingD 重启，然后重新执行 I 和 G。
- 若崩溃、超时或传输故障导致 Attesting 提交结果不确定，恢复时必须针对精确规范 `fence_scope_key` 回读权威 D 高水位 `(fence_scope_key, fence_generation, fencing_token)` 与 H 持久化证明。若提交确认缺失、存在歧义或与当前 D 高水位不匹配，H MUST 维持 `QuarantinedOnReconnect` 并从 `VerifyingD` 重启，严禁静默晋升为 `Ready` 或 `Active`。
- Attestation 经确认持久签发后，重启仅可重放精确不可变 Attestation，且必须先针对精确规范 `fence_scope_key` 执行只读权威 D 高水位回读与 `(fence_scope_key, fence_generation, fencing_token)` 当前性核验（非第二次 CAS）证明仍当前。D 高水位陈旧、失配或不可用时返回 QuarantinedOnReconnect。
- 相同 attestation_id 且规范证据相同的重放返回原不可变 Attestation。同一身份但证据不同属于完整性冲突：保留两个 Digest 的审计证据，不得覆盖。
- H Attestation 幂等性独立于 H 请求幂等命名空间、G Delivery 身份、G Applied 唯一性、D Fence 命名空间和 I PermissionEpoch。不得用其中任何身份替代。
- 已持久化 Attestation 是此前成功检查的证据，不是永久授权。每次重连/重放仍必须检查当前 D 和 I。

## 7. 负向验收矩阵

| ID | 负向向量 | 预期结果 |
|---|---|---|
| H01 | 对账与 Attestation 提交之间 D 代际推进。 | CAS 拒绝；不签发 Attestation；隔离。 |
| H02 | D Proof 签名或格式无效。 | RejectedD；精确映射第 2 行。 |
| H03 | D 当前性 Proof 陈旧或 D 代际推进。 | RejectedD；精确映射第 1 行。 |
| H04 | I PermissionEpoch 陈旧或撤销。 | RejectedI；精确映射第 3 行。 |
| H05 | I 撤销事件缺失、序列断档、Issuer 不匹配或离线/不可用（Domain I §12 `uncertain` / §10 `Unknown`）。 | H 内部映射标签 `I_UNCERTAIN` → RejectedI；精确映射第 4 行。 |
| H06 | Adapter 能力降级或协议版本不兼容。 | RejectedG；精确映射第 5 行。 |
| H07 | G AppliedAttestation 格式错误、伪造或签名无效。 | RejectedG；精确映射第 6 行。 |
| H08 | Reconciliation Attestation 伪造或签发后被修改。 | 完整性拒绝；保持隔离并保留审计证据。 |
| H09 | Attestation 签发前崩溃。 | 从 D 重启；不得从最后一个内存阶段恢复。 |
| H10 | Attestation 签发后崩溃且针对 `(fence_scope_key, fence_generation, fencing_token)` 的权威 D 高水位回读仍当前。 | 幂等重放精确不可变 Attestation（只读核验，非第二次 CAS）。 |
| H11 | Attestation 签发后崩溃且针对 `(fence_scope_key, fence_generation, fencing_token)` 的权威 D 高水位回读陈旧、失配或不可用。 | 隔离并从 D 重启。 |
| H12 | 试图用 H Attestation 或 ACK 替代 G Applied、D Proof 或 I Authorization。 | 拒绝权威替代；不推进状态。 |
| H13 | Attesting 提交边界并发交错推进 D `fence_generation`（`N -> N+1`）或 `#3223` `fencing_token`，或 `#3223` 线性化权威不可用 / 崩溃导致提交结果不确定。 | 在 `#3223` 唯一串行权威下原子条件提交 Fail-Closed 拒绝；不持久化/签发 Attestation；恢复时回读权威 D 高水位与 H 持久化证明，存在任何不确定性一律维持 `QuarantinedOnReconnect`（严禁静默晋升为 `Ready`/`Active`）并从 VerifyingD 重启；普通读取后写入或进程内锁判定为不合规。 |
| H14 | D Proof 或高水位状态携带来自不同 `fence_scope_key` 的相等或更高 `fence_generation`，或缺失规范 `ForgetFenceCursor` 字段。 | Fail-Closed 进入 RejectedD（按 §5 闭合映射第 2 行输出 `D_TARGET_INAPPLICABLE`）；严禁跨作用域代际比较；不持久化/签发 Attestation。 |

## 8. 一致性与非声明

机检验收要求：六行核心 #3224 映射与两行 G §2 `RejectedD` 闭合映射完整；Wire Code 精确属于候选 #3116 集合，Logical Error 精确属于 Domain I 13 项建议列表（且明确标定在正式规范确立前为暂定候选）；Structured Reason 精确固定；指定内部状态标识明确为内部专用；无歧义备选项；两个 D 高水位边界语义明确区分（Reconciling 权威预提交检查点读取，以及锚定 `#3223` 唯一跨进程线性化权威、单调 `fencing_token`、五域锁序 `D4 -> D1 -> D2 -> D3 -> D5` 与绑定精确规范 `fence_scope_key` 的原子条件谓词 `(fence_scope_key, fence_generation, fencing_token)` 的唯一强制 Attesting 原子条件提交 CAS）；崩溃/提交不确定 Fail-Closed 恢复完整；Attestation 身份不可变；幂等规则完整。

线性化边界委托与非声明：H 不自建第二套存储锁，而是严格依赖前置契约 `#3187`（`fencing_token`）并委托 `#3187` / `#3223` 的跨进程串行域与单调 `fencing_token`（遵循五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`，与 Phase 2+ 协调者任期 `fencing_epoch` 严格独立且不可互换、不可同域比较）实现 D–H 线性化边界；若该权威不可用或提交结果不确定，则 Fail-Closed 拒绝提交并维持 `QuarantinedOnReconnect`。仅为架构文档：不声称实现、密码算法选择、已部署 Wire Schema、精确 Head CI 成功、Owner 批准、生产符合性或激活。规范边界：#3187（`fencing_token` 前置依赖）、#3223、#3116、01-system-architecture/forget-fence-and-completion-contract.md、07-agent-integration/applied-evidence-contract.md、09-security-governance/principal-actor-and-authorization-contract.md、09-security-governance/scope-and-revocation-policy.md、08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md 和 10-storage-consistency/five-domain-physical-consistency-and-lock-order.md。
