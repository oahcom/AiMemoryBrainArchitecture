---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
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
      last_verification_note: "PG4-05 便携式记忆包与版本迁移兼容性契约（Issue #3427）中文镜像。"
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
    canonical_scope: "Portable memory bundle artifact format, single-scope isolation, two-phase tombstone-first import, and 4-tier version migration compatibility contract (PG4-05, Issue #3427)"
    canonical_scope_id: "protocol/portable-memory-bundle-and-migration-compatibility-contract"
    canonical_scope_keywords:
      - portable-memory-bundle
      - migration-compatibility
      - pg4-05
      - tombstone-first
      - single-scope
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md"
    en: "docs/en/08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md)
- Source revision: e9e123934b26955ad9d82d1ea1fde45808dd4f43

# 便携式记忆包与版本迁移兼容性契约（PG4-05）

## 1. 范围、收口目标与归属
- **收口目标**：补齐 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`（L48）中标记为 `OPEN / OUT OF SCOPE` 的便携式导出/导入与跨版本迁移契约，作为 Stage 1 独立零碰撞规范成文（待 `#3238`/`#3184` 合入后再于 Stage 2 在 `mcp-transport-and-memory-read-contract.md` 补最小反链指针）。
- **责任归属**：**Owner H**（BMCP 协议主责）、**Owner D**（Governance & Forget / ForgetFence 擦除墓碑）、**Owner I**（Security & Isolation / 单作用域与 DSSE 验签边界）。
- **锚定不变量（仅遵循 `I-01..I-24`，严禁在 `I-24` 之外新增不变量）**：`I-05`（非空 `provenance_refs[]` 来源证据溯源）、`I-13`（显式作用域/权限与严格单 `scope_id` 隔离）、`I-15`（正交 `event_time`/`recorded_time`/`valid_interval` 时间轴，严禁折叠）、`I-20`（遗忘与保留治理及两阶段先墓碑零复活优先）、`I-23`（同变更集 EN/zh-CN 双语同步）、`I-24`（双语语义与稳定标识符对等及可追溯源版本）。

## 2. 便携式记忆包成员格式（`PortableMemoryBundle`）
合规的便携式记忆包必须（MUST）包含以下规范成员文件：

| 成员文件 | 规范内容与约束 |
| :--- | :--- |
| `manifest.json` | 声明 `bundle_format_version`、`source_bmcp_version`、`schema_version`、`feature_flags_used[]`、单一确定 `export_scope_id`（禁止通配符）、`exported_at`、`hash_algorithm: "sha-256"`（固定值，非 `sha-256` 必拒）、`payload_files[]`（`path`、`sha256`、`byte_length`）、`record_counts`（`records`、`tombstones`）、`root_merkle_or_manifest_digest` 及可选且不可降级的 `dsse_signature` 引用。 |
| `records.jsonl` | UTF-8 JSON Lines（每行一条规范 JSON 记录）。每条记录必须（MUST）携带 `scope_id`、`record_id`、`content_digest`、非空 `provenance_refs[]`（`I-05`）及必填子字段 `{ source_uri_or_event_id, actor_id, derivation_kind, evidence_digest }`、正交 `time_axes`（`event_time`、`recorded_time`、`valid_from`、`valid_to`；`I-15`）、`schema_version` 与 `unparsed_extensions`。缺失溯源或折叠时间轴必须（MUST）整包拒绝并报告违规行号。 |
| `tombstones.jsonl` | 零明文不可逆擦除墓碑，仅允许包含 `{ tombstone_id, erasure_scope_id, target_record_id_hash, target_content_digest, tombstone_issued_at, tombstone_reason_code, hash_domain_separator }`。严禁携带明文、摘要片段、向量/嵌入或可逆密文。 |
| `signature.dsse.json` | 对 `manifest.json` 原始字节执行 DSSE PAE 验签的可选 DSSE 签名信封；一旦存在或受策略要求，剥离或降级为无签名导入必须（MUST）故障闭锁。 |

