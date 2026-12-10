---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: "Owner C（主责）；Owner G/H/D/I（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-408/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3723（PG7-01）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "adapter-reconnect-fence-first-and-retry-provenance-contract"
    canonical_scope_id: "agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract"
    canonical_scope_keywords:
      - "adapter-reconnect"
      - "fence-first"
      - "retry-provenance"
      - "pg7-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
    en: "docs/en/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
---

# 适配器先围栏重连对账、重启完整性引导、推理边界重试血缘与部分应用拒收契约

- 源规范：[规范性原文](../../../07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md)
- 源版本：40bc035032650fd4a36eca9b9cd4c2c9311ba17d
- 责任人：Owner C（主责，Agent 集成）；Owner G / H / D / I（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3723`（`Wave PG7-01`）；同域政策前伞单 `#1873`；不变量 `I-09`、`I-10`、`I-11`、`I-13`、`I-17`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`07-agent-integration/inference-boundary-model.md`（L152、L209、L211–240）、`07-agent-integration/applied-evidence-contract.md`（L55–125）、`07-agent-integration/agent-integration-overview.md`（L291–292、L408、L530–533）、`07-agent-integration/delivery-replay-and-currentness.md`。

## 1. 范围、零重叠委托边界与延后上游合入清单

本配套契约收口 Issue `#3723`（`Wave PG7-01`，同域政策前伞单 `#1873`，不变量 `I-09`、`I-10`、`I-11`、`I-13`、`I-17`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`）的规范缺口。本契约定义 `adapter-reconnect-bootstrap/v1`、`inference-boundary-correlation/v1`、`partial-application-outcome/v1`、11 项失败封闭错误码以及可证伪验收门禁 `GATE-PG7-01-01` 至 `GATE-PG7-01-06`。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），且不修改运行时代码（`rust-impl-out-of-scope`）。

零重叠委托边界：
- 委托 `PG2`（`#3365`）负责端到端会话隔离与基础适配器能力档位。
- 委托 `PG4`（`#3425`）负责受管上下文区域 `v1+sha-256` 字节流与边界租约。
- 委托 `PG5`（`#3477`）负责区域注册表证明与中间件最终请求可见性分档。

为保证与当前并发打开的 PR 保持 100% 零文件碰撞，对 `07-agent-integration/inference-boundary-model.md`、`07-agent-integration/applied-evidence-contract.md` 与 `07-agent-integration/agent-integration-overview.md` 的最小回链修改明确延后至 Stage 2 机械折入。

## 2. `adapter-reconnect-bootstrap/v1`（先围栏重连与重启完整性引导）

