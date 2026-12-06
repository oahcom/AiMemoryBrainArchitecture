# Validation Index

**Document:** `TECH-REALITY-001-C`  
**Purpose:** Define the role, severity levels, and reporting boundaries of reproducible validation assets.

## 1. Directory scope

`validation/` stores **reproducible validation plans, procedures, fixtures specifications, and acceptance criteria**. It defines how a claim or interface is to be checked. It is not the authoritative repository for test results, CI logs, runtime evidence, or audit records.

Record observed outcomes through the applicable evidence and result artifacts, with their own source, collection method, `as-of`, and verifiable handles.

## 2. Criterion levels

Every validation criterion MUST declare one of these levels:

- `BLOCKING` — Failure prevents the scoped deliverable, interface, or gate from being accepted. Use only when the requirement is mandatory for that scope and the failure demonstrates a contract violation, safety/security boundary failure, or unmet release prerequisite. The accountable contract Owner decides whether the requirement is mandatory; the gate Owner decides whether the gate passes.
- `ADVISORY` — Failure or absence is informative but does not independently block the scoped gate. Use for recommendations, diagnostics, non-mandatory coverage, or explicitly accepted residual limitations. The accountable requirement Owner determines whether it is advisory; acceptance of residual risk belongs to the authorized decision Owner.
- `NOT_APPLICABLE` — The criterion does not apply to the declared target, configuration, phase, or execution context. State the reason and scope. The accountable contract or gate Owner must approve this classification; an author or test operator MUST NOT self-waive a relevant criterion.

A criterion without a declared level, scope, and accountable decision Owner is `INCOMPLETE`.

## 3. Validation is not execution evidence

The following are separate and MUST NOT be substituted for one another:

1. **Local validation** — A command or test executed in a named local environment. It proves only the observed result in that environment and scope.
2. **CI validation** — A workflow executed by the identified CI system against a specified revision and configuration. It requires the actual workflow/run result.
3. **Merge gate** — The repository's applicable branch protection, required checks, review, and merge policy. It is satisfied only by the actual configured gate state.

Therefore:

- Local PASS MUST NOT be reported as CI PASS.
- CI PASS MUST NOT, by itself, be reported as merge-gate satisfaction.
- A configured merge gate MUST NOT be assumed to have run or passed merely because a local command or individual CI job passed.
- Reports MUST identify the environment, revision, command/workflow, result, and verifiable run or log handle where available.

## 4. Measurement and result language

- If a validation has not actually run, report `NOT YET MEASURED`.
- If it ran but its result or required evidence has not been inspected, report `NOT VERIFIED`.
- Report `PASS` or `FAIL` only for an observed execution with a defined criterion and inspectable result.
- `EXPECTED TO PASS`, a planned command, a draft test, or a successful neighboring test is not a measured result.
- A skipped test is not a pass. State the skip and its reason.
- Do not invent run IDs, revisions, environment details, or test counts. If unavailable, state `NOT YET MEASURED` or `NOT VERIFIED` as applicable.

## 5. Relationship to evidence/

The two directories have distinct responsibilities:

- `validation/` defines **how to validate**: scenarios, procedures, fixtures, criterion levels, and acceptance conditions.
- `evidence/` records and indexes **what was observed**: source references, collection method, `as-of`, verifiable handles, and limitations.

A validation plan is not proof that a test ran. An evidence entry is not a substitute for a reproducible validation procedure. Cross-reference the corresponding plan and evidence without conflating them.

## 6. Normative requirements

- **TR1C-V-001:** `validation/` MUST contain reproducible validation plans and criteria, not be treated as the authoritative test-result store.
- **TR1C-V-002:** Every criterion MUST declare `BLOCKING`, `ADVISORY`, or `NOT_APPLICABLE`, its scope, and the accountable decision Owner.
- **TR1C-V-003:** `NOT_APPLICABLE` MUST include a reason and MUST be approved by the accountable contract or gate Owner.
- **TR1C-V-004:** Local validation, CI validation, and merge-gate satisfaction MUST be reported as distinct states; none substitutes for another.
- **TR1C-V-005:** Unexecuted validation MUST be reported as `NOT YET MEASURED`; expected results MUST NOT be presented as measured results.
- **TR1C-V-006:** `PASS` and `FAIL` MUST be backed by an inspected execution result within a stated environment and scope.

---

## 完整中文版本

# 校验索引

