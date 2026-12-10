---
title: 工程记忆溯源配置档与跨语言规范向量契约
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
  source: 08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md
  en: docs/en/08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md
---

- Source: [规范源文档](../../../08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md)
- Source revision: e9b5b4d16f6c8e00dfa842adbc734b532697c96b

# 工程记忆溯源配置档与跨语言规范向量契约（PG5-05）

## 1. 范围、收口目标与归属
- **收口目标**：补齐 `08-bmcp-protocol/engineering-memory-data-contract.md`（§2–§3.3）中的工程记忆溯源配置档、时间/冲突/遗忘谱系与跨语言规范化向量契约，独立成文零碰撞。
- **责任归属**：**Owner H**（主责）、**Owner B**（工程记忆模式与溯源）、**Owner D**（ForgetFence 祖先谱系与擦除优先）。
- **锚定不变量**：`I-04`（确定性规范化）、`I-05`（非空溯源与不可得理由严格互斥）、`I-14`（无环冲突消解）、`I-15`（正交时间轴）、`I-20`（ForgetFence 祖先优先）、`I-23`（受治理审计闭锁）、`I-24`（纯协议层，零物理代码绑定）。

## 2. 封闭根模式与保留命名空间 `metadata["aimba.provenance.v1"]`
- **封闭 9 字段 MA 根**：严格保持 9 字段 MA 根不变，任何第 10 个根字段必返 `ERR_ROOT_UNKNOWN_FIELD`；所有溯源字段仅置于 `metadata["aimba.provenance.v1"]`，未知子字段必返 `ERR_PROV_UNKNOWN_FIELD`。
- **必填头部字段**：`schema_version: "aimba.provenance.v1"`、`canon_profile: "aimba-eng-mem-canon-v1"`、`scope_governance_tier ∈ { governed, ungoverned_ephemeral }`、`derivation_kind`。
- **`I-05` 严格互斥（XOR）**：以下二者有且仅有一项存在：
  1. `source_evidence_refs`（`1..64` 条，禁止 `[]`），每条含 `{ ref_id, ref_kind, content_digest_sha256, ref_canon_profile, captured_at }`；**XOR**
  2. `provenance_unavailable_reason`：`{ reason_code（封闭枚举）, justification_note（经 Unicode 12.1.0 25 码点 White_Space 裁剪后非空） }`。
- **`I-15` 正交 `temporal`**：`{ event_time, event_time_status ∈ { exact, bounded_estimate, unknown }, recording_time, validity_window: { valid_from, valid_to } }`。仅当 `event_time_status == "unknown"` 时 `event_time` 可为 `null`，严禁拷贝 `created_at`；`recording_time` 非空且严禁复用 `last_accessed`；强制 `valid_from <= valid_to`。
- **`I-14` `conflict_resolution_ref`**：`{ conflict_set_id, supersedes_id, superseded_digest_sha256, resolution_state, audit_log_ref }`；`supersedes_id == root.id` 必返 `ERR_PROV_I14_SELF_SUPERSEDE`。
- **`I-20` `forget_fence_lineage_tag`**：`{ authoritative_forget_fence_generation, source_tombstone_checked_at, derived_forget_status ∈ { active, tombstoned_by_ancestor, re_derived_post_fence }, ancestor_fence_digests[], retention_policy_id, retention_basis }`。当 `derived_forget_status == "tombstoned_by_ancestor"` 时，`retention_basis` 仅允许 `post_forget_redacted_stub` 或 `compliance_audit_hold`，严禁 `active_engineering_context`（`ERR_PROV_I20_RETENTION_MISMATCH`）。
- **受治理审计闭锁**：`governed` 记录若缺失 `metadata["aimba.provenance.v1"]`，必返 `ERR_AUDIT_MISSING_PROVENANCE`。

## 3. `aimba-eng-mem-canon-v1` 相对 RFC 8785 偏离矩阵与向量（`CV-01..CV-16`）
| 维度 | `aimba-eng-mem-canon-v1` 规范规则（对比 RFC 8785） | 覆盖向量 |
| :--- | :--- | :--- |
| 浮点格式化 | 显式偏离：`binary32` 定点指数区间 `[-6..12]`（`1e-6`/`1e-7`/`1e12`/`1e13`）；`binary64` 区间 `[-5..15]`（`1e-5`/`1e-6`/`1e15`/`1e16`）；`-0.0` 归一为 `0.0`；拒收 `NaN`/`Inf`。 | `CV-01..CV-04` |
| 整数边界 | 精确序列化 `i64::MIN..=u64::MAX`；拒收 `u64::MAX + 1`；`access_count` 严格限定为 `i32`。 | `CV-05..CV-07` |
| 键排序与重复键 | UTF-8 字节序（显式偏离 RFC 8785 UTF-16 码元排序：UTF-8 下 `U+E000` < `U+10000`）；嵌套或转义重复键一律闭锁拒收。 | `CV-08..CV-10` |
| 空白裁剪 | 严格限定 Unicode 12.1.0 25 码点 `White_Space`；零宽字符 `U+200B` 与 BOM `U+FEFF` 不属于空白且严禁裁除。 | `CV-11..CV-12` |
| 根模式与不变量 | 封闭 9 字段根（`ERR_ROOT_UNKNOWN_FIELD`）、`I-05` 互斥、`I-15` 时间正交、`I-14` 禁自替代与 `I-20` 祖先墓碑保留校验。 | `CV-13..CV-16` |

## 4. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-PG5-05-01` | 第 10 个根字段返回 `ERR_ROOT_UNKNOWN_FIELD`；`metadata["aimba.provenance.v1"]` 未知子字段返回 `ERR_PROV_UNKNOWN_FIELD`。 |
| `GATE-PG5-05-02` | `I-05` 互斥校验拒收双存在、双缺失、`source_evidence_refs: []`、`>64` 条或仅含 25 码点空白的 `justification_note`。 |
| `GATE-PG5-05-03` | `I-15` 仅在 `event_time_status == "unknown"` 时允许 `event_time: null`，拒收 `created_at`/`last_accessed` 别名复用，强制 `valid_from <= valid_to`。 |
| `GATE-PG5-05-04` | `I-14` 拒收 `supersedes_id == root.id`（`ERR_PROV_I14_SELF_SUPERSEDE`）；`I-20` 拒收 `tombstoned_by_ancestor` + `active_engineering_context`（`ERR_PROV_I20_RETENTION_MISMATCH`）。 |
| `GATE-PG5-05-05` | 缺失 `metadata["aimba.provenance.v1"]` 的 `governed` 记录故障闭锁返回 `ERR_AUDIT_MISSING_PROVENANCE`。 |
| `GATE-PG5-05-06` | 16 条跨语言规范向量（`CV-01..CV-16`）在所有运行时产出按位一致摘要与精确错误码。 |
