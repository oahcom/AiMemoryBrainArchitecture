# Evidence Index

**Document:** `TECH-REALITY-001-C`  
**Purpose:** Define how evidence references in this directory are classified, recorded, and consumed.

## 1. Directory scope

`evidence/` is a **reference-oriented evidence index**. It identifies source material, captured observations, and verifiable handles so reviewers can locate and independently inspect the underlying material.

It is not an immutable audit store. Immutable security and audit authority belongs to Owner I and its governed systems. A file in this directory, a copied log, or a trace excerpt MUST NOT be represented as the authoritative audit record.

## 2. Evidence classifications

- `HISTORICAL_ONLY` — Evidence captured for a past state, version, or time window. It may explain prior decisions but MUST NOT be presented as proof of current behavior without a fresh check.
- `REPOSITORY_OBSERVED` — Bytes, metadata, or repository state directly inspected at a stated revision or time. This establishes what was observed in that scope, not whether the content is correct or approved.
- `NOT_VERIFIED` — A claim or source has been identified, but the required inspection or independent verification has not been completed.
- `NOT YET MEASURED` — A required runtime, CI, performance, integration, or other measurement has not been performed. Do not replace this status with an estimate or expected result.

Classification describes evidence maturity and scope; it does not grant authority or imply approval.

## 3. What this directory proves

When the reference is complete and its handle remains accessible, an entry can establish:

- Which source type was consulted.
- How the source was collected or inspected.
- The `as-of` time or revision to which the observation applies.
- Which specific bytes, revision, or run can be independently checked.

An entry does **not**, by itself, establish:

- Factual truth, correctness, completeness, or runtime behavior beyond the observed scope.
- Approval by any Owner, including cross-owner approval.
- Authorization, immutable audit admissibility, or production readiness.
- That a historical observation remains true at the present time.

## 4. Required evidence reference format

Every evidence entry MUST include all four fields:

| Required field | Meaning |
|---|---|
| Source type | Repository file, commit, blob, CI run, official specification, runtime observation, or other explicit source category |
| Collection method | How it was obtained: direct repository fetch, pinned source inspection, CI log inspection, controlled execution, etc. |
| `as-of` | Timestamp, revision, version, or explicitly bounded observation time |
| Verifiable handle | Exact commit, blob, or run ID that allows the observation to be checked |

If any field is absent, mark the entry `INCOMPLETE`. A URL or descriptive filename alone is not a substitute for a required verifiable handle where a commit, blob, or run ID is applicable. Never invent, abbreviate, or infer an identifier.

For a source that has no commit/blob/run handle, state that limitation explicitly and mark the reference `INCOMPLETE` until an acceptable independently verifiable handle is available. For work not performed, use `NOT YET MEASURED`; do not fabricate a run.

## 5. Relationship to files in this directory

This README defines the index conventions only. Other files under `evidence/` contain source inventories, pinned references, captured observations, or evidence-specific notes. They remain responsible for their own scope, dates, limitations, and handles.

Do not duplicate another file's substantive analysis here. Link to the relevant evidence entry and preserve its classification and limitations when citing it elsewhere.

## 6. Normative requirements

- **TR1C-E-001:** `evidence/` MUST be treated as a reference index, not as the immutable audit authority; I retains audit authority.
- **TR1C-E-002:** Each evidence entry MUST state its evidence classification and scope.
- **TR1C-E-003:** Each evidence reference MUST contain source type, collection method, `as-of`, and a verifiable handle; otherwise it MUST be marked `INCOMPLETE`.
- **TR1C-E-004:** Historical or repository-observed evidence MUST NOT be represented as proof of present truth, Owner approval, or production readiness.
- **TR1C-E-005:** Unperformed measurements MUST be marked `NOT YET MEASURED`; expected outcomes MUST NOT be reported as observed results.
- **TR1C-E-006:** Referencing evidence MUST preserve the source's limitations and MUST NOT upgrade its authority or classification.

---

## 完整中文版本

# 证据索引

**文档：** `TECH-REALITY-001-C`  
**目的：** 定义本目录中证据引用的分类、记录和使用方式。