**文档：** `TECH-REALITY-001-C`  
**目的：** 定义可复现校验资产的定位、判据等级和结果报告边界。

## 1. 目录定位

`validation/` 存放**可复现的校验计划、执行流程、Fixture 规范和验收判据**。它定义如何检查某项主张或接口，不是测试结果、CI 日志、Runtime 证据或审计记录的权威存放地。

实际观察到的结果应通过适用的证据与结果工件记录，并为其提供独立的来源、采集方式、`as-of` 和可核验句柄。

## 2. 判据等级

每项校验判据 MUST 声明以下等级之一：

- `BLOCKING` — 失败会阻止指定交付物、接口或门禁被接受。仅当要求对该范围具有强制性，且失败证明存在契约违反、安全/安保边界失效或未满足发布前提时，才使用此等级。负责的契约 Owner 决定要求是否强制；门禁 Owner 决定门禁是否通过。
- `ADVISORY` — 失败或缺失具有参考意义，但本身不会阻止指定门禁。用于建议、诊断、非强制覆盖率或已明确接受的剩余限制。负责的需求 Owner 判定其是否为建议项；剩余风险的接受权属于获授权的决策 Owner。
- `NOT_APPLICABLE` — 该判据不适用于声明的目标、配置、阶段或执行上下文。必须说明理由和适用范围。负责的契约或门禁 Owner 必须批准该分类；作者或测试执行者 MUST NOT 自行豁免相关判据。

没有声明等级、范围和负责决策 Owner 的判据属于 `INCOMPLETE`。

## 3. 校验不等于执行证据

以下是不同状态，MUST NOT 相互替代：

1. **本地校验** — 在指定本地环境中执行的命令或测试。它只能证明该环境和范围内观察到的结果。
2. **CI 校验** — 由指定 CI 系统针对特定修订版本和配置执行的 Workflow。必须有实际 Workflow/Run 结果。
3. **合并门禁** — 仓库适用的分支保护、必需检查、Review 和合并策略。只有实际配置的门禁状态才能证明其满足情况。

因此：

- 本地 PASS MUST NOT 报告为 CI PASS。
- CI PASS 本身 MUST NOT 被报告为合并门禁已满足。
- 不能仅因本地命令或某个 CI Job 通过，就假定已配置的合并门禁已经运行或通过。
- 报告 MUST 标明环境、修订版本、命令/Workflow、结果，以及可用时的可核验 Run 或日志句柄。

## 4. 测量与结果用语

- 校验尚未实际执行时，报告 `NOT YET MEASURED`。
- 校验已经执行，但结果或必需证据尚未检查时，报告 `NOT VERIFIED`。
- 只有在存在已定义判据且执行结果可检查时，才能报告 `PASS` 或 `FAIL`。
- `EXPECTED TO PASS`、计划执行的命令、Draft 测试或相邻测试成功，都不是已测量结果。
- 被跳过的测试不等于通过。必须说明跳过状态及原因。
- 不得编造 Run ID、修订版本、环境细节或测试数量。信息不可用时，根据实际情况报告 `NOT YET MEASURED` 或 `NOT VERIFIED`。

## 5. 与 evidence/ 的分工

两个目录的职责不同：

- `validation/` 定义**如何校验**：场景、流程、Fixture、判据等级和验收条件。
- `evidence/` 记录并索引**实际观察到了什么**：来源引用、采集方式、`as-of`、可核验句柄和限制。

校验计划不能证明测试已经执行。证据条目也不能替代可复现的校验流程。可以交叉引用对应计划与证据，但不得混淆二者。

## 6. 规范性要求

- **TR1C-V-001：** `validation/` MUST 存放可复现的校验计划和判据，不得被视为权威测试结果存储。
- **TR1C-V-002：** 每项判据 MUST 声明 `BLOCKING`、`ADVISORY` 或 `NOT_APPLICABLE`，并声明适用范围和负责决策的 Owner。
- **TR1C-V-003：** `NOT_APPLICABLE` MUST 说明理由，并 MUST 经负责的契约或门禁 Owner 批准。
- **TR1C-V-004：** 本地校验、CI 校验和合并门禁满足情况 MUST 作为不同状态报告；三者不可相互替代。
- **TR1C-V-005：** 未执行的校验 MUST 报告为 `NOT YET MEASURED`；不得将预期结果表述为已测量结果。
- **TR1C-V-006：** `PASS` 和 `FAIL` MUST 有指定环境和范围内、已经检查的执行结果作为依据。
