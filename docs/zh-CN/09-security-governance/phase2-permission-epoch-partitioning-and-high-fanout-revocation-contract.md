---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选 SEC16-05 契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-410；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3488 的候选 SEC16-05 契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_id: "security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_keywords:
      - "authorization"
      - "permission-epoch"
      - "partitioning"
      - "revocation"
      - "phase-2"
      - "sec16-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
---

- 源规范：[规范性原文](../../../09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md)
- 源版本：08d4e8891544f53b1b6ffeeff8c39481466dab63

# Phase 2 分片 PermissionEpoch 与高扇出撤销传播契约

> **决策记录状态：** 候选架构契约（`SEC16-05`，Issue `#3488`），目标分支 `release/2026-12-10`。本文档处于 `Draft`、`Unverified`、`Non-Canonical`、`Informative` 状态，待 Owner 裁决。不声称任何 Rust 实现或运行时符合性（`rust-impl-out-of-scope`）。

## 1. 范围、不变量与锚点

本契约关闭 `09-security-governance/principal-actor-and-authorization-contract.md`（L267）中留作 Phase 2 `CANDIDATE` 的 `epoch partitioning` 与 `consistency SLAs`，以及 `09-security-governance/scope-and-revocation-policy.md`（L245）中的高扇出撤销传播边界，并扩展 Phase 1 单全局标量 `i_permission_epoch` 基线（`dee449a0c`）。

- **专题 / Owner**：`SEC16-05` — `Owner I`（主责：安全、鉴权）、`Owner D`（Memory Brain）、`Owner F`（运行时）、`Owner G`（存储/上下文）。
- **绑定不变量（严格限定在 `I-01..I-24`）**：`I-13`（Scope 与租户隔离）、`I-16`（幂等传播与重连）、`I-20`（遗忘与撤销覆盖）、`I-22`（传播 SLA 信封标记 `TO_VALIDATE`）、`I-23` / `I-24`（1:1 双语对等）。
- **去重边界**：与 `SEC13-02`（`#3381`）、`SEC15-02`（`#3447`）、`PG5-04`（`#3478`）及 `SEC16-01`（`#3484`）正交无重叠。

## 2. 分片权限纪元键与零降级切换

1. 每份 Phase 2 纪元声明 MUST 携带确定性元组：
   `(tenant_partition_id, policy_domain_id in {MEMORY_BRAIN_D, RUNTIME_EXEC_F, STORAGE_CTX_G, AUTH_CONTROL_I}, partition_epoch: u64, global_security_floor_epoch: u64, epoch_signature, key_id)`。
2. `PartitionedPermissionEpochKey` MUST 与 `authoritative_forget_fence_generation`（`Owner D`）及 `barrier_epoch`（`Owner G`）保持严格正交，且 MUST NOT 相互替代。
3. **零降级切换**：从 Phase 1 标量 `E_p1_max` 切流时，所有分片初始纪元与 `global_security_floor_epoch` MUST 设为 `E_p1_max + 1`。任何低于 `global_security_floor_epoch` 的旧标量令牌 MUST Fail-Closed 返回 `DENY_EPOCH_DOWNGRADE`，跨分片不匹配 MUST Fail-Closed 返回 `DENY_PARTITION_MISMATCH`。

## 3. 高扇出撤销传播契约

1. 撤销传播 MUST 采用三层树形混合架构（`Authority -> Regional Relay -> Leaf Verifier`，最大树深 `<= 3`），将 RFC 8935 / CAEP 风格签名增量推送与检测纪元空洞、租约过半或重连时的 RFC 8936 风格带 ACK 拉取水位校验相结合。
2. 带宽隔离 MUST 强制执行三级优先级队列：
   - `EMERGENCY_REVOCATION`：MUST 预留 `>= 40%` 抢占式带宽（`TO_VALIDATE`）。
   - `STANDARD_REVOCATION`：MUST 按 `tenant_partition_id` 实施令牌桶限流与纪元合并，确保噪声租户 MUST NOT 阻塞紧急撤销。
   - `BACKGROUND_SYNC`：优先级低于 `STANDARD_REVOCATION` 的尽力而为对账。
3. 传播 SLA 信封（`p99_propagation_ms`、`max_fanout_branching_factor`、`watermark_lease_ttl_ms`）MUST 保持标记为 `TO_VALIDATE`（`I-22`）。与 `SEC16-01` 联动时，MUST 满足 `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)`。

## 4. 脑裂隔离与单调重连状态机

1. 叶子验证器 MUST 实现四态状态机：`HEALTHY_SYNCED -> RESYNC_GRACE -> QUARANTINED_FAIL_CLOSED -> REJOIN_VERIFIED -> HEALTHY_SYNCED`。
2. 当心跳水位租约过期或重同步宽限超时时，验证器 MUST 转入 `QUARANTINED_FAIL_CLOSED`、清空本地 `ALLOW` 缓存，且 MUST NOT 签发本地 `ALLOW` 决策（`DENY_VERIFIER_QUARANTINED`）。
3. 退出 `QUARANTINED_FAIL_CLOSED`（或冷启动/崩溃重启恢复）MUST 经认证拉取绑定一次性 `rejoin_nonce` 的 `SignedMonotonicFloorProof`（校验 `global_security_floor_epoch` 与各分片 `partition_epoch` 单调不回退），随后在 `REJOIN_VERIFIED` 通过 1 次连续干净心跳并落盘审计记录后方可恢复服务。

## 5. 红队验收门禁（`GATE-SEC16-05-01`–`06`）

| 门禁 | 场景 | 强制验证结果 |
|---|---|---|
| `GATE-SEC16-05-01` | 对 `(tenant_A, MEMORY_BRAIN_D)` 注入高频撤销风暴 | MUST 对 `(tenant_B, MEMORY_BRAIN_D)` 与 `(tenant_A, RUNTIME_EXEC_F)` 产生 0 次缓存失效与 0 次纪元递增 |
| `GATE-SEC16-05-02` | 跨分片证明重放或 Phase 1 令牌 `< global_security_floor_epoch` | MUST 返回 `DENY_PARTITION_MISMATCH` 或 `DENY_EPOCH_DOWNGRADE` |
| `GATE-SEC16-05-03` | 验证器网络分区超过 `watermark_lease_ttl_ms + 1 ms` | MUST 进入 `QUARANTINED_FAIL_CLOSED` 且本地 `ALLOW` 为 0 次 |
| `GATE-SEC16-05-04` | 缺失/复用 `rejoin_nonce` 或尝试仅靠 Push 退出隔离 | MUST 保持 `QUARANTINED_FAIL_CLOSED`；重复投递同一纪元 MUST 幂等（`I-16`） |
| `GATE-SEC16-05-05` | `STANDARD_REVOCATION` 饱和压测 | `EMERGENCY_REVOCATION` MUST 保持 `>= 40%` 预留带宽且无队头阻塞 |
| `GATE-SEC16-05-06` | `I-23`/`I-24` 双语对等与 `I-22` 诚实性 | EN/ZH 镜像、四态状态机与 `TO_VALIDATE` SLA 标签 MUST 1:1 对齐 |