## 1. 目录定位

`evidence/` 是**引用型证据索引**，用于标识来源材料、已采集观察和可核验句柄，使审查者能够定位并独立检查底层材料。

本目录不是不可变审计存储。不可变安全与审计权威归 Owner I 及其治理系统所有。本目录中的文件、复制的日志或 Trace 摘录 MUST NOT 被表述为权威审计记录。

## 2. 证据分类

- `HISTORICAL_ONLY` — 为过去的状态、版本或时间窗口采集的证据。它可以解释历史决策，但未经重新检查 MUST NOT 被用作当前行为的证明。
- `REPOSITORY_OBSERVED` — 在明确的修订版本或时间点直接检查到的字节、元数据或仓库状态。它只能证明该范围内观察到了什么，不能证明内容正确或已获批准。
- `NOT_VERIFIED` — 已识别某项主张或来源，但尚未完成所需检查或独立验证。
- `NOT YET MEASURED` — 尚未执行所需的 Runtime、CI、性能、集成或其他测量。不得用估计值或预期结果替代。

分类描述证据成熟度和适用范围；它不授予权威，也不意味着已经批准。

## 3. 本目录能证明什么、不能证明什么

当引用完整且句柄仍可访问时，条目可以证明：

- 查阅了哪种来源类型。
- 如何采集或检查该来源。
- 观察适用的 `as-of` 时间或修订版本。
- 哪些具体字节、修订版本或运行记录可以被独立核验。

条目本身不能证明：

- 事实真实性、正确性、完整性，或超出观察范围的运行时行为。
- 任何 Owner 的批准，包括跨 Owner 批准。
- 授权、不可变审计可采信性或生产就绪。
- 历史观察在当前时点仍然成立。

## 4. 必需的证据引用格式

每条证据 MUST 包含以下四个字段：

| 必需字段 | 含义 |
|---|---|
| 来源类型 | 仓库文件、Commit、Blob、CI Run、官方规范、Runtime 观察或其他明确的来源类别 |
| 采集方式 | 获取方式，例如直接仓库读取、固定版本来源检查、CI 日志检查、受控执行等 |
| `as-of` | 时间戳、修订版本、版本号或明确限定的观察时间 |
| 可核验句柄 | 可供检查该观察的精确 Commit、Blob 或 Run ID |

缺少任何字段时，必须将条目标记为 `INCOMPLETE`。如果适用 Commit、Blob 或 Run ID，仅有 URL 或描述性文件名不能替代必需的可核验句柄。不得编造、缩写或推断标识符。

如果来源没有 Commit/Blob/Run 句柄，必须明确说明这一限制；在获得可接受的独立核验句柄前，将引用标记为 `INCOMPLETE`。尚未执行的工作应标记为 `NOT YET MEASURED`，不得伪造 Run。

## 5. 与本目录其他文件的关系

本 README 只定义索引约定。`evidence/` 下的其他文件负责保存来源清单、固定引用、采集观察或特定证据说明。每个文件仍须对自身范围、日期、限制和句柄负责。

不要在此重复其他文件的实质分析。引用时应链接到相关证据条目，并在其他文档中保留其分类和限制。

## 6. 规范性要求

- **TR1C-E-001：** `evidence/` MUST 被视为引用索引，而不是不可变审计权威；审计权威由 I 保留。
- **TR1C-E-002：** 每条证据 MUST 声明其证据分类和适用范围。
- **TR1C-E-003：** 每条证据引用 MUST 包含来源类型、采集方式、`as-of` 和可核验句柄；否则 MUST 标记为 `INCOMPLETE`。
- **TR1C-E-004：** 历史证据或仓库观察证据 MUST NOT 被表述为当前事实、Owner 批准或生产就绪的证明。
- **TR1C-E-005：** 未执行的测量 MUST 标记为 `NOT YET MEASURED`；不得将预期结果报告为观察结果。
- **TR1C-E-006：** 引用证据 MUST 保留来源本身的限制，MUST NOT 提升其权威级别或分类。
