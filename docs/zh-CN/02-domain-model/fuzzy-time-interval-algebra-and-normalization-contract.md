---
document_metadata:
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3536 (CM17-01)：模糊时间区间代数、三值 Allen 逻辑与编译期归一化契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3536（CM17-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "11 字段 FuzzyTimeValue（13 级精度）、含 UNKNOWN_TZ 扩展的 13 种关系三值 AllenFuzzyTruth 与编译期锚点归一化"
    canonical_scope_id: "domain-model/fuzzy-time-interval-algebra-normalization"
    canonical_scope_keywords:
      - "fuzzy-time"
      - "allen-interval-algebra"
      - "compile-time-normalization"
      - "cm17-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md"
    en: "docs/en/02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md"
    zh-CN: null
  steward: "Owner B（主责：领域模型）、Owner D、Owner E、Owner F、Owner G、Owner I"
---

# 模糊时间区间代数、三值 Allen 逻辑与编译期归一化契约（`CM17-01`）

- 源规范：[根级完整规范文档](../../../02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md)
- 源文件版本：b6cb8e1528d9b28937fe5c650c33bb8186ee42c7
- 英文对应：[Fuzzy Time Interval Algebra, 3-Valued Allen Logic, and Compile-Time Normalization Contract](../../en/02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3536` / `CM17-01` 的 Stage-1 Pure-Arch 规范契约；双时态 `AS_OF`/`BELIEF_DIFF` 委托 `CM15-06 #3422`；绑定 `I-01`、`I-02`、`I-12`、`I-14`、`I-16`、`I-22`、`I-23`、`I-24`，不引入新不变量）。

## 1. `FuzzyTimeValue` 与三值 Allen 区间代数

- 11 字段规范结构含 13 级 `precision`、`timezone_mode`、`certainty`、`edtf_repr`、不可变 `source_text`（`source_text` 与 `precision` MUST 在序列化与压缩中保留），严禁伪精确化，定义 5 项 `ERR_FUZZY_TIME_*` 拒收码。
- 在 13 种 Allen 关系上定义 `AllenFuzzyTruth ∈ {DEFINITELY_TRUE, POSSIBLY_OVERLAPPING, DEFINITELY_FALSE}`，`UNKNOWN_TZ` 扩展 `[-12h, +14h]`；对齐 `I-14` 四类冲突分级（`POSSIBLY_OVERLAPPING` MUST NOT 被静默升级或丢弃）及 3 项 `ERR_ALLEN_*` 错误码。

## 2. 编译期锚点归一化与可证伪验收门禁（`GATE-CM17-01-01`..`06`）

- 相对时间严格绑定不可变编译期 `anchor_reference_time`（禁查询时钟重算 `ERR_NORM_QUERY_CLOCK_ANCHOR_FORBIDDEN`）、显式 `hemisphere_policy` 与锁定 `tzdb_version`、DST 强制 `REJECT_NONEXISTENT_SPRING_GAP` 与 `WIDEN_AMBIGUOUS_FALLBACK_FOLD`，校准指标标 `TO_VALIDATE`（`I-22`）。
- `GATE-CM17-01-01..06` 验证 11 字段模式、13 关系三值真值、`POTENTIAL_CONFLICT_NEEDS_DISAMBIGUATION` 保留、确定性重放、与 `CM15-06` 零重叠及 `I-23`/`I-24` 对等。
