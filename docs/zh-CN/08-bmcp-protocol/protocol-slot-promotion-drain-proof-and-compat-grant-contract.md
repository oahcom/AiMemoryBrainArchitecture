---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3399"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3399 PG3-04 协议槽位晋升、退役四证状态机与 LegacyCompatGrant 契约中文镜像。"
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
    source: "08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
    en: "docs/en/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
    zh-CN: null
---
# 协议槽位晋升、退役四证排空与 LegacyCompatGrant 防扩散契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md)
- 源版本：6cb540141eedbc55ae7720234ed788e69b4439e9
- 英文镜像：[Protocol Slot Promotion, Four-Proof Drain, and LegacyCompatGrant Contract](../../en/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md)

**权威与范围：** 本契约位于 `08-bmcp-protocol/`，追踪 Issue #3399（关联 #1873、#3366）。**Owner H（BMCP Protocol）** 主责协议生命周期与槽位契约，**Owner A（System Architecture）** 联签基线晋升与门禁复核。本规范**不引入任何并行生命周期状态机**，严格映射至 `08-bmcp-protocol/version-lifecycle-state-machine.md` 与 `08-bmcp-protocol/version-release-policy.yaml`，并通过 `verification_envelope_ref` 与 `PG2-03`（#3366）密码学验签解耦。严格遵守 24 条架构不变量（`I-01`–`I-24`）。

## 1. 权威标准对标与审计收口

本契约收口 `historical-schema-retirement-and-validator-governance.md` 与 `version-release-policy.yaml` 中的三项规范缺口：
1. **IETF RFC 9745（`Deprecation`）与 RFC 8594（`Sunset`）：** 弃用信号 MUST NOT 改变运行时线协议语义，`sunset_at_utc` 定义硬截止时间戳。
2. **Kubernetes API 弃用与优雅排空：** 在线服务准入关闭 MUST 与历史存储解码（`HISTORICAL_STORAGE_DECODE`）隔离，且就绪探针 MUST 在准入关闭生效前降级。
3. **Buf / Protobuf 线协议兼容性：** 已退役或删除的字段号与枚举标签在 Wire Schema 中 MUST 永久保留为 `reserved`。
4. **TUF 与 Sigstore 防回滚：** 槽位注册表 MUST 强制单调 `slot_epoch`、防冻结攻击的 `expires_at_utc` 上限与多 Owner 阈值审批。

## 2. 退役四证因果状态机

协议版本退役 MUST 严格遵循因果状态链 `Active -> Deprecated -> Draining -> Quiescent -> WindowClosed -> Superseded`。实现 MUST NOT 跳过状态，或仅凭 SemVer 顺序与挂钟时间推断退役。

| 状态转移 | 必需证明产物 | 强制谓词 | Fail-Closed 行为 |
|---|---|---|---|
| `Active -> Deprecated` | 联合弃用公告 | `Owner H + Owner A` 联签且设置 `sunset_at_utc` | 拒绝转移（`RETIREMENT_UNAPPROVED`） |
| `Deprecated -> Draining` | `AdmissionCloseFence` | `gateway_ack_ratio == 1.0` 且 `readiness_probe_degraded_at_utc <= enforced_at_utc` | 阻断排空（`ADMISSION_FENCE_INCOMPLETE`） |
| `Draining -> Quiescent` | `ZeroInFlightDrainProof` | 5 项在途水位在静默窗口内持续为 `0` | 中止静默（`INFLIGHT_DRAIN_NONZERO`） |
| `Quiescent -> WindowClosed` | `CompatibilityWindowClosureProof` | `closed_at_utc >= sunset_at_utc` 且 `active_compat_grants_remaining == 0` | 保持窗口开启（`COMPAT_WINDOW_OPEN`） |
| `WindowClosed -> Superseded` | `EquivalenceEvidenceRef` | `reserved_slot_audit_passed == true` 且 `storage_decode_preserved == true` | 阻断替代（`EQUIVALENCE_UNVERIFIED`） |

