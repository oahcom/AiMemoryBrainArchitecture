---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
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
    canonical_scope: "G offline Adapter reconnect isolation, late-ACK ordering and durable quarantine"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "offline-reconnect"
      - "late-ack"
      - "quarantine"
      - "reconciliation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md"
    en: "docs/en/07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md"
    zh-CN: null
---
# 离线 Adapter 重连隔离与迟到 ACK 契约

- 源规范：[规范性原文](../../../07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md)
- 源文件版本：a2c852c71b657855e2cb81a7e9b81ac773468e43

- 文档 ID：G-OFFLINE-RECONNECT-001；版本 0.1.0。
- 状态：**Draft / Candidate / Informative / Non-Canonical**。仅为待审查架构约束提案；不代表 Owner 批准、实现声明或 Wire Schema 冻结。
- 权威归属：G 拥有 Context Delivery/Reconciliation 投影；H 拥有 Adapter 协议、传输尝试和离线重连；D 拥有 ForgetOperation/Fence 真值；I 拥有授权与撤销真值。
- 相关：Issue #3224；#3223（D/I 当前性与错误映射 SSOT）；#3116（候选 Wire Code 集合，待 Issue #3116 正式规范确立）。

## 1. 范围与权威

本文件定义 G 侧重连状态机、持久化隔离、迟到 ACK 排序和负向验收矩阵。不定义 Rust 实现、存储 Schema、密码算法、传输编码或生产行为。

- 只有 D 能签发并推进 ForgetFence 代际及当前性证明。G/H 消费 D 证据；两者不得创建、清除、回滚或替代 Fence。
- 只有 I 能决定当前授权、Issuer/Key 信任、撤销和 PermissionEpoch。缓存或历史 ALLOW 不是当前授权。
- 只有 G 拥有 ContextVersion、DeliveryIntent/Delivery 投影和 Applied 决定。传输 ACK、H 回执、重连成功或 H Reconciliation Attestation 均不等于 G Applied。
- H 拥有 Adapter 本地重连协议及 H Reconciliation Attestation。H 证据不能制造 G、D 或 I 事实。
- 既有 C/G Applied Evidence 契约继续权威定义 AppliedAttestation 字段、Attempt 身份和 G Applied 语义。本文件不扩展或替代该契约。

## 2. 可观测重连状态机

唯一成功路径：

**Active → Disconnected/Unknown → QuarantinedOnReconnect → VerifyingD → VerifyingI → VerifyingG → Reconciling → Attesting → Active**

BLOCKED 是隔离终态，直到执行 §4 的显式管理员恢复。任何迁移不得跳过、合并、重排或旁路验证阶段。

