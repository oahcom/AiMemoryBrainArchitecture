# Validation Index

Evidence layer: EVIDENCE.
Execution status: NOT YET MEASURED unless an inspected result is recorded.

## 1. Directory scope

`validation/` stores reproducible validation plans, procedures, fixture specifications and acceptance criteria.

It does not store authoritative test results, CI logs, Runtime evidence or audit records. Observed outcomes belong in the applicable evidence artifacts.

## 2. Criterion levels

Every criterion MUST declare a level:

- `BLOCKING`: failure prevents acceptance of the scoped deliverable/gate. The accountable contract Owner decides whether the requirement is mandatory; the gate Owner decides gate passage.
- `ADVISORY`: informative failure/absence that does not independently block the gate. The requirement Owner determines classification; authorized decision Owner accepts residual risk.
- `NOT_APPLICABLE`: criterion does not apply to the declared target/phase/configuration. Requires reason and accountable contract/gate Owner approval.

A criterion without level, scope and accountable decision Owner is `INCOMPLETE`.

## 3. Validation is not execution evidence

The following remain separate:

1. Local validation: proves only the observed local environment and scope.
2. CI validation: requires the actual workflow/run and tested revision.
3. Merge gate: requires actual configured branch protection, required checks, review and merge-policy state.

None substitutes for another.

## 4. Measurement and result language

- `NOT YET MEASURED`: validation has not run.
- `NOT VERIFIED`: execution may exist but evidence has not been inspected.
- `HISTORICAL_ONLY`: earlier result, not current HEAD evidence.
- `PASS` / `FAIL`: requires an inspected execution result and defined criterion.
- `EXPECTED TO PASS`, planned commands and Draft tests are not measured results.
- Skipped tests are not PASS; record skip status and reason.
- Do not invent Run IDs, revisions, environments or test counts.

## 5. Relationship to evidence/

- `validation/` defines how to validate: scenarios, procedures, fixtures, severity and acceptance criteria.
- `evidence/` records what was observed: source, collection method, as-of, verifiable handle and limitations.

A plan cannot prove execution. An evidence entry cannot replace a reproducible validation procedure.

## 6. Non-claims

This directory cannot prove that validation ran, that a gate passed, or that production behavior conforms. It cannot assume I audit authority or G Applied/release acceptance.

## 7. Normative requirements

- **TR1C-V-001:** `validation/` MUST contain reproducible plans and criteria, not authoritative test-result storage.
- **TR1C-V-002:** Every criterion MUST declare `BLOCKING`, `ADVISORY` or `NOT_APPLICABLE`, scope and accountable decision Owner.
- **TR1C-V-003:** `NOT_APPLICABLE` MUST state its reason and MUST be approved by the accountable contract/gate Owner.
- **TR1C-V-004:** Local validation, CI validation and merge-gate satisfaction MUST be reported separately.
- **TR1C-V-005:** Unexecuted validation MUST be `NOT YET MEASURED`; expected outcomes are not measurements.
- **TR1C-V-006:** `PASS` and `FAIL` MUST be supported by inspected execution results in the stated environment and scope.

## 完整中文版本

## 校验索引

证据层：EVIDENCE。
执行状态：除非记录了已检查结果，否则为 NOT YET MEASURED。

## 1. 目录定位

`validation/` 存储可复现的验证计划、程序、Fixture 规范和验收判据。

它不存储权威测试结果、CI 日志、Runtime 证据或审计记录。观察结果属于适用的 evidence 工件。

## 2. 判据等级

每项判据 MUST 声明等级：

- `BLOCKING`：失败阻止指定交付物/门禁验收。是否属于强制要求由契约 Owner 决定；门禁是否通过由门禁 Owner 决定。
- `ADVISORY`：提供信息但不独立阻止门禁。要求 Owner 决定分类；授权决策 Owner 接受剩余风险。
- `NOT_APPLICABLE`：不适用于指定目标/阶段/配置。必须说明原因，并取得负责的契约/门禁 Owner 批准。

缺少等级、范围或负责决策 Owner 的判据属于 `INCOMPLETE`。

## 3. 校验不等于执行证据

以下内容必须保持分离：

1. 本地校验：只证明已观察的本地环境和范围。
2. CI 校验：必须具有实际工作流/Run 和测试修订。
3. 合并门禁：必须具有实际配置的分支保护、必需检查、审查和合并策略状态。

三者不能相互替代。

## 4. 测量与结果用语

- `NOT YET MEASURED`：尚未执行校验。
- `NOT VERIFIED`：可能已执行，但证据尚未检查。
- `HISTORICAL_ONLY`：较早结果，不是当前 HEAD 证据。
- `PASS` / `FAIL`：需要已检查的执行结果和明确判据。
- `EXPECTED TO PASS`、计划命令和 Draft 测试不是实测结果。
- 跳过测试不等于 PASS；必须记录跳过状态和原因。
- 不得编造 Run ID、修订版本、环境或测试数量。

## 5. 与 evidence/ 的分工

- `validation/` 定义如何校验：场景、程序、Fixture、严重级别和验收判据。
- `evidence/` 记录观察结果：来源、采集方式、as-of、可核验句柄和限制。

计划不能证明已经执行。证据条目不能替代可复现的验证程序。

## 6. 非声明

本目录不能证明校验已经执行、门禁已经通过或生产行为符合要求。它不能接管 I 审计权威或 G Applied/发布验收权威。

## 7. 规范性要求

- **TR1C-V-001：** `validation/` MUST 存放可复现计划和判据，不是权威测试结果存储。
- **TR1C-V-002：** 每项判据 MUST 声明 `BLOCKING`、`ADVISORY` 或 `NOT_APPLICABLE`、适用范围及负责决策 Owner。
- **TR1C-V-003：** `NOT_APPLICABLE` MUST 说明理由，并 MUST 取得负责契约/门禁 Owner 批准。
- **TR1C-V-004：** 本地校验、CI 校验和合并门禁满足情况 MUST 分别报告。
- **TR1C-V-005：** 未执行校验 MUST 标记 `NOT YET MEASURED`；预期结果不是测量结果。
- **TR1C-V-006：** `PASS` 和 `FAIL` MUST 由指定环境和范围内已检查的执行结果支持。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §2 判据等级长解释 | 保留等级及 Owner |
| §3 校验层级逐项展开 | 合并为三项独立定义 |
| §4 结果用语展开 | 保留原始状态标识 |
| §5 目录职责重复解释 | 压缩为职责对照 |
