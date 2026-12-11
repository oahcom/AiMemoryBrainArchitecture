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

## 1. `FuzzyTimeValueAndGranularityContract`

- **规范 11 字段结构**：`lower_bound`、`upper_bound`（外支撑区间），`core_lower_bound`、`core_upper_bound`（可空内核心），`bound_closure ∈ {CLOSED_OPEN, CLOSED_CLOSED, OPEN_UNBOUNDED_START, OPEN_UNBOUNDED_END}`，`precision`（13 级枚举：`CENTURY, DECADE, YEAR, SEASON, QUARTER, MONTH, MONTH_PART, WEEK, DAY, DAY_PART, HOUR, MINUTE, SECOND`），`timezone_mode ∈ {EXPLICIT_IANA, FIXED_OFFSET, FLOATING_LOCAL, UNKNOWN_TZ}`，`timezone`（仅在 `FLOATING_LOCAL` / `UNKNOWN_TZ` 下为 null），`certainty ∈ {EXACT, APPROXIMATE, UNCERTAIN, APPROXIMATE_AND_UNCERTAIN}`，`edtf_repr`（ISO 8601-2 / EDTF），`source_text`（不可变原文短语）。
- **反伪精确化**：严禁在缺乏显式证据时将模糊时间短语坍缩为合成瞬时点；`source_text` 与 `precision` MUST 在序列化与压缩中保留。
- **Fail-Closed 错误码**：`ERR_FUZZY_TIME_INVALID_BOUNDS`、`ERR_FUZZY_TIME_FALSE_PRECISION`、`ERR_FUZZY_TIME_MISSING_SOURCE_TEXT`、`ERR_FUZZY_TIME_INVALID_EDTF`、`ERR_FUZZY_TIME_TZ_CONFLICT`。

## 2. `UncertainAllenIntervalAlgebraContract`（`I-14`）

- **三值逻辑**：在 `[lower_bound, upper_bound)` 与 `[core_lower_bound, core_upper_bound)` 上对全部 13 种 Allen 区间关系求值 `AllenFuzzyTruth ∈ {DEFINITELY_TRUE, POSSIBLY_OVERLAPPING, DEFINITELY_FALSE}`。
- **保守时区扩展**：`UNKNOWN_TZ` 操作数在关系求值前应用保守的 `[-12h, +14h]` 外区间扩展。
- **冲突分级（`I-14`）**：`HARD_CONFLICT`、`POTENTIAL_CONFLICT_NEEDS_DISAMBIGUATION`、`NO_CONFLICT`、`UNCOMPARABLE_MISSING_TZ`。`POSSIBLY_OVERLAPPING` MUST NOT 被静默升级为 `HARD_CONFLICT` 或降级丢弃为 `NO_CONFLICT`。
- **Fail-Closed 错误码**：`ERR_ALLEN_UNBOUNDED_OPERAND`、`ERR_ALLEN_CONFLICT_ESCALATION_VIOLATION`、`ERR_ALLEN_INCOMPATIBLE_CLOSURE`。

## 3. `RelativeTimeNormalizationAndCalibrationContract`（`I-16`、`I-22`）

- **编译期锚点不可变性**：相对时间短语严格依据编译期 `anchor_reference_time`（`EVENT_TIME | OBSERVATION_TIME | EXPLICIT_CONTEXT_ANCHOR`）归一化；严禁使用查询时钟重算（`ERR_NORM_QUERY_CLOCK_ANCHOR_FORBIDDEN`）。
- **历法与 DST 确定性**：显式 `hemisphere_policy` 与锁定 `tzdb_version`；DST 强制 `REJECT_NONEXISTENT_SPRING_GAP`（`ERR_NORM_DST_NONEXISTENT_LOCAL_TIME`）与 `WIDEN_AMBIGUOUS_FALLBACK_FOLD`。
- **校准指标（`I-22`）**：分别追踪 `false_conflict_rate [TO_VALIDATE]`、`missed_conflict_rate [TO_VALIDATE]`、4 类 `normalization_error_rate [TO_VALIDATE]` 与 `conflict_detection_overhead_ms [TO_VALIDATE]`。

## 4. 可证伪验收门禁（`GATE-CM17-01-01`..`06`）

- `GATE-CM17-01-01`：模式校验覆盖全部 11 字段、13 级 `precision`、`timezone_mode`，并对合成伪精确化 Fail-Closed 拒收。
- `GATE-CM17-01-02`：全部 13 种 Allen 关系在精确、模糊与 `UNKNOWN_TZ`（`[-12h, +14h]`）操作数对上输出确定性 `AllenFuzzyTruth`。
- `GATE-CM17-01-03`：冲突分类器保留 `POTENTIAL_CONFLICT_NEEDS_DISAMBIGUATION`，无静默升级或抹除（`I-14`）。
- `GATE-CM17-01-04`：编译期 `anchor_reference_time` 不可变性与 DST 跳变/重叠规则通过确定性重放（`I-16`）。
- `GATE-CM17-01-05`：与 `CM15-06 (#3422)` 零重叠；所有数值阈值标记 `TO_VALIDATE`（`I-22`）。
- `GATE-CM17-01-06`：`docs/en/` 与 `docs/zh-CN/` 双语对等（`I-23`/`I-24`）及 Stage-1 零冲突独立创建通过验证。