| 状态 | 进入条件 | 必需动作 / 退出条件 |
|---|---|---|
| Active | 接受有效且当前的 H Reconciliation Attestation，最终 D CAS 通过。 | 仅在当前 D/I/G 权威约束内服务；断连或不确定性转入 Disconnected/Unknown。 |
| Disconnected/Unknown | 传输断开、会话丢失、Delivery/ACK 结果不确定或无法建立连续性。 | 持久化断连 Epoch 与不确定性；重连必进隔离。 |
| QuarantinedOnReconnect | 重连、重启恢复、Attestation 陈旧、D/I/G 拒绝或 CAS 失败。 | 对 Delivery、Application 和 Replay Disclosure 执行 Fence-out；仅从 VerifyingD 开始。 |
| VerifyingD | 隔离重连开始。 | 解析并验证 D 所有的 Fence Proof、规范 `fence_scope_key`（来自 `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`）、命名空间、目标适用性、代际和当前性；游标字段缺失或跨作用域不匹配一律拒绝；成功进入 I。 |
| VerifyingI | D 验证成功。 | 获取当前 I 授权、Issuer/Key 状态和 PermissionEpoch；成功进入 G。 |
| VerifyingG | I 验证成功。 | 验证 G Delivery 身份、精确 ContextVersion/DeliveryAttempt，以及声明 Applied 时的不可变 AppliedAttestation；成功进入对账。 |
| Reconciling | D、I、G 检查成功。 | 对账待处理 Delivery 与 ACK 证据，不改变 Owner 真值；离开前执行一次权威 D 高水位预提交检查点读取（非 CAS；最终原子条件提交在 Attesting 执行）。 |
| Attesting | 对账完成且 Reconciling 权威 D 高水位预提交检查点读取通过。 | 通过 `#3223` 唯一跨进程线性化权威（单调 `fencing_token` + 五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`）以绑定精确规范 `fence_scope_key` 的原子条件谓词 `(fence_scope_key, fence_generation, fencing_token)` 执行唯一强制原子条件提交 CAS 与 H Reconciliation Attestation 持久提交（禁止普通读取后写入或进程内锁）；仅获权威提交确认后 H 才可持久化并签发 Reconciliation Attestation，权威不可用或提交结果不确定时一律 Fail-Closed 维持 `QuarantinedOnReconnect`（严禁静默晋升为 `Ready`/`Active`）。 |
| RejectedD | D Proof 无效、陈旧、不可用或目标不适用。 | 保持隔离并记录 D 失败；仅经隔离状态重新执行完整 D→I→G。 |
| RejectedI | I 授权陈旧/撤销或 I 状态不确定。 | 保持隔离并记录 I 失败；仅经隔离状态重新执行完整 D→I→G。 |
| RejectedG | G 证据无效、能力/契约不兼容或 AppliedAttestation 无效。 | 保持隔离并记录 G 失败；仅经隔离状态重新执行完整 D→I→G。 |
| BLOCKED | 有限重试预算耗尽、持续对账失败或恢复证据不可用。 | 不得自动转入 Active；仅允许 §4 管理员恢复。 |

三个拒绝状态必须彼此独立，且均为内部状态而非 Wire Code。某阶段失败不得重标为其他权威域失败。持续失败时必须在显式有限重试策略下保持隔离并收敛至 BLOCKED。重试上限是策略输入；若缺失或无法核验，必须 Fail-Closed 进入 BLOCKED，不得自行编造额度。

## 3. Fence-out 与 CAS 边界

1. 任何重连 Payload、重放 Delivery、迟到 ACK 或 Application 结果向消费者暴露之前，隔离必须已持久生效。
2. 先检查 D 当前性，再检查 I 当前授权，最后检查 G Delivery/Applied 证据。顺序强制；缓存证据不得绕过阶段。
3. Fence 代际与规范 `fence_scope_key`（`ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`）必须从 D 权威当前性接口读取。`fence_generation` 仅在精确相同的 `fence_scope_key` 内单调递增；严禁跨 `fence_scope_key` 比较代际，`fence_namespace_ref`、`owner_high_water`、`admission_high_water`、时间戳、本地缓存版本和 ACK 序号均不得替代。
4. 存在两个语义明确区分的 D 高水位边界：(i) Reconciling 结束时，在单次权威读取中执行权威 D 高水位预提交检查点读取，针对精确相同的规范 `fence_scope_key` 核验捕获的 `(fence_scope_key, fence_generation, fencing_token)` 仍等于 D 当前权威值（该边界仅为早失败检查点读取，不构成原子 CAS，也不构成阻断并发 D 推进的串行化屏障）；(ii) Attesting 持久提交时，执行唯一强制的原子条件提交 CAS 边界，D–H 条件提交必须严格委托并参与 `#3187` / `#3223` 唯一跨进程线性化权威（单调 `fencing_token` 明确以 `#3187` 为前置规范依赖，须先于本契约消费/落地前确立，并遵循五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`，见 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md:67-75`），以绑定精确规范 `fence_scope_key` 的 `(fence_scope_key, fence_generation, fencing_token)` 为原子条件谓词并由该唯一串行权威提交确认（禁止以普通读取后写入或进程内锁宣称 CAS 成功）。任何代际推进、失配、`#3187` / `#3223` 权威不可用或提交结果不确定均须中止提交、不签发 Attestation，保持或退回 `QuarantinedOnReconnect`，严禁静默晋升为 `Ready` 或 `Active`。
5. 显式 `#3187` 前置依赖与 `fencing_epoch` / `fencing_token` 权威边界：Issue `#3187`（`fencing_token`）是本契约 D–H 条件提交 CAS 的强制前置顺序依赖。`fencing_epoch`（定义于 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §2.5，系 Phase 2+ 分离式 D1/D4 提交恢复中由线性化租约权威分配、持久化且严格单调递增的协调者任期 epoch，仅在协调者故障切换时推进、绑定于 D1/D4 任期并在 D1/D4 `commit`/`visibility_transition`/`compensation`/`abort` 事务内原子校验 `presented_fencing_epoch == store_accepted_epoch`）与单调 `fencing_token`（由 `#3187` / `#3223` 唯一跨进程线性化权威推进、绑定于 D–H 对账尝试并在 Attesting 原子条件提交 CAS 谓词 `(fence_scope_key, fence_generation, fencing_token)` 与崩溃恢复高水位回读中校验的跨进程串行令牌）分属完全独立的权威域、生命周期阶段与比较域。二者**严格不可互换、不可同域比较（non-interchangeable / non-comparable across domains）**：任一方均不得替代、转换为另一方，或与另一方（及 `fence_generation`、`disconnect_epoch`）进行跨域数值比较。
6. CAS 失败或不可用时不得签发 Attestation。陈旧 Attestation 不得通过编辑修复；必须重新执行完整验证周期。
7. G Applied 仍完全由 C/G Applied Evidence 契约决定。H Reconciliation Attestation 不是 Applied 回执、Delivery ACK、Forget 完成证明或物理擦除声明。