1. **强制单向引导状态机**：每个重连或重启的适配器必须（MUST）严格按 `AUTHENTICATED -> FENCE_ENFORCED -> STATE_VERIFIED | UNTRUSTED -> DELTA_RECONCILE | FORCED_FULL_SNAPSHOT` 推进。未进入 `FENCE_ENFORCED` 前严禁服务任何读、上下文组装或提交请求，触发时必须（MUST）失败封闭并返回 `ERR_RECONNECT_FENCE_NOT_ENFORCED`。
2. **对齐的 `ForgetFence` 新鲜度字段**：适配器必须（MUST）校验与 `delivery-replay-and-currentness.md` 一致的四字段 `ForgetFence` 新鲜度集合——`forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`forget_fence_namespace_ref`、`target_set_digest` 与 `forget_fence_generation_high_water`——并叠加 `permission_epoch` 校验。任一证明缺失或代次滞后必须（MUST）失败封闭并返回 `ERR_RECONNECT_FORGET_FENCE_UNMET` 或 `ERR_RECONNECT_PERMISSION_EPOCH_STALE`。
3. **重启本地状态完整性核验**：持久化本地适配器状态在重启引导阶段必须（MUST）通过带密钥 MAC 校验（`state_integrity_mac`）。任一 MAC 校验失败或摘要篡改必须（MUST）将本地状态标记为 `UNTRUSTED`、清空本地缓存、返回 `ERR_RESTART_STATE_INTEGRITY_FAILED` 并强制执行 `FORCED_FULL_SNAPSHOT`。
4. **离线保留窗口硬上限（`I-22` `[TO_VALIDATE]`）**：`max_offline_retention_seconds` `[TO_VALIDATE]` 与 `max_stale_use_window_seconds` `[TO_VALIDATE]` 必须（MUST）约束离线缓存复用；超出任一窗口必须（MUST）撤销离线复用资格并返回 `ERR_OFFLINE_CACHE_RETENTION_EXPIRED`。

## 3. `inference-boundary-correlation/v1`（推理边界调用关联与重试血缘）

1. **边界调用标识**：每次推理边界组装必须（MUST）生成全新 UUIDv7 `boundary_invocation_id`。`inference_request_id` 必须（MUST）显式区分 `EXPOSED` 与 `RUNTIME_UNEXPOSED`；严禁伪造外部提供商请求 ID，缺失或伪造必须（MUST）失败封闭并返回 `ERR_INFERENCE_CORRELATION_MISSING`。
2. **在途不可变性**：每个活跃推理上下文快照必须（MUST）强制 `in_flight_immutable: true`。任何企图原地改标或静默替换在途上下文快照的操作必须（MUST）立即拒绝并返回 `ERR_INFLIGHT_RELABEL_VIOLATION`，同时写入安全审计轨迹。
3. **二值重试血缘枚举**：每次重试必须（MUST）显式声明 `SAME_VERSION_REUSE`（精确复用同一 `context_version` 与摘要）或 `REASSEMBLED_NEWER_VERSION`（指向新 `context_version` 并携带显式前驱 `prior_boundary_invocation_id`）。摘要不符或前驱链断裂必须（MUST）拒绝并返回 `ERR_RETRY_PROVENANCE_MISMATCH`。

## 4. `partial-application-outcome/v1`（部分应用失败封闭拒收）

1. **默认原子回滚（`REJECT_DEFAULT`）**：在默认模式 `REJECT_DEFAULT` 下，任一受管区域应用失败必须（MUST）原子回滚整批变更且严禁（MUST NOT）上报 `Applied`（`I-10`、`I-11`），返回 `ERR_PARTIAL_APPLY_REJECTED_DEFAULT`。
2. **显式按条目选择退出隔离（`EXPLICIT_PER_ENTRY_OPT_IN`）**：当按条目显式授权 `EXPLICIT_PER_ENTRY_OPT_IN` 时，部分成功仅允许（MAY）产出终态 `PARTIAL_APPLIED_UNVERIFIED` 且硬编码锁定 `g_applied_projection_eligible: false`。永久禁止通过重试或聚合将其升级为 `g_applied_projection_eligible: true`（`I-18`），触发时必须（MUST）返回 `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN`。

## 5. 失败封闭错误码表

| 错误码 | 触发条件 | 强制处置 |
|---|---|---|
| `ERR_RECONNECT_FENCE_NOT_ENFORCED` | 未完成 `FENCE_ENFORCED` 即发起对账或推理组装 | 拒绝并中止会话引导。 |
| `ERR_RECONNECT_PERMISSION_EPOCH_STALE` | 本地 `permission_epoch` 落后于权威水位 | 阻断复用；强制重新鉴权与快照同步。 |
| `ERR_RECONNECT_FORGET_FENCE_UNMET` | 四字段 `ForgetFence` 新鲜度证明缺失或代次不足 | 失败封闭隔离并丢弃受污染本地缓存。 |
| `ERR_RESTART_STATE_INTEGRITY_FAILED` | 重启本地状态 `state_integrity_mac` 校验失败或摘要篡改 | 置 `UNTRUSTED`、清空缓存并执行 `FORCED_FULL_SNAPSHOT`。 |
| `ERR_CAPABILITY_EPOCH_SUPERSEDED` | 适配器能力纪元已被更高版本取代 | 拒绝旧纪元声明并触发重协商。 |
| `ERR_INFERENCE_CORRELATION_MISSING` | 缺失 UUIDv7 `boundary_invocation_id` 或暴露态声明 | 拒收 `Applied` 回执。 |
| `ERR_INFLIGHT_RELABEL_VIOLATION` | 企图修改 `in_flight` 推理边界上下文标签 | 立即拒绝并写入安全审计事件。 |
| `ERR_RETRY_PROVENANCE_MISMATCH` | `SAME_VERSION_REUSE` 摘要漂移或缺失前驱链 | 拒收重试回执。 |
| `ERR_PARTIAL_APPLY_REJECTED_DEFAULT` | 默认模式下发生部分区域应用失败 | 原子回滚并拒绝声明 `Applied`。 |
| `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN` | 企图将 `PARTIAL_APPLIED_UNVERIFIED` 升级为 `g_applied_projection_eligible: true` | 永久阻断并触发合规告警。 |
| `ERR_OFFLINE_CACHE_RETENTION_EXPIRED` | 离线时长超出 `max_offline_retention_seconds` `[TO_VALIDATE]` | 强制失效本地缓存并执行全量快照拉取。 |

## 6. 可证伪 CI 与一致性验收门禁

1. **`GATE-PG7-01-01`（引导状态机绕过拒收）**：跳过 `FENCE_ENFORCED` 直接请求 `DELTA_RECONCILE` 必须（MUST）返回 `ERR_RECONNECT_FENCE_NOT_ENFORCED`。
2. **`GATE-PG7-01-02`（重启状态篡改注入）**：翻转持久化本地状态任意字节必须（MUST）触发 `ERR_RESTART_STATE_INTEGRITY_FAILED` 并强制执行 `FORCED_FULL_SNAPSHOT`。
3. **`GATE-PG7-01-03`（离线超窗与陈旧 `ForgetFence` 拒绝）**：超出 `max_offline_retention_seconds` `[TO_VALIDATE]` 或任一 `ForgetFence` 字段滞后必须（MUST）返回对应失败封闭错误码，零陈旧数据进入推理边界。
4. **`GATE-PG7-01-04`（`in_flight_immutable` 与重试血缘）**：在途改标必须（MUST）返回 `ERR_INFLIGHT_RELABEL_VIOLATION`；`SAME_VERSION_REUSE` 摘要漂移必须（MUST）返回 `ERR_RETRY_PROVENANCE_MISMATCH`。
5. **`GATE-PG7-01-05`（部分应用拒收与禁止升级）**：`REJECT_DEFAULT` 必须（MUST）原子回滚；`EXPLICIT_PER_ENTRY_OPT_IN` 必须（MUST）锁定 `g_applied_projection_eligible: false` 并以 `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN` 拒收升级企图。
6. **`GATE-PG7-01-06`（双语对等与字段对齐）**：EN 与 ZH-CN 镜像必须（MUST）保持 1:1 标题、错误码与 `ForgetFence` 字段名逐字对等（`I-23`、`I-24`）。

## 7. 规范性外部标准与参考资料

- IETF RFC 9110：HTTP 语义（幂等与非幂等重试边界）
- IETF 草案：`Idempotency-Key` HTTP 请求头字段
- Google AIP-155：请求标识规范
- gRPC Proposal A6：客户端重试（透明重试与提交点后禁令）
- Martin Kleppmann：分布式锁单调围栏令牌
- Chubby 锁服务（OSDI '06）：租约过期与序列器验证
- Kubernetes KEP-5647：陈旧控制器视图阻断处理
- OpenTelemetry 语义约定：跨边界调用链路关联
