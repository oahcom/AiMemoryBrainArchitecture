---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      last_verification_note: "Issue #3417（PR #3598）中文镜像；已锁定 Root blob 2ec6c65f4b9666e39df6f8a4e929cdf26b4ace98。"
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
    source: "02-domain-model/resolution-lifecycle-and-typed-identity-contract.md"
    en: "docs/en/02-domain-model/resolution-lifecycle-and-typed-identity-contract.md"
    zh-CN: null
---

- 源规范：[02-domain-model/resolution-lifecycle-and-typed-identity-contract.md](../../../02-domain-model/resolution-lifecycle-and-typed-identity-contract.md)
- 源版本：c170cdfafe5f18b45505d54004b0fc382afeb771

# 决议生命周期、强类型对象引用、单调不透明 UUIDv7 与保精度时间戳契约（CM15-01）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3417`（`CM15-01`），补齐 `02-domain-model/core-entities.md` 四项基础契约：追加式 `ResolutionRecord` 生命周期、`TypedObjectRef` 强类型版本引用、`MonotonicOpaqueId`（RFC 9562 UUIDv7 与隐私隔离）及 `PrecisionPreservingTimestamp`（RFC 3339 / RFC 9557）；与 `CM13`（`#3341`）、`CM14`（`#3389`）零重叠。
- **责任方**：主责 `Owner B`（Domain Model）；协同会签 `Owner I`（Auth & Attestation，确认与 `AttestationRecord` 隔离）及 `Owner D`（Governance，确认审计链与伪匿名化边界）。
- **不变量**：强制满足 `I-04`、`I-05`、`I-06`、`I-13`、`I-14`、`I-15` 及 `I-23`/`I-24`。向 `02-domain-model/core-entities.md` 补充最小反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `ResolutionRecord`（Append-Only 不可变决议契约）
- **必填字段**：`resolution_id`（`TypedObjectRef`）、`scope_id`、`subject_ref`（`TypedObjectRef`）、`candidate_refs[]`（`TypedObjectRef[]`）、`status`（`ACCEPTED | REJECTED | SUPERSEDED | UNRESOLVED`）、`supersedes_resolution_ref`（`TypedObjectRef | null`）、`evidence_refs[]`、`decided_by_actor`、`recorded_at`（`PrecisionPreservingTimestamp`）与 `rationale_digest`。
- **反字段红线（硬拒绝）**：`ResolutionRecord` 严禁（MUST NOT）包含 `fact_id`、`is_verified_fact`、`attestation_signature` 或 `promoted_to_fact: true`；其仅表达实体/声明消歧结果，与 `Fact`（`I-06`）及 Owner I 签发的 `AttestationRecord` 严格隔离。
- **单向不可逆演进、不可变性与并发控制**：每条 `ResolutionRecord` 写入后严格不可变（严禁原地 `UPDATE`/`DELETE`）；绝不原地将前序记录修改为 `SUPERSEDED`，而是追加通过 `supersedes_resolution_ref` 链接的新记录（使前序记录经投影标记为 superseded）或追加指向前序记录的终态 `status: SUPERSEDED` 记录（`I-14`）。并发追加必须（MUST）基于 `(scope_id, subject_ref, supersedes_resolution_ref, rationale_digest)` 执行原子比较并追加：相同重试幂等，冲突分叉必须（MUST）故障关闭（`ERR_RESOLUTION_CONFLICT`）。

## 3. `TypedObjectRef`
- **强制三元组与类型定义**：`{ object_type: Enum[Event | Memory | Fact | Entity | Relation | Evidence | Resolution | ConflictSet], object_id: OpaqueId, version_id: VersionToken }`，其中 `OpaqueId` 为规范 128-bit RFC 9562 UUIDv7（或在敏感作用域下为伪匿名化令牌），`VersionToken` 为非空、不可变、单调递增的版本字符串（`1..128` 位 ASCII `[A-Za-z0-9._:-]`，如 `uint64` 序列或 SHA-256 内容版本）。
- 任何跨对象引用缺失 `object_type`、省略 `version_id` 或违反类型约束均视为契约非法。

## 4. `MonotonicOpaqueId`（RFC 9562 UUIDv7 规范与隐私隔离）
- **存储局部性与单调性并发控制**：内部主键默认采用服务端单调递增的 RFC 9562 UUIDv7（避免 UUIDv4 在 100M 行规模下写入降至 0.62–0.69× 与写前日志膨胀 1.5–1.9× 的 B-Tree 碎片退化）。生成器必须（MUST）通过原子 `(last_ms, seq)` 计数器保障单节点严格单调；发生时钟回拨（`now_ms < last_ms`）时必须（MUST）保持 `last_ms` 并递增 `seq`，若 `seq` 溢出或生成器故障则必须（MUST）故障关闭（`ERR_ID_GENERATION_FAILED`），严禁生成非单调或重复 ID。
- **语义与安全红线**：
  1. **严格不透明（`I-15`）**：严禁解码 UUIDv7 内嵌时间戳替代 `event_time`、`recorded_time` 或 `valid_time`。
  2. **严禁充当能力令牌（`I-13`）**：每次对象读取必须（MUST）独立校验 `scope_id` 与主体权限。
  3. **时间敏感域伪匿名化**：对外暴露或高敏隐私 scope 必须（MUST）对原始 UUIDv7 实施伪匿名化映射，阻断 48-bit 毫秒/亚毫秒创建时间侧信道泄露。

## 5. `PrecisionPreservingTimestamp`
- **必填字段**：`utc_instant`（微秒/纳秒精度规范化 RFC 3339 UTC 时刻）、`source_precision`（`SECOND | MILLISECOND | MICROSECOND | NANOSECOND`）、可选 `iana_timezone`（RFC 9557 扩展）及 `tz_critical_conflict_policy`（存在 RFC 9557 `!` critical 标志且偏移量与 IANA 时区冲突时必须（MUST）硬拒绝而非静默归一化）。

## 6. 可证伪验收门禁（`GATE-CM-RES-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-RES-01` | `ResolutionRecord` 模式与反字段 | 包含全部必填字段；`fact_id`、`is_verified_fact`、`attestation_signature`、`promoted_to_fact` 触发硬拒绝。 |
| `GATE-CM-RES-02` | 追加式四态状态机 | 覆盖 `ACCEPTED | REJECTED | SUPERSEDED | UNRESOLVED` 与 `supersedes_resolution_ref` 链，`0` 原地覆盖。 |
| `GATE-CM-RES-03` | `TypedObjectRef` 强约束 | `100%` 跨实体引用强制携带 `(object_type, object_id, version_id)` 三元组。 |
| `GATE-CM-RES-04` | UUIDv7 单调性与隐私（`I-13`/`I-15`） | 显式禁止能力令牌复用、领域时间替代及高敏 scope 原始 ID 外泄。 |
| `GATE-CM-RES-05` | `PrecisionPreservingTimestamp` | 完整声明 `source_precision` 并对 RFC 9557 `!` critical 时区冲突执行硬拒绝。 |
| `GATE-CM-RES-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 标识符、枚举与状态 `100%` 对齐。 |
