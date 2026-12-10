---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责）；Owner D/F/G（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-407/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3488（SEC16-05）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_id: "security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_keywords:
      - "permission-epoch"
      - "partitioning"
      - "high-fanout-revocation"
      - "sec16-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
    en: "docs/en/09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
---

# Phase 2 分片 `PermissionEpoch`、高扇出撤销传播与脑裂隔离/单调重连契约

- 源规范：[规范性原文](../../../09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md)
- 源版本：e16931cb7298d116cce03972fb774e2053cf9a11
- 责任人：Owner I（主责，安全/鉴权）；Owner D（Memory Brain）；Owner F（运行时）；Owner G（存储/上下文）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3488`（`SEC16-05`）；同域政策前伞单 `#1872`；不变量 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/principal-actor-and-authorization-contract.md`（L267）、`09-security-governance/scope-and-revocation-policy.md`（L245）；与 `SEC16-01`（`#3484`）及 `SEC13-02`（`#3381`）协同。

## 1. 范围、基线锚点与延后上游合入清单

本配套契约收口 Issue `#3488`（`SEC16-05`，同域政策前伞单 `#1872`，不变量 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`）的规范缺口。本契约定义 `PartitionedPermissionEpochKey` 与零降级 Phase 1 至 Phase 2 迁移、`HighFanoutRevocationPropagationContract` 分层推拉混合树与三级队列抢占、四态 `SplitBrainQuarantineAndRejoinFSM` 验证器状态机，以及可证伪红队验收门禁 `GATE-SEC16-05-01` 至 `GATE-SEC16-05-06`。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），且不修改运行时代码（`rust-impl-out-of-scope`）。

为保证与当前并发打开的 PR 保持 100% 零文件碰撞，对 `09-security-governance/principal-actor-and-authorization-contract.md`（L267）与 `09-security-governance/scope-and-revocation-policy.md`（L245）的最小回链修改明确延后至 Stage 2 机械折入。

## 2. `PartitionedPermissionEpochKey` 与零降级迁移

1. 每个 Phase 2 分片权限纪元证明必须（MUST）绑定确定性签名元组 `(tenant_partition_id, policy_domain_id, partition_epoch: u64, global_security_floor_epoch: u64, epoch_signature, key_id)`，其中 `policy_domain_id` 必须（MUST）取值于 `{MEMORY_BRAIN_D, RUNTIME_EXEC_F, STORAGE_CTX_G, AUTH_CONTROL_I}`。
2. `PartitionedPermissionEpochKey` 必须（MUST）严格与 Owner D 的 `authoritative_forget_fence_generation` 以及 Owner G 的 `barrier_epoch` 保持正交；任一字段均不得（MAY NOT / MUST NOT）相互替代。
3. **零降级切流**：从 Phase 1 全局标量最大值 `E_p1_max` 切流时，全部分片必须（MUST）初始化为 `partition_epoch = E_p1_max + 1` 且 `global_security_floor_epoch = E_p1_max + 1`。一旦启用，任何低于 `global_security_floor_epoch` 的 Phase 1 标量令牌必须（MUST）失败封闭并返回 `DENY_EPOCH_DOWNGRADE`，任何跨分片重放或元组不匹配必须（MUST）失败封闭并返回 `DENY_PARTITION_MISMATCH`。

## 3. `HighFanoutRevocationPropagationContract`

1. **有界深度推拉混合拓扑**：撤销传播必须（MUST）采用 `Authority -> Regional Relay -> Leaf Verifier` 分层树形结构且最大树深 `<= 3`。低延迟签名增量推送（RFC 8935 / OpenID CAEP 风格）必须（MUST）与带 ACK 的认证拉取水位校验（RFC 8936 风格）配对，在检测到纪元空洞、租约过半或重连时自动触发拉取校验。
2. **三级带宽隔离与抢占**：
   - `EMERGENCY_REVOCATION`：必须（MUST）强制预留 `>= 40%` 传播通道容量并严格抢占低优先级队列。
   - `STANDARD_REVOCATION`：必须（MUST）按 `tenant_partition_id` 执行令牌桶限流与纪元合并，确保噪声租户严禁（MUST NOT）队头阻塞紧急撤销或无关分片。
   - `BACKGROUND_SYNC`：尽力对账队列，严格让位于紧急与标准队列。
3. **SLA 校准诚实性（`I-22` `[TO_VALIDATE]`）**：`p99_propagation_ms`、`max_fanout_branching_factor` 与 `watermark_lease_ttl_ms` 必须（MUST）显式标注 `[TO_VALIDATE]` 直至绑定可复现拓扑实测基准。与 `SEC16-01` 联动，所有验证器必须（MUST）强制执行 `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)`。

## 4. `SplitBrainQuarantineAndRejoinFSM`（四态验证器状态机）

每个 Leaf Verifier 与 Regional Relay 必须（MUST）实现以下四态单调失败封闭状态机：

`HEALTHY_SYNCED -> RESYNC_GRACE -> QUARANTINED_FAIL_CLOSED -> REJOIN_VERIFIED -> HEALTHY_SYNCED`

| 状态 | 进入条件 | 鉴权行为 | 退出要求 |
|---|---|---|---|
| `HEALTHY_SYNCED` | 心跳水位租约在有效 TTL 内 | 允许基于已验证分片纪元执行正常鉴权。 | 丢失心跳或检测纪元空洞时转入 `RESYNC_GRACE`。 |
| `RESYNC_GRACE` | 水位租约过半或单次心跳缺失 | 触发认证拉取重同步；本地放行严格受剩余 `CLOCK_MONOTONIC` 租约约束。 | 拉取校验通过返回 `HEALTHY_SYNCED`，或于 `watermark_lease_ttl_ms + 1 ms` 转入 `QUARANTINED_FAIL_CLOSED`。 |
| `QUARANTINED_FAIL_CLOSED` | 心跳水位租约过期、冷启动或崩溃重启 | 必须（MUST）立即清空本地 `ALLOW` 缓存，并对 100% 本地 `ALLOW` 尝试返回 `DENY_VERIFIER_QUARANTINED`。 | 必须（MUST）拉取绑定一次性 `rejoin_nonce` 的全新 `SignedMonotonicFloorProof`；仅靠 Push 增量严禁（MUST NOT）退出隔离。 |
| `REJOIN_VERIFIED` | `SignedMonotonicFloorProof` 确认 `global_security_floor_epoch` 与各分片纪元单调不回退 | 在通过 1 次连续干净心跳与审计落盘前保持失败封闭。 | 完成干净心跳与审计落盘后转入 `HEALTHY_SYNCED`。 |

## 5. 失败封闭错误码与幂等性（`I-16`）

| 错误码 | 触发条件 | 强制处置 |
|---|---|---|
| `DENY_PARTITION_MISMATCH` | 跨分片纪元证明重放或 `(tenant_partition_id, policy_domain_id)` 不匹配 | 失败封闭拒绝；零缓存更新。 |
| `DENY_EPOCH_DOWNGRADE` | Phase 1 标量或分片纪元低于 `global_security_floor_epoch` | 失败封闭拒绝并触发降级安全告警。 |
| `DENY_VERIFIER_QUARANTINED` | 验证器处于 `QUARANTINED_FAIL_CLOSED` 或 `REJOIN_VERIFIED` 时发起求值 | 100% 拒绝本地 `ALLOW`。 |
| `ERR_REJOIN_NONCE_INVALID` | `SignedMonotonicFloorProof` 缺失、过期或重放 `rejoin_nonce` | 保持验证器处于 `QUARANTINED_FAIL_CLOSED`。 |
| `ERR_PROPAGATION_DEPTH_EXCEEDED` | 中继树深度超过 3 跳 | 失败封闭拒绝中继注册。 |

重复投递已应用的 `(tenant_partition_id, policy_domain_id, partition_epoch)` 元组必须（MUST）严格幂等（`I-16`），零状态回退。

## 6. 可证伪红队验收门禁

1. **`GATE-SEC16-05-01`（跨租户风暴隔离）**：向 `(tenant_A, MEMORY_BRAIN_D)` 注入高频撤销风暴，无关 `(tenant_B, MEMORY_BRAIN_D)` 与 `(tenant_A, RUNTIME_EXEC_F)` 必须（MUST）保持 0 缓存失效与 0 纪元递增。
2. **`GATE-SEC16-05-02`（跨分片混淆与降级拦截）**：跨分片重放合法签名证明或提交低于 `global_security_floor_epoch` 的 Phase 1 标量令牌，100% 尝试必须（MUST）返回 `DENY_PARTITION_MISMATCH` 或 `DENY_EPOCH_DOWNGRADE`。
3. **`GATE-SEC16-05-03`（脑裂租约过期失败封闭）**：将验证器断网隔离超过 `watermark_lease_ttl_ms + 1 ms` 必须（MUST）强制转入 `QUARANTINED_FAIL_CLOSED` 且保持 0 次本地 `ALLOW`。
4. **`GATE-SEC16-05-04`（单调重连与防重放）**：缺失 `rejoin_nonce`、重放旧 `rejoin_nonce` 或仅靠 Push 增量尝试退出隔离必须（MUST）保持 `QUARANTINED_FAIL_CLOSED`；重复投递同一纪元必须（MUST）严格幂等（`I-16`）。
5. **`GATE-SEC16-05-05`（紧急撤销抢占与背压）**：在 `STANDARD_REVOCATION` 饱和压测下，`EMERGENCY_REVOCATION` 必须（MUST）保持 `>= 40%` 预留带宽且不被噪声租户队头阻塞。
6. **`GATE-SEC16-05-06`（`I-23`/`I-24` 双语对等与 `I-22` 诚实性）**：EN 与 ZH-CN 镜像必须（MUST）在四态 FSM、错误码与 `[TO_VALIDATE]` SLA 标签上保持 1:1 对等。

## 7. 规范性外部标准与参考资料

- Google Zanzibar（USENIX ATC 2019）：命名空间分片 ACL、一致性令牌与心跳水位
- IETF RFC 8417（SET）、RFC 8935（推送 SET 投递）与 RFC 8936（拉取 SET 投递）
- OpenID Shared Signals Framework 1.0 Final 与 OpenID CAEP 1.0 Final
- Envoy `ext_authz` Filter：`failure_mode_allow: false` 失败封闭语义
- AWS Cedar（`arXiv:2403.04651`）与 AuthZed SpiceDB 架构
