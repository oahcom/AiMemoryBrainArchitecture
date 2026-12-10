---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（Owner I 主责；Owner D、Owner F、Owner G 会签；候选契约待 Owner 裁决）"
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
        - "AID-2027-420；Issue #3488 (SEC16-05)；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选架构契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "Phase 2 分片 PermissionEpoch、高扇出撤销传播与脑裂隔离/单调重连候选契约"
    canonical_scope_id: "security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_keywords:
      - "permission-epoch"
      - "partitioning"
      - "high-fanout-revocation"
      - "split-brain-quarantine"
      - "SEC16-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
---

# Phase 2 分片 PermissionEpoch、高扇出撤销传播与脑裂隔离/单调重连契约（SEC16-05）

> **契约状态：** 候选 / 待 Owner 裁决（`Draft`、`Unverified`、`Non-Canonical`、`Informative`）。本规范在 Pure-Arch 边界下定义 Issue #3488（`SEC16-05`）的 Phase 2 `PermissionEpoch` 分片拓扑、高扇出撤销传播与脑裂隔离/单调重连架构，不声称任何运行时实现，且严守既有规范不变量集合 `I-01`–`I-24`。

- 源规范：[规范性原文](../../../09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md)
- 源版本: a1cb563017451fc28be7e2516c153337d9cd5519

## 1. 范围、锚点对齐与去重边界

本契约收敛以下既有锚点中留作 Phase 2 候选的缺口：

- `09-security-governance/principal-actor-and-authorization-contract.md`（第 267 行：`epoch partitioning` 与 `consistency SLAs` 留作 `CANDIDATE (Phase 2)`）
- `09-security-governance/scope-and-revocation-policy.md`（第 245 行：高扇出传播细节留作 `CANDIDATE (Phase 2)`）
- 基线提交 `dee449a0c`（`#3259`）：建立了 Phase 1 单全局标量 `i_permission_epoch` 有界重同步超时与域隔离 Fail-Closed，尚未覆盖分片、高扇出与分区脑裂。

- **Stage 1（本 PR，零碰撞纯增补）：** 新建本独立规范及其 1:1 `docs/en/` 与 `docs/zh-CN/` 双语镜像，不修改高冲突既有文件。
- **Stage 2（既有重叠 OPEN PR 合入后最小回链）：** 在 `principal-actor-and-authorization-contract.md` 与 `scope-and-revocation-policy.md` 中补齐最小指针。
- **去重边界：** 与 `SEC13-02`（`#3381` JointEpochVector）、`SEC15-02`（`#3447` 委托链风暴熔断）、`PG5-04`（`#3478` Owner Snapshot 密钥撤销）零重叠。
- **关联规范不变量：** `I-13`（Scope/租户隔离）、`I-16`（幂等传播与重连）、`I-20`（遗忘与撤销覆盖）、`I-22`（传播 SLA 绑定可复现硬件/拓扑测量并显式标 `TO_VALIDATE`）、`I-23` / `I-24`（双语对等）。

## 2. `PartitionedPermissionEpochKey` 与零降级迁移

1. **确定性分片元组：** 每个 Phase 2 权限纪元证明 MUST 绑定签名元组：
   $$\big(\text{tenant\_partition\_id},\ \text{policy\_domain\_id},\ \text{partition\_epoch}: \text{u64},\ \text{global\_security\_floor\_epoch}: \text{u64},\ \text{epoch\_signature},\ \text{key\_id}\big)$$
   其中 `policy_domain_id` $\in \{\text{MEMORY\_BRAIN\_D},\ \text{RUNTIME\_EXEC\_F},\ \text{STORAGE\_CTX\_G},\ \text{AUTH\_CONTROL\_I}\}$。
2. **跨层纪元正交性：** `PartitionedPermissionEpochKey` 严格保持与 `authoritative_forget_fence_generation`（Owner D）及 `barrier_epoch`（Owner G）正交，互不可替代。
3. **Phase 1 零降级切流：**
   - 从 Phase 1 全局标量最大值 $E_{\text{p1\_max}}$ 切流时，全部分片初始值及全局安全下界均设为 $\text{global\_security\_floor\_epoch} = E_{\text{p1\_max}} + 1$。
   - 一旦启用 Phase 2 分片，任何低于 `global_security_floor_epoch` 的旧 Phase 1 标量令牌 MUST Fail-Closed 返回 `DENY_EPOCH_DOWNGRADE`。
   - 任何 `(tenant_partition_id, policy_domain_id)` 与目标请求不匹配的跨分片重放 MUST Fail-Closed 返回 `DENY_PARTITION_MISMATCH`。

## 3. `HighFanoutRevocationPropagationContract`

1. **分层树形混合推拉架构（最大树深 $\le 3$）：**
   - 拓扑：`Authority -> Regional Relay -> Leaf Verifier`（最大树深 $\le 3$）。
   - **推送路径（RFC 8935 / OpenID CAEP 风格）：** 沿中继树向下推送低延迟签名增量撤销事件。
   - **拉取路径（RFC 8936 风格带 ACK 水位轮询）：** 检测到纪元空洞、租约过半或重连时触发，即使网络静默丢包也能保证有界陈旧。
   - 重复投递同一纪元严格幂等（`I-16`）。
2. **三级带宽隔离队列：**
   - **`EMERGENCY_REVOCATION`：** 强制预留 $\ge 40\%$ 链路/队列带宽，并对低优先级队列严格抢占。
   - **`STANDARD_REVOCATION`：** 按 `tenant_partition_id` 令牌桶限流与纪元合并，防止噪声租户对无关租户或紧急撤销造成队头阻塞。
   - **`BACKGROUND_RECONCILE`：** 尽力而为的后台追赶流量，严格让位于紧急与标准撤销通道。