## 4. 崩溃恢复与 BLOCKED 恢复

| 崩溃 / 恢复位置 | 必需恢复行为 |
|---|---|
| H Reconciliation Attestation 持久签发前崩溃，包括 Attesting 期间或提交结果不确定时。 | 恢复时必须针对精确规范 `fence_scope_key` 回读权威 D 高水位 `(fence_scope_key, fence_generation, fencing_token)` 与 H 持久化证明；丢弃易失进度，保留隔离/审计证据，结果不确定一律维持 `QuarantinedOnReconnect`（严禁静默晋升为 `Ready`/`Active`），从 VerifyingD 重启并依次重跑 D、I、G。 |
| Attestation 持久签发后崩溃。 | 仅在针对精确规范 `fence_scope_key` 执行只读权威 D 高水位回读与 `(fence_scope_key, fence_generation, fencing_token)` 当前性核验（非第二次 CAS）证明仍当前后，才可幂等重放同一不可变 Attestation。D 高水位陈旧、失配或不可用时立即回到 QuarantinedOnReconnect 并从 D 重启。 |
| 任何未闭环对账状态下重启。 | 恢复持久化隔离；不得根据进程启动、传输可用、缓存 ACK 或历史 ALLOW 推断 Active。 |
| 请求恢复 BLOCKED。 | 经认证管理员人工检查受阻快照、核验当前 D/I/G 权威，并将操作者身份、原因码和精确受阻快照写入只追加审计证据。之后仅转入 QuarantinedOnReconnect，并重新执行 D→I→G。 |

管理员恢复是经审计授权，不是自动自愈，也不是覆盖 D/I/G 的权限。它不能清除 Fence、恢复已撤销权限、制造 Applied 或绕过当前性检查。

## 5. 多次断连迟到 ACK 裁决

全序键为数值字典序三元组 **(disconnect_epoch, fence_generation, ack_seq)**。

- disconnect_epoch 是 H 持久化、严格递增的 Adapter 实例**事件来源断连周期**编号（即产生该 ACK 的原始断连周期），进程重启不得重置。跨断连重传在后续重连/接收周期到达时，必须保留其原始 `disconnect_epoch`（及 `ack_seq`），严禁以接收周期的 `disconnect_epoch` 替换（接收周期可作为独立归档元数据记录，但不得改写排序键或去重身份）。
- fence_generation 是绑定到 Delivery/ACK 证据的 D 签发代际；H/G 不得合成。
- ack_seq 是 Adapter 实例及断连 Epoch 内稳定、单调递增的 ACK 序号；重传同一 ACK 保留相同序号。
- 三元组按数值及字典序比较。它是裁决键，不是推进 G Delivery 状态的授权。
- 确定性去重身份：**(adapter_instance_id, delivery_id, delivery_attempt_id, disconnect_epoch, ack_seq)**。身份和规范 ACK 字节均相同属于重复项；仅追加重复引用，不产生第二次状态迁移。
- 相同身份携带不同规范 ACK 字节属于冲突。确定性冲突审计键为 (adapter_instance_id, delivery_id, delivery_attempt_id, disconnect_epoch, fence_generation, ack_seq, canonical_ack_payload_digest)。必须保存两个 Payload Digest 与来源；不得按到达时间选择或覆盖。
- ACK 记录只追加。较低全序迟到 ACK 不得覆盖较高全序记录或 G 终态。较高全序 ACK 仍仅是 ACK 证据，不能创建或修改 G Applied。
- 归档三元组、去重身份、规范 Payload Digest、接收时间、传输 Attempt 引用、D Proof 引用及重复/冲突裁决。归档是证据，不是第二个生命周期权威。

## 6. 负向验收矩阵

