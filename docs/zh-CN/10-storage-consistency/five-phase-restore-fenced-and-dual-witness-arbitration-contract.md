---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      last_verification_note: "Issue #3221 规范性架构契约；运行时实现与崩溃注入测试归属外部实现仓。"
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
    canonical_status: Candidate
    canonical_scope: "Five-phase RESTORE_FENCED persistent state machine, dual-witness fault-domain arbitration, required=1 blocking semantics, and crash-injection verification matrix (#3221)"
    canonical_scope_id: "consistency-recovery/five-phase-restore-fenced-dual-witness"
    canonical_scope_keywords:
      - restore-fenced
      - dual-witness
      - anti-rollback
      - five-domain-lock-order
      - crash-injection-matrix
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/five-phase-restore-fenced-and-dual-witness-arbitration-contract.md"
    en: "docs/en/10-storage-consistency/five-phase-restore-fenced-and-dual-witness-arbitration-contract.md"
    zh-CN: null
---

# 五阶段 `RESTORE_FENCED` 协调与双 Witness 防回滚仲裁契约（`#3221`）

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 源规范：[规范性原文](../../../10-storage-consistency/five-phase-restore-fenced-and-dual-witness-arbitration-contract.md)
- 源版本：b59b95db15379618eb4b31f7aaa617c22cec89c3
- 范围：Issue `#3221`（`#3128` 纯架构合规替代单，衔接 PR `#3188` 与 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`）的纯架构契约；不修改 `crates/**`，不将 `cargo test` 列为本仓交付项。
- 基线锚点：`10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`（`D4 -> D1 -> D2 -> D3 -> D5`）、`docs/en/09-security-governance/forget-anti-rollback-recovery-addendum.md`、`docs/zh-CN/09-security-governance/forget-anti-rollback-recovery-addendum.md`。

## 1. 单一权威归属（SSOT）与五域全局锁序

1. **SSOT 归属**：`10-storage-consistency` 为五阶段 `RESTORE_FENCED` 持久化状态机的唯一规范权威归属域；其他域文档必须（MUST）仅只读引用，严禁（MUST NOT）重定义状态或转换边。
2. **全局锁序**：所有多存储域 Forget 与恢复对账步骤必须（MUST）严格按 `D4 -> D1 -> D2 -> D3 -> D5` 锁序加锁，禁止逆序加锁。

## 2. 五阶段 `RESTORE_FENCED` 持久化状态机与非自愈不变量

| 阶段 | 唯一合法后继转换边（不可跳级/逆转） | 准入前置条件 | 崩溃重启后 Fail-Closed 结果 |
| --- | --- | --- | --- |
| 1. `RestoreFenced` | `RestoreFenced -> AnchorAndWitnessVerified`（失败转 `Quarantined`） | 检测到恢复/PITR/异常重启；阻断全部常规读写、发布、索引重建与投递 | 保持 `RestoreFenced`；严禁（MUST NOT）自动激活 |
| 2. `AnchorAndWitnessVerified` | `AnchorAndWitnessVerified -> DomainWatermarksReconciled`（失败转 `Quarantined`） | `AntiRollbackAnchor` 验签与配置档 Witness 新鲜性校验通过；**`tombstone_retention_ttl > max_backup_retention_ttl`** 仍为 **`Pending Joint D/I Ratification`**（依 `forget-anti-rollback-recovery-addendum.md`），在 Owner D 与 Owner I 联合批准前必须（MUST）默认 Fail-Closed | 回退至 `RestoreFenced` 重新校验 Anchor 与 Witness；严禁（MUST NOT）跳过校验 |
| 3. `DomainWatermarksReconciled` | `DomainWatermarksReconciled -> ProjectionsPurgedOrRebuilt`（失败转 `Quarantined`） | 按 `D4 -> D1 -> D2 -> D3 -> D5` 锁序对账完成；全量 `required = 1` 域持有当前 `ForgetFence` 与 `PermissionEpoch` 证明及参与者幂等键 | 保持 `RestoreFenced`；按幂等键重跑未确认域对账 |
| 4. `ProjectionsPurgedOrRebuilt` | `ProjectionsPurgedOrRebuilt -> RestoreActivated`（失败转 `Quarantined`） | 派生投影 FTS5（`D2`）与向量索引（`D3`）已按当前 `ForgetFence` 清理或重建 | 保持 `RestoreFenced` 并复核投影水位；严禁（MUST NOT）暴露未清理投影 |
| 5. `RestoreActivated` | 本周期终态（下次恢复/崩溃重入 `RestoreFenced`） | 阶段 1-4 持久化提交且双端复核通过；释放常规流量门控 | 激活证明一致可正常启动；任一域/围栏失配必须（MUST）重入 `RestoreFenced` |
| `Quarantined` | 显式 `Quarantined -> RestoreFenced`（仅限管理员授权审计指令） | 校验失败、Witness 脑裂/不可达、`required = 1` 不可用或回滚风险触发；恢复必须（MUST）写入不可篡改审计证据、全量重置进度至 `RestoreFenced`，且严禁（MUST NOT）复用失效或跨重启 Witness 证明 | 永久 Fail-Closed 隔离；严禁（MUST NOT）自动自愈 |

## 3. 双 Witness 独立故障域确定性仲裁

1. **故障域独立性**：`LocalHardwareWitness`（Phase 1 Local-first 离线配置档，锚定 TPM/Secure Enclave/硬件防回滚 Keychain）与 `CloudExternalWitness`（独立于本地主机与备份域的在线/多设备配置档）必须（MUST）保持独立信任根，严禁（MUST NOT）互相冒充。
2. **离线租约与脑裂 Fail-Closed**：离线云同步模式必须（MUST）强制 `max_offline_witness_sync_lease_ms > 0` 并绑定不可回滚单调时钟。任一必需 Witness 不可达、租约过期、单调时钟不可验证或本地/云端水位代际脑裂，必须（MUST）Fail-Closed 转入 `Quarantined`。

## 4. `required = 1` 单域不可用阻断语义

当部分域已提交而任一 `required = 1` 关键存储域不可用或超时时，协调器必须（MUST）立即阻断向 `DomainWatermarksReconciled` 或 `RestoreActivated` 推进，保持 `RestoreFenced`（或转入 `Quarantined`），持久化滞留域补偿状态，且严禁（MUST NOT）静默降级、跳过缺失域或返回假成功。

## 5. 逐阶段崩溃注入与负向边界验收矩阵

| 用例 ID | 注入故障 / 负向前置条件 | 预期状态 / 错误语义 |
| --- | --- | --- |
| `CIX-01` | 阶段 1-4 提交前崩溃重启 | 保持/回退 `RestoreFenced`；零自动激活、零暴露未清理投影 |
| `CIX-02` | Witness 不可达、租约过期或本地/云端脑裂 | 立即 Fail-Closed 转入 `Quarantined`；`ABORTED_ROLLBACK_DETECTED` |
| `CIX-03` | `Quarantined` 重启复用既有 Witness 证明 | 拒绝放行；必须（MUST）经管理员审计重触发并从 `RestoreFenced` 全量重验 |
| `CIX-04` | 部分域已提交后任一 `required = 1` 域不可用 | 阻断在 `RestoreFenced`/`Quarantined` 并持久化滞留状态；零静默跳过或假成功 |
| `CIX-05` | 逆序加锁（如 `D1 -> D4`）或绕过未批准 `tombstone_retention_ttl` 边界 | Fail-Closed 拒绝；严格保持 `Pending Joint D/I Ratification` 边界 |
