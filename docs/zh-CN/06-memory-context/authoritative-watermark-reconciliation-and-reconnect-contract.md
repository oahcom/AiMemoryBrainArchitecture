---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md"
    en: "docs/en/06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md"
    zh-CN: null
---
- 源规范：[`06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md`](../../../06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md)
- 源版本：11419bd4c63f8906046ec4cfb12a6afd91a3030a

# 权威水位对账、离线重连状态机与作用域证明契约（`CM17-06`）

- **跟踪 Issue**：`#3542`（`CM17-06`，收口 `MG-OPEN-02`）
- **第一阶段零碰撞交付**：独立记忆上下文契约，收口 `06-memory-context/README.md`、`06-memory-context/context-reconciliation.md` 与 `06-memory-context/context-versioning.md` 中的 `MG-OPEN-02`（第二阶段回链延后至重叠开放 PR 合入后执行）。
- **显式零重叠边界**：`DF-03` 增量保留窗口规模及全量快照回退传输阈值通过 `transport_recovery_delegation_ref: "SR21-02/#3515"` 严格委托给 `SR21-02 (#3515)`。
- **不变量**：`I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner G`；会签 `Owner A`、`Owner D`、`Owner E`、`Owner F`、`Owner H`、`Owner I`。

## 1. `HybridEventAndPeriodicWatermarkSweepContract`

- **混合触发**：将事件驱动失效快速路径与有界周期性水位扫描相结合。
- **3 个正交类型化游标与严格 D/I/G 所有权**：`(d_canonical_commit_cursor, d_forget_fence_cursor, i_permission_epoch)` MUST NOT 坍缩为标量。所有权严格分离：
  - `d_canonical_commit_cursor` 与 `d_forget_fence_cursor` MUST 仅由 `Owner D` 排他拥有并推进；
  - `i_permission_epoch` MUST 仅由 `Owner I` 排他拥有并推进；
  - `OWNER_G_AUTHORITATIVE_HEAD` 仅反映 Owner G 本地已对账读取视图（`ContextVersion`），MUST NOT 单方面铸造、推进或覆盖 Owner D 游标或 Owner I 权限纪元；Owner G MUST 从 Owner D 与 Owner I（或经 D/I 签名证明的快照）获取上述权威值。
- **栅栏 + 生产者登记原子性与跨 Owner 线性化（`G-CON-14`）**：对齐 `06-memory-context/context-reconciliation.md` §9.3（`G-CON-14`），Owner D 的登记屏障/依赖账本与最终发布门禁 MUST 将 `InstallForgetFence` 与 `ProducerWorkItemId`、`registration_sequence`、`dependency_receipt` 及 `terminal_disposition` 线性化。任何未知登记、未校验原子性或未关闭的屏障对账 MUST 保持 `OPEN` / `UNKNOWN_REGISTRATION_BLOCKED`，MUST 失败封闭，且 MUST 阻断可见性（`LATE_DERIVED_POST_FENCE_REJECTED` / `PRODUCER_BARRIER_OPEN_BLOCKED`）。
- **规范摘要**：每个水位信封均通过 `RFC8785-JCS + SHA256` 规范化。

## 2. `OfflineReconnectAndSplitBrainConvergenceStateMachine`

- **封闭状态与超时终态枚举**：`{DISCONNECTED_OR_STALE, PROBE_AUTHORITATIVE_HEAD, CLEAR_AND_CATCHUP_STAGING, CONVERGED_ACTIVE, RECONCILE_TIMEOUT_BLOCKED}`。
- **可执行状态转移与守卫（锚定至 `context-reconciliation.md` §9.1–§9.3）**：
  1. `DISCONNECTED_OR_STALE` -> `PROBE_AUTHORITATIVE_HEAD`：入口守卫 MUST 按 `context-reconciliation.md` §9.1（`CR-01`）建立全新传输鉴权、`CapabilityEpoch`、`PermissionEpoch` 及 `ForgetFence` 绑定。
  2. `PROBE_AUTHORITATIVE_HEAD` -> `CLEAR_AND_CATCHUP_STAGING`：入口守卫 MUST 获取 Owner D 权威 `(d_canonical_commit_cursor, d_forget_fence_cursor)`、Owner I 权威 `i_permission_epoch` 及 Owner G 期望 `ContextVersion`；若任一权威源过期、存在缺口或不可用，适配器 MUST 保持阻断（`UNKNOWN/PENDING`）并重新探测。
  3. `CLEAR_AND_CATCHUP_STAGING` -> `CONVERGED_ACTIVE`：入口守卫 MUST 发出本地抑制/清除 ACK，拒绝过期尝试重放（`G-CON-07`），对账崩溃前未获 ACK 的未知尝试（`G-CON-08`），在应用及推理提交前立即重新校验当前 `PermissionEpoch`/`ForgetFence`/`CapabilityEpoch`，并校验已签名的 `RECONCILED_FOR_DECLARED_WATERMARK` 证明。
  4. **重探测、超时终态与恢复规则**：在状态 2–3 期间观测到的任何游标、栅栏或纪元漂移 MUST 强制立即回退至 `PROBE_AUTHORITATIVE_HEAD`。超过 `convergence_timeout_ms [TO_VALIDATE]` MUST 使本次尝试以失败封闭方式终止于 `RECONCILE_TIMEOUT_BLOCKED`，在不推进 `local_cache_applied` 的前提下保持 `PROTECTED_INFERENCE_BLOCKED_RECONCILING`。从 `RECONCILE_TIMEOUT_BLOCKED` 恢复时 MUST 使用全新 `attempt_id` 与全新 `challenge_nonce` 从 `DISCONNECTED_OR_STALE -> PROBE_AUTHORITATIVE_HEAD` 发起新尝试，MUST NEVER 直接恢复至 `CLEAR_AND_CATCHUP_STAGING` 或 `CONVERGED_ACTIVE`。