| ID | 输入 / 交错场景 | 必需结果 |
|---|---|---|
| G01 | 未执行 D/I/G 检查即试图恢复 Active。 | 保持隔离；不得 Delivery、Replay Disclosure 或 Application。 |
| G02 | 对账期间或 Attesting 提交边界交错推进 D `fence_generation`（`N -> N+1`）或 `#3223` `fencing_token`，或 `#3223` 线性化权威不可用 / 提交结果不确定。 | 在 `#3223` 唯一串行权威下原子条件提交 Fail-Closed 失败；不持久化/签发 Attestation；保持或退回 `QuarantinedOnReconnect`（严禁静默晋升为 `Ready`/`Active`）。 |
| G03 | 较高 ACK 到达后又收到较低全序迟到 ACK。 | 作为过期排序证据追加归档；不得覆盖终态。 |
| G04 | 同一去重身份和 ACK Payload 跨断连周期重复到达，且重传保留原始 `disconnect_epoch`（不替换为后续接收周期编号）。 | 仅一个逻辑 ACK；按原始 `disconnect_epoch` 去重并仅追加重复引用（可附带接收周期元数据）；不重复迁移状态。 |
| G05 | 同一去重身份携带不同 ACK Payload。 | 保存冲突证据；禁止最后写入者获胜。 |
| G06 | 隔离或未完成对账已持久化时进程重启。 | 恢复隔离；不得自动恢复 Active。 |
| G07 | H Reconciliation Attestation 伪造、篡改或签名无效。 | 拒绝并保持隔离；记录无效 Attestation 证据。 |
| G08 | 对账持续失败或重试策略耗尽/不可用。 | 进入 BLOCKED；禁止自动恢复。 |
| G09 | D Proof 陈旧/推进或无效。 | RejectedD；使用配套 H 契约 §5 唯一映射。 |
| G10 | I PermissionEpoch 陈旧/撤销。 | RejectedI；使用配套 H 契约 §5 唯一映射。 |
| G11 | I 撤销事件缺失、序列断档、Issuer 不匹配或离线/不可用（Domain I §12 `uncertain` / §10 `Unknown`）。 | RejectedI（H 内部映射标签 `I_UNCERTAIN`）；使用 H §5 唯一映射。 |
| G12 | G 能力降级或协议不兼容。 | RejectedG；使用 H §5 唯一映射。 |
| G13 | G AppliedAttestation 伪造、格式错误或无效。 | RejectedG；使用 H §5 唯一映射。 |
| G14 | D Proof 或高水位状态携带来自不同 `fence_scope_key` 的相等或更高 `fence_generation`，或缺失规范 `ForgetFenceCursor` 字段。 | Fail-Closed 进入 RejectedD（按 H §5 映射 `D_TARGET_INAPPLICABLE`）；严禁跨作用域代际比较；不持久化/签发 Attestation。 |

## 7. 一致性与非声明

合规架构审查必须机检断言：(a) 每条成功路径依次经过 D、I、G、Reconciling 和 Attesting；(b) 任一拒绝状态均不输出 Delivery/Application；(c) 全部 D/I/G 失败类别（六行核心 #3224 映射及两行 G §2 `RejectedD` 闭合映射）均使用 H §5 唯一确定映射；(d) 两个语义明确的 D 高水位边界均存在（Reconciling 权威预提交检查点读取与 `#3223` 下的唯一强制 Attesting 原子条件提交 CAS）；(e) 重启不会清除隔离；(f) 迟到 ACK 排序与去重确定且只追加；(g) BLOCKED 不存在自动退出。

线性化委托与非声明：G/H 不自建第二套存储锁，D–H 条件提交严格依赖前置契约 `#3187`（`fencing_token`）并委托 `#3187` / `#3223` 跨进程串行域与单调 `fencing_token`（五域锁序 `D4 -> D1 -> D2 -> D3 -> D5`，与 Phase 2+ 协调者任期 `fencing_epoch` 严格独立且不可互换、不可同域比较），权威不可用或提交结果不确定时 Fail-Closed 拒绝提交。仅规定架构要求：不声称代码实现、密码学符合性、精确 Head CI 成功、Owner 批准、生产就绪或部署。规范边界：#3187（`fencing_token` 前置依赖）；#3223；#3116；01-system-architecture/forget-fence-and-completion-contract.md；07-agent-integration/applied-evidence-contract.md；09-security-governance/principal-actor-and-authorization-contract.md；09-security-governance/scope-and-revocation-policy.md；08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md；10-storage-consistency/five-domain-physical-consistency-and-lock-order.md。
