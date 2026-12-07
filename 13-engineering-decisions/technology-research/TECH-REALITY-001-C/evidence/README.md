# Evidence Index

Evidence layer: EVIDENCE.
Purpose: Index source material and independently verifiable observations.

## 1. Directory scope

`evidence/` is a reference index, not an immutable audit store. Owner I retains security/audit authority. A copied log or Trace is not automatically an authoritative audit record.

## 2. Evidence classifications

- `HISTORICAL_ONLY`: evidence for an earlier state/version/time; not proof of current behavior without a fresh check.
- `REPOSITORY_OBSERVED`: directly inspected repository bytes/metadata/state at a stated revision/time; proves only that observation.
- `NOT_VERIFIED`: required inspection or independent verification is incomplete.
- `NOT YET MEASURED`: required runtime, CI, performance or integration measurement has not been performed.

Classification does not grant authority or imply approval.

## 3. What this directory proves

A complete accessible reference can identify:
- Source type and collection method.
- Applicable as-of time or revision.
- Exact bytes, revision or run available for independent inspection.

It cannot prove truth, Owner approval, production readiness, runtime behavior or immutable audit status.

## 4. Evidence reference format

Each reference records:

| Field | Required value |
|---|---|
| Source type | Repository file, Commit, Blob, CI Run, official specification or Runtime observation |
| Collection method | Direct read, pinned source inspection, CI log or controlled execution |
| `as-of` | Timestamp, revision, version or bounded observation time |
| Verifiable handle | Exact Commit, Blob or Run ID |

Missing fields make the reference `INCOMPLETE`. A URL or descriptive filename does not replace a required immutable handle. Never invent or abbreviate identifiers.

Unperformed work remains `NOT YET MEASURED`.

## 5. Relationship to evidence files

This README defines indexing only. Other evidence files own their source inventory, pinned references and observations. Do not duplicate their substantive analysis; link to the relevant entry and retain its classification and limits.

## 6. Non-claims

This directory cannot prove authorization, audit admissibility, Commit, Applied, production behavior or cross-owner acceptance.

## 7. Normative requirements

- **TR1C-E-001:** `evidence/` MUST remain a reference index, not immutable audit authority; I retains audit authority.
- **TR1C-E-002:** Each reference MUST state evidence classification and scope.
- **TR1C-E-003:** Each reference MUST include source type, collection method, `as-of` and verifiable handle; otherwise mark `INCOMPLETE`.
- **TR1C-E-004:** `HISTORICAL_ONLY` and `REPOSITORY_OBSERVED` MUST NOT be represented as current fact, Owner approval or production readiness.
- **TR1C-E-005:** Unperformed measurements MUST be `NOT YET MEASURED`; expected outcomes are not observations.
- **TR1C-E-006:** Evidence limitations and classifications MUST NOT be upgraded by citation.

## 完整中文版本

## 证据索引

证据层：EVIDENCE。
目的：索引来源材料和可独立核验的观察。

## 1. 目录定位

`evidence/` 是引用索引，不是不可变审计存储。Owner I 保留安全/审计权威。复制日志或 Trace 不会自动成为权威审计记录。

## 2. 证据分类

- `HISTORICAL_ONLY`：较早状态/版本/时间的证据；未经重新检查不能证明当前行为。
- `REPOSITORY_OBSERVED`：在指定修订/时间直接检查的仓库内容/元数据/状态；仅证明该观察。
- `NOT_VERIFIED`：所需检查或独立核验尚未完成。
- `NOT YET MEASURED`：尚未执行所需 Runtime、CI、性能或集成测量。

分类不授予权威或暗示批准。

## 3. 本目录能证明什么

完整且可访问的引用可以标明：
- 来源类型和采集方法。
- 适用的 as-of 时间或修订版本。
- 可供独立检查的精确内容、修订或 Run。

不能证明真实性、Owner 批准、生产就绪、Runtime 行为或不可变审计状态。

## 4. 证据引用格式

每条引用记录：

| 字段 | 必需值 |
|---|---|
| 来源类型 | 仓库文件、Commit、Blob、CI Run、官方规范或 Runtime 观察 |
| 采集方式 | 直接读取、固定来源检查、CI 日志或受控执行 |
| `as-of` | 时间戳、修订、版本或限定观察时间 |
| 可核验句柄 | 精确 Commit、Blob 或 Run ID |

缺少字段时标记 `INCOMPLETE`。URL 或描述性文件名不能替代必需的不可变句柄。不得编造或缩写标识符。

未执行工作仍为 `NOT YET MEASURED`。

## 5. 与其他证据文件的关系

本 README 仅定义索引。其他 evidence 文件负责自己的来源清单、固定引用和观察。不得重复其主体分析；引用相关条目并保留其分类和限制。

## 6. 非声明

本目录不能证明授权、审计可采信性、Commit、Applied、生产行为或跨 Owner 接受。

## 7. 规范性要求

- **TR1C-E-001：** `evidence/` MUST 保持为引用索引，不是不可变审计权威；I 保留审计权威。
- **TR1C-E-002：** 每条引用 MUST 声明证据分类和范围。
- **TR1C-E-003：** 每条引用 MUST 包含来源类型、采集方式、`as-of` 和可核验句柄；否则标记 `INCOMPLETE`。
- **TR1C-E-004：** `HISTORICAL_ONLY` 和 `REPOSITORY_OBSERVED` MUST NOT 被表述为当前事实、Owner 批准或生产就绪。
- **TR1C-E-005：** 未执行测量 MUST 标记 `NOT YET MEASURED`；预期结果不是观察结果。
- **TR1C-E-006：** 引用 MUST NOT 提升证据限制或分类。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §3 证据能力展开 | 压缩为证明/非证明边界 |
| §4 引用字段长说明 | 保留字段表 |
| §5 文件关系展开 | 压缩为目录职责 |