- **脑裂防护**：`local_cache_applied_advance_allowed: false`；状态 1–3 与 `RECONCILE_TIMEOUT_BLOCKED` 强制失败封闭执行 `PROTECTED_INFERENCE_BLOCKED_RECONCILING`，直至验证权威头一致。
- **传输恢复委托**：声明 `transport_recovery_delegation_ref: "SR21-02/#3515"` 用于增量保留窗口与全量快照回退规模设定。

## 3. `ReconciledWatermarkAttestationAndFanoutBoundsContract`

- **签名权威与密钥所有权**：`RECONCILED_FOR_DECLARED_WATERMARK` MUST 由 `Owner H` 适配器/运行时证明密钥签名，其密钥生命周期、绑定与吊销状态锚定于 `Owner I` 信任根，并在收敛接受前由 `Owner G` / `Owner I` 校验。
- **规范载荷绑定（`RFC8785-JCS + SHA256`）**：签名 MUST 覆盖绑定全部三个正交游标 `(d_canonical_commit_cursor, d_forget_fence_cursor, i_permission_epoch)` 以及 `adapter_instance_id`、`runtime_session_id`、`scope_ref`、`capability_epoch`、`attestation_scope: LOCAL_ADAPTER_DECLARED_WATERMARK_ONLY`、`global_forget_completion_claim: false`（`I-20` 诚实性：本地适配器清除绝不等同于全局遗忘证明）、`canonical_forget_proof_ref`（`Owner I`）、`adapter_clear_attestation`（`Owner H`）与 `challenge_nonce` 的规范摘要。
- **单次 `challenge_nonce`、重放持久化与拒绝语义**：`challenge_nonce` MUST 由校验方（`Owner G`/`Owner I`）签发、原子性单次消费，并持久存储于跨保留期且在适配器与校验方重启后仍存活的防重放拒绝状态中。任何验签失败、密钥吊销或过期、`challenge_nonce` 重放或不匹配，或游标/适配器/会话/作用域不匹配 MUST 失败封闭并返回 `ATTESTATION_VERIFICATION_REJECTED`，同时保持受保护推理阻断。
- **扇出与收敛边界（`I-22`）**：`max_fanout_concurrency [TO_VALIDATE]`、`reconcile_lag_sla_ms [TO_VALIDATE]`、`periodic_sweep_interval_ms [TO_VALIDATE]` 与 `convergence_timeout_ms [TO_VALIDATE]`。

## 4. 可证伪验收门禁（`GATE-CM17-06-01`..`06`）

1. **`GATE-CM17-06-01`**：水位元组保留 3 个正交类型化游标与严格 D/I/G 所有权边界、`RFC8785-JCS+SHA256` 摘要及零标量坍缩。
2. **`GATE-CM17-06-02`**：栅栏 + 生产者登记原子性与跨 Owner 线性化（`G-CON-14`）阻断未知登记、未关闭屏障及栅栏后迟到衍生工件（`LATE_DERIVED_POST_FENCE_REJECTED` / `PRODUCER_BARRIER_OPEN_BLOCKED`）。
3. **`GATE-CM17-06-03`**：重连状态机强制执行封闭 5 值枚举、锚定至 `context-reconciliation.md` §9.1–§9.3（`CR-01`/`G-CON-07`/`G-CON-08`）的可执行转移/守卫/重探测/`RECONCILE_TIMEOUT_BLOCKED` 终态与新尝试恢复、`local_cache_applied_advance_allowed: false`，以及贯穿状态 1–3 与超时的 `PROTECTED_INFERENCE_BLOCKED_RECONCILING`。
4. **`GATE-CM17-06-04`**：签名证明强制 `Owner H`/`Owner I` 密钥权威、3 游标 + 适配器/会话/作用域规范载荷绑定、`attestation_scope: LOCAL_ADAPTER_DECLARED_WATERMARK_ONLY`、`global_forget_completion_claim: false`、单次持久 `challenge_nonce`，以及吊销或校验失败时失败封闭 `ATTESTATION_VERIFICATION_REJECTED`。
5. **`GATE-CM17-06-05`**：显式声明 `transport_recovery_delegation_ref: "SR21-02/#3515"` 且与 `SR21-02 (#3515)` 零重叠；全部数值边界标注 `[TO_VALIDATE]`（`I-22`）。
6. **`GATE-CM17-06-06`**：双语 `docs/en/` 与 `docs/zh-CN/` 一致性（`I-23`/`I-24`）及第一阶段零碰撞独立创建 100% 通过。