1. **`AdmissionCloseFence`：** 实现 MUST 记录 `enforced_at_utc`、`readiness_probe_degraded_at_utc` 与 `gateway_ack_ratio`。除非 `gateway_ack_ratio == 1.0` 且 `readiness_probe_degraded_at_utc <= enforced_at_utc`，否则转移 MUST 触发 fail-closed。
2. **`ZeroInFlightDrainProof`：** 实现 MUST 观测五项独立在途水位——`short_requests`、`active_sessions`、`active_leases`、`active_watches` 与 `compat_grant_calls`——在常规 `>= 300s` 或紧急 `>= 60s` 静默窗口内全部持续为 `0`。
3. **`CompatibilityWindowClosureProof`：** 在关闭兼容窗口前，实现 MUST 校验 `closed_at_utc >= sunset_at_utc` 且 `active_compat_grants_remaining == 0`。
4. **`EquivalenceEvidenceRef`：** 每条 `supersession_records` 记录 MUST 包含 `compatibility_tier`、`reserved_slot_audit_passed: true`、`storage_decode_preserved: true` 与 `verification_envelope_ref`。当 `version-release-policy.yaml` 中 `cryptographic_verification == NOT_IMPLEMENTED` 时，记录 MUST 诚实声明 `unsigned_audit_marker: true`，且 MUST NOT 伪造密码学验签。

## 3. `LegacyCompatGrant` 防扩散硬约束契约

临时兼容授权（`LegacyCompatGrant`）MUST NOT 演变为永久豁免后门：
1. **精确白名单：** 每条授权 MUST 指定非空的 `caller_identities`、`tenant_ids` 与 `allowed_operations`；准入与校验阶段 MUST 拒绝通配符 `*`。
2. **有界不可续期 TTL：** `max_ttl_hours` MUST `<= 720`（30 天），且授权到期时间 MUST NOT 超过 `sunset_at_utc`。授权 MUST 固定 `renewable: false`，且 MUST 禁止链式重签。
3. **Fail-Closed 执行与吊销 SLA：** 本地评估器 MUST 使用单调时钟执行到期检查并在到期时 fail-closed。吊销传播 SLA MUST `<= 60s`；若吊销同步超时，评估器 MUST 同步 fail-closed。
4. **双 Owner 审批：** 签发或吊销 `LegacyCompatGrant` MUST 具备 `Owner H + Owner A` 2-of-2 审批。

## 4. `ProtocolSlotRegistry` 单活晋升与严格隔离路由

1. **单调纪元与防冻结保护：** `ProtocolSlotRegistry` MUST 维护严格单调递增的 `slot_epoch`（`uint64`）与 30 天 `expires_at_utc` 上限；过期或陈旧快照 MUST fail-closed。
2. **单活 `CANONICAL_CURRENT` 晋升：** 将 `CANONICAL_CURRENT` 从 `NOT_DECLARED` 晋升为 `DECLARED_SINGLE_ACTIVE` 时，全局 MUST 至多保持一个活跃规范槽位，且其 `validator_authority_id` MUST 与 `PHASE1_BASELINE`（`1.2.17`）严格不相交。
3. **严格隔离路由：** 运行时分发器 MUST 强制 `single_authority_dispatch: true`、`cross_slot_fallback_allowed: false` 与 `implicit_version_negotiation_allowed: false`。
4. **离线退役与存储解码：** 槽位退役 MUST 仅关闭在线服务准入，同时为已持久化历史记录保留 `HISTORICAL_STORAGE_DECODE`。

## 5. 可证伪验收门禁（`GATE-BMCP-LIFE-01..06`）

| 门禁编号 | 验证目标 | 通过条件 |
|---|---|---|
| `GATE-BMCP-LIFE-01` | 四证因果链与 `AdmissionCloseFence` | 零跳态；`gateway_ack_ratio == 1.0` 且 `readiness_probe_degraded_at_utc <= enforced_at_utc` |
| `GATE-BMCP-LIFE-02` | `ZeroInFlightDrainProof` | 5 项在途水位在常规 `>= 300s` / 紧急 `>= 60s` 内全为 `0` |
| `GATE-BMCP-LIFE-03` | `CompatibilityWindowClosureProof` 与 `EquivalenceEvidenceRef` | `closed_at_utc >= sunset_at_utc`、`active_compat_grants_remaining == 0`、`reserved_slot_audit_passed == true`、`storage_decode_preserved == true` |
| `GATE-BMCP-LIFE-04` | `LegacyCompatGrant` 硬约束 | 零 `*` 通配符；`max_ttl_hours <= 720`；`renewable == false`；`<= 60s` 吊销 fail-closed；2-of-2 审批 |
| `GATE-BMCP-LIFE-05` | `ProtocolSlotRegistry` 单活隔离 | 单调 `slot_epoch`；`validator_authority_id` 不相交；`cross_slot_fallback_allowed == false`；`implicit_version_negotiation_allowed == false` |
| `GATE-BMCP-LIFE-06` | 诚实审计与纯架构洁净度 | 未实现验签时标 `unsigned_audit_marker: true`；中英对等；零 `crates/**` 且零第 25 条不变量 |