3. **SLA 信封（`I-22` `TO_VALIDATE`）与 `SEC16-01` 联合封顶：**
   - `p99_propagation_ms`：`TO_VALIDATE`（升级前须绑定可复现硬件/拓扑实测基线）。
   - `max_fanout_branching_factor`：`TO_VALIDATE`。
   - `watermark_lease_ttl_ms`：`TO_VALIDATE`。
   - **联合租约封顶（对齐 `SEC16-01`）：** 当 `SEC16-01` 决策租约启用时，验证器 MUST 执行：
     $$\text{effective\_lease\_ttl\_ms} \le \min(\text{decision\_lease\_ttl\_ms}, \text{watermark\_lease\_ttl\_ms})$$

## 4. `SplitBrainQuarantineAndRejoinFSM`（四态验证器状态机）

每个验证器执行严格四态 Fail-Closed 生命周期：

`HEALTHY_SYNCED -> RESYNC_GRACE -> QUARANTINED_FAIL_CLOSED -> REJOIN_VERIFIED -> HEALTHY_SYNCED`

| 状态 | 进入条件 | 本地 `ALLOW` 策略 | 强制状态迁移 |
|---|---|---|---|
| `HEALTHY_SYNCED` | 有效心跳水位租约未过期（`CLOCK_MONOTONIC`） | 在有效纪元与租约窗口内允许 | 心跳丢失或检测到纪元空洞 -> `RESYNC_GRACE` |
| `RESYNC_GRACE` | 在剩余 `watermark_lease_ttl_ms` 窗口内拉取水位 | 仅允许至 `watermark_lease_ttl_ms` 到期前 | 收到有效水位 ACK -> `HEALTHY_SYNCED`；租约过期（`watermark_lease_ttl_ms + 1 ms`）-> `QUARANTINED_FAIL_CLOSED` |
| `QUARANTINED_FAIL_CLOSED` | 水位租约过期、分区超时或冷启动/崩溃重启 | **100% 禁止**；立即清空本地 `ALLOW` 缓存并返回 `DENY_VERIFIER_QUARANTINED` | 严禁仅靠 Push 增量退出；必须经认证拉取绑定一次性 `rejoin_nonce` 的 `SignedMonotonicFloorProof` -> `REJOIN_VERIFIED` |
| `REJOIN_VERIFIED` | 已验签绑定新鲜一次性 `rejoin_nonce` 的 `SignedMonotonicFloorProof`，确认 `global_security_floor_epoch` 与各分片 `partition_epoch` 单调不回退 | **仍保持 Fail-Closed** 直至通过 1 次连续干净心跳与审计落盘 | 通过 1 次连续干净心跳 + 审计记录 -> `HEALTHY_SYNCED`；任何回退或 nonce 重放 -> `QUARANTINED_FAIL_CLOSED` |

## 5. 可证伪红队验收门禁（纯架构规范级）

- **`GATE-SEC16-05-01`（跨租户风暴隔离）：** 向 `(tenant_A, MEMORY_BRAIN_D)` 注入高频撤销风暴，无关 `(tenant_B, MEMORY_BRAIN_D)` 与 `(tenant_A, RUNTIME_EXEC_F)` 必须 0 缓存失效、0 纪元递增。
- **`GATE-SEC16-05-02`（跨分片混淆与降级拦截）：** 跨分片重放合法签名证明或提交低于 `global_security_floor_epoch` 的 Phase 1 标量令牌，100% 返回 `DENY_PARTITION_MISMATCH` / `DENY_EPOCH_DOWNGRADE`。
- **`GATE-SEC16-05-03`（脑裂租约过期 Fail-Closed）：** 将验证器断网隔离超过 `watermark_lease_ttl_ms + 1 ms`，必须转入 `QUARANTINED_FAIL_CLOSED` 且 0 次本地 `ALLOW`（`DENY_VERIFIER_QUARANTINED`）。
- **`GATE-SEC16-05-04`（单调重连与防重放）：** 缺失 `rejoin_nonce` 绑定 `SignedMonotonicFloorProof`、重复使用旧 `rejoin_nonce` 或仅靠 Push 增量尝试退出隔离，100% 保持 `QUARANTINED_FAIL_CLOSED`；重复投递同一纪元严格幂等（`I-16`）。
- **`GATE-SEC16-05-05`（紧急撤销抢占与背压）：** 在 `STANDARD_REVOCATION` 饱和压测下，`EMERGENCY_REVOCATION` 保持 $\ge 40\%$ 预留带宽并不被噪声租户队头阻塞。
- **`GATE-SEC16-05-06`（`I-23`/`I-24` 双语对等与 `I-22` 诚实性）：** EN/ZH 双语镜像、四态 FSM、错误码与 `TO_VALIDATE` SLA 标签 100% 对齐。

## 6. 一手参考资料

- Google Zanzibar (USENIX ATC 2019)（`https://www.usenix.org/system/files/atc19-pang.pdf`）
- IETF RFC 8417 (SET)（`https://www.rfc-editor.org/info/rfc8417/`）、RFC 8935 (Push SET)（`https://www.rfc-editor.org/info/rfc8935/`）、RFC 8936 (Poll SET)（`https://www.rfc-editor.org/info/rfc8936/`）
- OpenID Shared Signals Framework 1.0 Final（`https://openid.net/specs/openid-sharedsignals-framework-1_0-final.html`）与 OpenID CAEP 1.0 Final（`https://openid.net/specs/openid-caep-1_0-final.html`）
- Envoy `ext_authz` Filter（`failure_mode_allow: false`）（`https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter`）
- AWS Cedar（`https://arxiv.org/abs/2403.04651`）与 AuthZed SpiceDB Architecture（`https://authzed.com/blog/spicedb-architecture`）
