---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance"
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
        - "Issue #3726: Wave PG7-03 BMCP recovery-cutoff (1.0.5) <-> unified (1.2.17) cross-family equivalence and prepared-participant validator contract"
        - "Issue #1865: Pure-architecture governance and bilingual parity baseline"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Chinese mirror of 08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md pinned to source blob ee8d0ac0b8c6cd39b570381de87d1f8136dc1c8f."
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md"
    en: "docs/en/08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md)
- Source revision: 88d128313e2da5f989d2b88a24bd08b605b9f61a

# BMCP 恢复截断（1.0.5）与统一族（1.2.17）跨族等价及预备参与者验证器契约

- 契约版本：**1.0.0（草案）**
- 状态：**草案 / 未验证 / 纯架构契约**
- 范围：Issue #3726（`Wave PG7-03`，Owner H 主责，Owner A / D / I / G 会签）；跨族等价映射 `BMCP-EQ-RC105-U1217-v1`、`Storage.PreparedParticipantReceipt` / `Storage.StorageResolutionProof` 21 字段规范语义验证器及 `orphan_and_candidate_lifecycle_gate`。
- 权威边界：仅定义规范性纯架构契约与可证伪验收标准（`I-05`、`I-14`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`），不声称已改动 `crates/**` 或 CI 脚本。

## 1. 目的、实证缺陷与委托边界

在本契约中，H、A、D、I 和 G 分别指代 Owner H、Owner A、Owner D、Owner I 与 Owner G。

### 1.1 实证缺陷锚点

- `08-bmcp-protocol/protocol-index.md`（`L53`、`L62-64`、`L68-69`、`L72-73`、`L211-213`）：存在 6 个 `SCHEMA PRESENT` 孤儿消息类型未纳入规范生命周期门禁闭环。
- `08-bmcp-protocol/version-release-policy.yaml`（`L124-128`、`L283-355`）：`storage-prepared-participant-proof-1.0.0` 缺失于 `equivalence_required_families` 列表。
- `08-bmcp-protocol/schemas/bmcp.recovery-cutoff-1.0.5.schema.json`（`L356-364`、`L530-590`、`L1159-1246`）：`$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` 约束 PascalCase `^[A-Z][A-Za-z0-9]*$`，与 `allOf[4..6]` 强制的 `snake_case` 键（`receipt_issue`、`producer_registration`、`provider_attempt`）冲突导致分支不可满足；`RECOVERY_EPOCH_COMPLETED` 与统一族 `1.2.17` 亦存在同名结构不兼容漂移。
- `08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json`（`L31-59`、`L156`、`L414`、`L443`、`L605-713`）：存在冗余 `allOf/0/if` 守卫，并与 `1.2.17` 存在 6 处基础类型、字段名及枚举漂移（`postgresql_native_xid` 整型 vs 字符串、`postgresql_database_oid` 字符串 vs 整型、`nonpublication_proof_ref` vs `non_publication_proof_ref`、`PENDING` vs `IN_DOUBT`）。

### 1.2 零重叠委托边界

- `PG6 #3628` 负责 `CANONICAL_CURRENT` 唯一声明与 `1.2.17` 验证器对齐。
- `PG6 #3631` 负责 BMCP 交付重放与回执对账。
- `PG7-04` 负责通用已冻结 Schema 不可变性、勘误账本与全族分支可满足性见证门禁。
- 本契约（`PG7-03`）MUST NOT 重定义 `1.2.17` 规范签发规则或 `PG7-04` 已冻结 Schema 勘误账本；仅治理跨族等价（`recovery-cutoff 1.0.5 <-> unified 1.2.17`）、`storage-prepared-participant-proof` 语义验证及孤儿 `SCHEMA PRESENT` 生命周期闭环。

## 2. `BMCP-EQ-RC105-U1217-v1` 跨族三态等价映射契约

### 2.1 三态等价枚举与零虚假等价规则

1. 每条跨族映射记录 MUST 携带来自 `{EQUIVALENT, SUPERSEDED_BY_UNIFIED, OPEN}` 的显式三态判定。
2. 当跨族存在任何基础类型、属性键名或枚举值差异时，验证器 MUST NOT 声明 `EQUIVALENT`（零虚假等价）。
3. `recovery-cutoff 1.0.5`（`bmcp.recovery-cutoff-1.0.5.schema.json`，1,271 行，已冻结——按 `#4246` 严禁原地修改）的 `secondary_high_waters` PascalCase 与 `snake_case` 不可满足冲突及 `RECOVERY_EPOCH_COMPLETED` 不兼容结构漂移 MUST 显式标记为非等价阻断项（`SUPERSEDED_BY_UNIFIED`，指向统一族 `1.2.17`），并排期由 Owner H+A 通过正式 `supersession_records` 退役。

### 2.2 `equivalence_required_families` 与 6 处漂移闭合

1. `storage-prepared-participant-proof` MUST 登记于 `equivalence_required_families`。
2. `storage-prepared-participant-proof-1.0.0` 与统一族 `1.2.17` 之间的 6 处基础类型、字段名及枚举漂移 MUST 以显式规范目标类型闭合（`postgresql_native_xid`、`postgresql_database_oid`、`non_publication_proof_ref`、`IN_DOUBT`）。
3. 映射摘要 MUST 遵循 [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12) 下的确定性 JSON Pointer（[RFC 6901](https://www.rfc-editor.org/info/rfc6901/)）与 JSON 规范化方案（[RFC 8785](https://www.rfc-editor.org/info/rfc8785/)）。

## 3. `Storage.PreparedParticipantReceipt` 与 `Storage.StorageResolutionProof` 规范语义验证器

### 3.1 21 字段锚点绑定与冗余守卫移除

1. 语义验证器 MUST 移除对冗余 `allOf/0/if` 守卫的依赖，并 MUST 对 `participant_id`、`prepared_gid`、`postgresql_native_xid`、`postgresql_database_oid`、`resolution_outcome`、`non_publication_proof_ref` 及全部规范回执/证明字段执行精确 21 字段锚点绑定。
2. 已废弃别名（`nonpublication_proof_ref`、`PENDING`）除非在规范准入前显式规范化，否则 MUST 以 `BMCP-SPP-002` 拒绝，确保符合 PostgreSQL `PREPARE TRANSACTION` / `pg_prepared_xacts` XID/OID 与 Open Group XA `IN_DOUBT` 语义边界。

### 3.2 权威不可达失败封闭规则

1. 当 Owner I 或 Owner G 裁决权威不可达时，验证器 MUST 返回 `UNKNOWN` 并保持 fail-closed（`BMCP-SPP-004`）。
2. 在权威不可达期间，验证器 MUST NOT 推断 `COMMITTED` 或 `ABORTED`（守 `I-16`、`I-17` 与 `I-20`）。

## 4. `orphan_and_candidate_lifecycle_gate`

1. 任何标为 `SCHEMA PRESENT` 的消息类型 MUST 在治理窗口内具备：(a) 规范文档章节、(b) 确定性语义验证规则、(c) 至少 1 组正向有效向量与至少 3 组定向负向向量，以及 (d) Owner H 与 Owner A 双签。
2. 缺少第 1 款任一前提的 `SCHEMA PRESENT` 消息类型 MUST NOT 进入候选发布集（`BMCP-SPP-005`）。

## 5. Fail-Closed 错误码表

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `BMCP-EQ-001` | 跨族存在未声明的基础类型、键名或枚举漂移 | 拒绝声明 `EQUIVALENT` |
| `BMCP-EQ-002` | 同名消息（`RECOVERY_EPOCH_COMPLETED`）结构不兼容未拆解 | 阻断跨族等价验证 |
| `BMCP-EQ-003` | 家族缺失于 `equivalence_required_families` | 门禁直接失败 |
| `BMCP-SPP-001` | `Storage.PreparedParticipantReceipt` 21 字段锚点缺失或类型漂移 | 拒收预备参与者回执 |
| `BMCP-SPP-002` | 出现已废弃别名 `nonpublication_proof_ref` 或 `PENDING` | 拒绝解析并要求规范化 |
| `BMCP-SPP-003` | `Storage.StorageResolutionProof` 命中冗余或冲突条件分支 | 阻断裁决 |
| `BMCP-SPP-004` | Owner I 或 Owner G 裁决权威不可达 | 返回 `UNKNOWN` 并 fail-closed 隔离 |
| `BMCP-SPP-005` | 孤儿 `SCHEMA PRESENT` 类型缺少正/负向量或 H/A 双签 | 阻断发布晋升 |

## 6. 可证伪 CI 与一致性验收门禁

1. `GATE-PG7-03-01`：`BMCP-EQ-RC105-U1217-v1` 映射完整性与零虚假等价校验，覆盖全部 6 处漂移点（`I-05`、`I-14`）。
2. `GATE-PG7-03-02`：与 `PG7-04` 联动的 `1.0.5` `secondary_high_waters` 不可满足缺陷回归阻断校验（`I-14`、`I-22`）。
3. `GATE-PG7-03-03`：`storage-prepared-participant-proof` 纳入 `equivalence_required_families` 强制存在性检查（`I-22`）。
4. `GATE-PG7-03-04`：21 字段锚点正向/负向向量校验（`>= 1` 正向、`>= 3` 负向）及 `nonpublication_proof_ref` / `PENDING` 拒绝测试（`I-16`、`I-20`）。
5. `GATE-PG7-03-05`：Owner I / Owner G 权威不可达故障注入测试；MUST 返回 `UNKNOWN` 与 `BMCP-SPP-004`，零静默放行（`I-16`、`I-17`、`I-20`）。
6. `GATE-PG7-03-06`：6 个孤儿 `SCHEMA PRESENT` 消息类型生命周期闭环检查与双语镜像一致性（`I-23`、`I-24`）。