## 3. 单作用域红线与两阶段导入（`I-13`、`I-20`）
- **单作用域红线（`I-13`）**：每条记录的 `scope_id` 与每条墓碑的 `erasure_scope_id` 必须（MUST）严格等于 `manifest.export_scope_id`，且 `manifest.export_scope_id` 必须（MUST）等于 `target_import_scope_id`。任一跨作用域失配或摘要校验失败必须（MUST）立即故障闭锁中止且保证 `0` 次写入。
- **阶段 A — 墓碑先行（`I-20`）**：导入器必须（MUST）在处理负载记录前先解析并持久化 `tombstones.jsonl`，与目标作用域既有墓碑集求并集，并立即抑制目标作用域中命中的存活记录。
- **阶段 B — 负载在后（`I-20`）**：导入器流式校验 `records.jsonl`，对命中合并后墓碑集（加盐 ID 哈希或内容摘要匹配）的记录确定性丢弃并计入 `suppressed_by_tombstone_count`，严禁写入活跃存储或索引，确保 `0` 复活。
- **全量预校验与原子回滚协议**：在任何阶段 A/B 持久化写入前，导入器必须（MUST）全量预校验 `manifest.json` 完整性与 DSSE PAE 签名、`hash_algorithm == "sha-256"`、全部 `payload_files[]` 的 SHA-256 与字节长度、`export_scope_id == target_import_scope_id` 以及 `tombstones.jsonl` 与 `records.jsonl` 逐行结构（违规时报告行号）。阶段 A 持久化与阶段 B 导入必须（MUST）在单一原子事务或暂存提交中执行，并在阶段 B 失败时确定性回滚，确保校验失败时 `0` 写入且 Forget 后 `0` 复活。

## 4. 四级版本迁移兼容性矩阵
由 `(source_bmcp_version -> target_bmcp_version)` 与 `feature_flags_used[]` 双维共同判定：

| 源版本 -> 目标版本 | 条件 | 迁移模式 | 强制行为 / 错误码 |
| :--- | :--- | :--- | :--- |
| `1.2.17 -> 1.2.17` | 同次版本/补丁 | `LOSSLESS_DIRECT` | 校验通过后直接无损导入，无需模式改写；未声明的未知字段必须（MUST）拒绝。 |
| `1.2.17 -> 1.3.0` | 正向次版本升级 | `LOSSLESS_TRANSFORM` | 确定性可逆升版转换，保留原始 `content_digest` 与 `provenance_refs[]`；必须（MUST）记录 `migration_transform_id`。 |
| `1.3.0 -> 1.2.17` | 未启用 `1.3.0` 独占 `feature_flags_used` | `LOSSLESS_TRANSFORM` | 确定性降版转换，未知扩展保留于 `unparsed_extensions` 并记录 `migration_transform_id`。 |
| `1.3.0 -> 1.2.17` | 启用 `1.3.0` 独占 `feature_flags_used` | `LOSSY_REQUIRES_EXPLICIT_ACK` | 默认拒绝；仅当调用方显式提交 `ack_lossy_fields[]` 与有效 `lossy_migration_ack_token` 时允许白名单降级（严禁静默丢弃）。 |
| `1.x <-> 2.0+` | 跨主版本 | `INCOMPATIBLE_FAIL_CLOSED` | 写入前拒绝并返回 `ERR_BMCP_MIGRATION_INCOMPATIBLE`（`0` 写入）。 |

## 5. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-BMCP-PORT-01` | 篡改 `manifest.json` 或负载 1 字节、SHA-256 失配、非 `sha-256` 的 `hash_algorithm` 或剥离/非法 `signature.dsse.json`（DSSE PAE）均 100% 故障闭锁中止且 `0` 写入。 |
| `GATE-BMCP-PORT-02` | 缺失 `provenance_refs[]`（或必填溯源子字段）或折叠正交 `time_axes`（`event_time`/`recorded_time`/`valid_from`/`valid_to`）的记录 100% 整包拒绝并报告违规行号（`I-05`、`I-15`）。 |
| `GATE-BMCP-PORT-03` | 单包混装多 `scope_id` 或 `export_scope_id != target_import_scope_id` 时立即故障闭锁中止且 `0` 写入（`I-13`）。 |
| `GATE-BMCP-PORT-04` | 先遗忘记录 `R` 再导入含 `R` 的旧备份包，实证 `R` 零复活且 `suppressed_by_tombstone_count == 1`，且 `tombstones.jsonl` 仅携带含 `hash_domain_separator` 在内的 7 个必填字段，零明文/摘要片段/向量/可逆密文泄露（`I-20`）。 |
| `GATE-BMCP-PORT-05` | 四级迁移矩阵 5 类跃迁全覆盖：`LOSSLESS_DIRECT` 拒绝未声明未知字段，`LOSSLESS_TRANSFORM` 保留 `content_digest`/`provenance_refs[]` 与 `migration_transform_id`，`LOSSY_REQUIRES_EXPLICIT_ACK` 对无 `ack` 的独占字段 100% 拒绝，`1.x <-> 2.0+` 返回 `ERR_BMCP_MIGRATION_INCOMPATIBLE` 且 `0` 写入。 |
| `GATE-BMCP-PORT-06` | Stage 1 规范源文档与 `docs/{en,zh-CN}/` 双语镜像同变更集 100% 对齐（`I-23`、`I-24`），零 `crates/**`/代码/CI 脚本改动且零新增超出 `I-24` 的不变量。 |
