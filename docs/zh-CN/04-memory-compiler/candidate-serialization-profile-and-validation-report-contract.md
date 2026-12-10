---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
      last_verification_note: null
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
    source: "04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md"
    en: "docs/en/04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md"
    zh-CN: null
---

- 源规范：[04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md](../../../04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md)
- 源版本：b5d74a73d3fc3de1299a7133c96157d61c9c8c93

# 候选记忆序列化 Profile（JCS/Unicode）与 16 类零回显脱敏 ValidationReport 契约（CM15-04）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3420`（`CM15-04`），冻结确定性候选序列化 Profile（`aimba.cm.candidate-ser.v1.jcs`）、双轨 Unicode 原文保真模型，以及严格对齐 `04-memory-compiler/compiler-overview.md`（L316）既有 16 类规范错误的零回显脱敏 `ValidationReport`；与 `CM14`（`#3391`）、`#3398` 零重叠。
- **责任方**：主责 `Owner E`（Memory Compiler）；协同会签 `Owner B`（Domain Model，双轨文本与未知元数据保真）及 `Owner H`（Security，零回显脱敏与 Unicode 混淆防护）。
- **不变量**：强制满足 `I-05`、`I-12`、`I-13`、`I-16` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-overview.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `CandidateSerializationProfileV1`（`aimba.cm.candidate-ser.v1.jcs`）
- **规范编码（RFC 8785 JCS + RFC 7493 I-JSON）**：
  - 仅接受无 BOM 的合法 UTF-8；检测到 UTF-8 BOM、孤立代理项、重复对象键、非有限浮点（`NaN`/`Infinity`/`-Infinity`）或超出 IEEE 754 安全整数区间 `[-(2^53 - 1), 2^53 - 1]` 的整型数值一律硬拒绝。
- **双轨文本保真（`I-05`）**：
  - `surface_form_raw`：逐 Unicode 码点精确保存，严禁隐式 NFKC 改写。
  - `normalized_form_versioned`：`{ text, norm_profile, unicode_version, confusable_flag }`（遵循 Unicode UAX #15 与 UTS #39，仅用于索引、比对与混淆告警）。
- **前向兼容扩展袋**：`preserved_unknown_metadata` 不可变且必须参与 canonical digest 计算（`I-16`），严禁静默丢弃未知字段。

## 3. `ValidationReportContract`（对齐既有 16 类规范错误与零回显脱敏）
- **6 种处置态**：`ACCEPTED | ACCEPTED_WITH_WARNINGS | REJECTED_PERMANENT | REJECTED_RETRYABLE | QUARANTINED | DEFERRED`。
- **16 类规范顶级错误**（严格绑定 `compiler-overview.md:316`，严禁另造平行顶级错误码）：
  1. `EMPTY_INPUT`
  2. `MALFORMED_SOURCE`（子原因：`MALFORMED_SOURCE/UTF8_BOM`、`MALFORMED_SOURCE/LONE_SURROGATE`、`MALFORMED_SOURCE/DUPLICATE_KEY`、`MALFORMED_SOURCE/INVALID_JSON`）
  3. `UNSUPPORTED_CONTENT_TYPE/SCHEMA_VERSION`
  4. `MISSING_REQUIRED_FIELD`
  5. `DIGEST_OR_SPAN_MISMATCH`
  6. `INVALID_TYPED_REFERENCE`
  7. `SCOPE_MISMATCH`
  8. `AMBIGUOUS_OR_UNRESOLVED`
  9. `MISSING_EVIDENCE_OR_PROVENANCE`
  10. `IDEMPOTENCY_CONFLICT`
  11. `STALE_PERMISSION_EPOCH`
  12. `FORGET_FENCE_BLOCKED`
  13. `CANONICAL_VERSION_CONFLICT`
  14. `ADR_MAPPING_BLOCKED`
  15. `SERIALIZATION_PROFILE_UNSUPPORTED`（子原因：`SERIALIZATION_PROFILE_UNSUPPORTED/UNSAFE_INTEGER`、`SERIALIZATION_PROFILE_UNSUPPORTED/NON_FINITE_NUMBER`、`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`）
  16. `RETRYABLE_DEPENDENCY_UNAVAILABLE`
- **零回显脱敏红线（`I-12`/`I-13`）**：每份报告必须强制携带 `redacted_for_caller_scope: true`，仅允许输出 JSON Pointer 字段路径、规范错误类、子原因与摘要指纹，严禁回显原始 payload 片段或跨 Scope 标识符。

## 4. 可证伪验收门禁（`GATE-CM-SER-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-SER-01` | `aimba.cm.candidate-ser.v1.jcs` 硬拒绝规则 | 拒绝 UTF-8 BOM、孤立代理项、重复键、`NaN`/`Inf` 及超出 `[-(2^53-1), 2^53-1]` 的不安全整数。 |
| `GATE-CM-SER-02` | 双轨 Unicode 保真（`I-05`） | 明确区分 `surface_form_raw`（禁用隐式 NFKC）与 `normalized_form_versioned`（含 `norm_profile`/`unicode_version`/`confusable_flag`）。 |
| `GATE-CM-SER-03` | 未知元数据哈希纳入（`I-16`） | `preserved_unknown_metadata` 声明不可变并参与 canonical digest 计算。 |
| `GATE-CM-SER-04` | 16 类规范错误对齐 | 与 `compiler-overview.md:316` 100% 一一对齐，序列化错误仅以子原因嵌套。 |
| `GATE-CM-SER-05` | 零回显脱敏（`I-12`/`I-13`） | 强制包含 `redacted_for_caller_scope: true`，`0` 处原始 payload 片段回显。 |
| `GATE-CM-SER-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义与标识符 `100%` 对齐。 |
