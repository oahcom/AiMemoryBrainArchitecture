---
title: 便携式记忆包与版本迁移兼容性契约
status: Active
owner: Owner H
version: 1.0.0
last_updated: 2026-12-10
domain: protocol
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md
  en: docs/en/08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md
---

- Source: [规范源文档](../../../08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md)
- Source revision: 8d9e089e500edc066a88774c65a7b42757fbab56

# 便携式记忆包与版本迁移兼容性契约（PG4-05）

## 1. 范围、收口目标与归属
- **收口目标**：补齐 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`中标记为 `OPEN / OUT OF SCOPE` 的便携式导出/导入与跨版本迁移契约，独立成文零碰撞。
- **责任归属**：**Owner H**（主责）、**Owner D**（ForgetFence 与擦除墓碑）、**Owner I**（作用域隔离与权限边界）。
- **锚定不变量**：`I-05`（非空溯源）、`I-13`（故障闭锁校验）、`I-15`（正交时间轴）、`I-20`（ForgetFence 零复活优先）、`I-23`（严格单作用域边界）、`I-24`（纯协议层规范，零物理代码绑定）。

## 2. 便携式记忆包成员格式
合规的便携式记忆包必须（MUST）包含以下规范成员文件：

| 成员文件 | 规范内容与约束 |
| :--- | :--- |
| `manifest.json` | 声明 `bundle_format_version`、`schema_version`、`hash_algorithm: "sha-256"`、`created_at_utc`、`source_brain_instance_id`、`exporter_version`、单一 `export_scope_id`、`record_count`、`tombstone_count`、`feature_flags_used[]`、`payload_files[]`（路径、字节长、SHA-256）、`root_merkle_or_manifest_digest` 及可选且不可降级的 `dsse_signature` 引用。 |
| `records.jsonl` | 每行一条规范 JSON 记录，必须（MUST）携带 `record_id`、`record_kind`、`scope_id`、`content_digest`、`schema_version`、非空 `provenance_refs[]`（`I-05`）及必填 `provenance` 子字段 `{ source_id, source_kind, producer_actor_ref, captured_at, trust_tier }`、正交 `time_axes`（`event_time`、`recorded_time`、`valid_from`、`valid_to`；`I-15`）与 `unparsed_extensions`。 |
| `tombstones.jsonl` | 零明文擦除墓碑，仅允许包含 `{ tombstone_id, erasure_scope_id, target_record_id_hash, target_content_digest, tombstone_issued_at, tombstone_reason_code, hash_domain_separator }`，严禁任何明文片段。 |
| `signature.dsse.json` | 针对 `manifest.json` 的可选 DSSE 签名信封；一旦存在或受策略要求，剥离或降级签名必须（MUST）故障闭锁。 |

## 3. 单作用域红线与两阶段导入（`I-20`）
- **单作用域红线**：所有记录与墓碑的 `scope_id` 必须（MUST）严格等于 `manifest.export_scope_id` 且必须（MUST）等于 `target_import_scope_id`。任一越界或摘要失配必须（MUST）立即中止且保证 `0` 次写入（`I-13`、`I-23`）。
- **阶段 A — 墓碑先行**：导入器必须（MUST）在处理负载记录前先写入 `tombstones.jsonl`，与目标作用域既有墓碑取并集，并立即压制目标作用域中命中的存活记录。
- **阶段 B — 负载在后**：再处理 `records.jsonl`，过滤掉所有命中并集墓碑的记录，输出 `suppressed_by_tombstone_count`，确保 `0` 复活。
- **全量预校验与原子回滚协议**：在任何阶段 A/B 持久化写入前，导入器必须（MUST）全量预校验 `manifest.json` 摘要/签名、全部 `payload_files[]` SHA-256、`export_scope_id == target_import_scope_id` 及 `tombstones.jsonl` 与 `records.jsonl` 逐行结构（含 `provenance` 子字段与 `time_axes`）。阶段 A 持久化与阶段 B 导入必须（MUST）在单一原子事务或暂存区提交中执行并在阶段 B 失败时确定性回滚，确保摘要/模式失败时 `0` 写入且 Forget 后 `0` 复活。

## 4. 四级版本迁移兼容性矩阵
| 源版本 -> 目标版本 | 条件 | 迁移模式 | 强制行为 / 错误码 |
| :--- | :--- | :--- | :--- |
| `1.2.17 -> 1.2.17` | 同次版本/补丁 | `LOSSLESS_DIRECT` | 校验通过后直接无损导入，无需模式改写。 |
| `1.2.17 -> 1.3.0` | 正向次版本升级 | `LOSSLESS_TRANSFORM` | 确定性升版转换，导入审计必须（MUST）记录 `migration_transform_id`。 |
| `1.3.0 -> 1.2.17` | 无 `1.3.0` 独占 `feature_flags_used` | `LOSSLESS_TRANSFORM` | 确定性降版转换，保留 `unparsed_extensions` 与 `migration_transform_id`。 |
| `1.3.0 -> 1.2.17` | 含 `1.3.0` 独占 `feature_flags_used` | `LOSSY_REQUIRES_EXPLICIT_ACK` | 默认闭锁，仅在调用方显式提供精确 `ack_lossy_fields[]` 与有效 `lossy_migration_ack_token` 时放行。 |
| `1.x <-> 2.0+` | 跨主版本 | `INCOMPATIBLE_FAIL_CLOSED` | 写入前拒绝并返回 `ERR_BMCP_MIGRATION_INCOMPATIBLE`。 |

## 5. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-BMCP-PORT-01` | 清单篡改、SHA-256 失配或剥离/非法 `signature.dsse.json` 均中止导入且实证 `0` 写入。 |
| `GATE-BMCP-PORT-02` | 缺失 `provenance_refs[]` 或混用 `time_axes`（`event_time`/`recorded_time`/`valid_from`/`valid_to`）的记录必被拒收（`I-05`、`I-15`）。 |
| `GATE-BMCP-PORT-03` | `tombstones.jsonl` 零明文字段且完整携带含 `hash_domain_separator` 在内的 7 个必填字段。 |
| `GATE-BMCP-PORT-04` | 跨作用域包（`scope_id != manifest.export_scope_id != target_import_scope_id`）故障闭锁中止且 `0` 写入。 |
| `GATE-BMCP-PORT-05` | 两阶段导入严格先墓碑后负载，压制已遗忘条目（`suppressed_by_tombstone_count > 0`），实证 `0` 复活。 |
| `GATE-BMCP-PORT-06` | 5 类版本跃迁严格执行对应模式（`LOSSLESS_DIRECT`、`LOSSLESS_TRANSFORM` + `migration_transform_id`、`LOSSY_REQUIRES_EXPLICIT_ACK` 需 `ack_lossy_fields[]` + `lossy_migration_ack_token`，以及 `1.x <-> 2.0+` 返回 `ERR_BMCP_MIGRATION_INCOMPATIBLE`）。 |
