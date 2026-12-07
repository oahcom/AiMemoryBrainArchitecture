# Agent Integration Validation Plan

Evidence layer: EVIDENCE.
Execution status: NOT YET MEASURED unless bound to an exact tested HEAD.

V3 reference:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. Validation layers

The four layers are cumulative and non-substitutable:

| Layer | Authority | Required evidence |
|---|---|---|
| LOCAL_OPERATOR_CHECK | Local operator | Exact HEAD, commands, exit codes, versions and outputs |
| CI_EXACT_HEAD | Repository CI | Workflow, check, run, exact HEAD and conclusion |
| INDEPENDENT_REVIEW | Separate reviewer/session | Session Evidence, exact HEAD, scope, findings and conclusion |
| OWNER_ACCEPTANCE | Designated C Owner/delegate | Explicit decision, exact HEAD, accepted scope and conditions |

A missing layer remains missing. CI does not replace independent review; review does not replace Owner acceptance.

### 1.1 Exact-head principle

Every result applies only to the exact 40-character commit SHA tested. A changed HEAD invalidates prior conclusions for the new HEAD. Branch names, abbreviated SHAs and prior runs are insufficient substitutes.

### 1.2 Result vocabulary

- `NOT YET MEASURED`: no qualifying execution evidence; not PASS, FAIL or waiver.
- `HISTORICAL_ONLY`: earlier state, with as-of time and historical subject.
- `NOT VERIFIED`: execution may exist but evidence has not been independently inspected.
- `PASS`/`FAIL`: only with an inspected result bound to the stated scope and HEAD.

Evidence records identify check, executor, repository, exact HEAD, time, result and evidence location.

## 2. Validation checklist

All criteria default to `BLOCKING`. Current execution status is `NOT YET MEASURED`.

| ID | Criterion | Required check | Owner | Failure disposition |
|---|---|---|---|---|
| VP-01 | Changed-path scope | Compare complete base-to-HEAD paths with authorized paths | Operator; reviewer verifies | Remove or separately authorize out-of-scope changes |
| VP-02 | English/Chinese parity | Exact equality of stable clause-ID sets | Operator; reviewer verifies | Restore one-to-one parity |
| VP-03 | Pure Markdown | Inspect full file for prohibited HTML/UI components | Operator; CI | Remove prohibited markup |
| VP-04 | Identifiers/SHA | Resolve every asserted 40-character SHA; do not invent IDs | Operator; reviewer | Correct/remove unsupported values |
| VP-05 | Historical values | Mark earlier values `HISTORICAL_ONLY` with as-of and subject | Operator; reviewer | Correct temporal classification |
| VP-06 | Unmeasured values | Mark unmeasured metrics/results `NOT YET MEASURED` | Operator; reviewer | Correct status or supply exact-HEAD evidence |
| VP-07 | Six required checks and Session Evidence | Capture all six exact-HEAD contexts and same-HEAD independent Session Evidence | CI; operator; reviewer | Stop on missing, pending, skipped, failed or mismatched evidence |
| VP-08 | Local evidence binding | Bind commands, exit codes, time and output to exact HEAD | Operator | Rerun stale checks |
| VP-09 | CI evidence binding | Record repository, workflow, check, run, exact HEAD and conclusion | CI; operator | Rerun/await exact-HEAD checks |
| VP-10 | Independent review | Separate session inspects actual content and diff; records exact HEAD and conclusion | Reviewer | Obtain new independent exact-HEAD review |
| VP-11 | C Owner acceptance | Explicit C decision against exact HEAD and accepted scope | C Owner/delegate | Keep acceptance pending |
| VP-12 | PR mergeability | Read live PR base/head, draft, conflicts, checks and reviews | Operator/platform | Do not claim merge readiness |
| VP-13 | Failure disposition | Record result, evidence, disposition and accountable Owner | Relevant check Owner; reviewer | Unresolved BLOCKING prevents progression |
| VP-14 | C authority boundary | Ensure C validation does not define I audit or G Applied/release acceptance | C Owner; reviewer | Correct boundary and obtain relevant Owner decision |

## 3. Required check record

For each of the six required contexts, record exact name, conclusion, run reference, tested HEAD and completion state. Missing, pending, skipped, cancelled or failed results are not a complete PASS.

Session Evidence must independently identify the same repository and exact HEAD, reviewer scope, findings and conclusion.

## 4. Failure and progression rules

1. `BLOCKING` failure stops progression.
2. `ADVISORY` remains visible with a named disposition Owner.
3. `NOT_APPLICABLE` requires reason and approval by the accountable contract/gate Owner.
4. `NOT YET MEASURED` is not PASS and cannot satisfy a blocking criterion.
5. New HEAD, base, required-check configuration or review-scope changes require reassessment.

## 5. Non-claims

This plan cannot prove execution, production security, performance, Provider approval, storage suitability, I audit acceptance or G Applied/release acceptance.

C validation covers C-owned artifacts and evidence binding only. I and G retain their respective acceptance authorities.

## 完整中文版本

## Agent 集成验证计划

证据层：EVIDENCE。
执行状态：除非绑定精确测试 HEAD，否则为 NOT YET MEASURED。

V3 参考：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. 验证层级

四个层级累计且不可互相替代：

| 层级 | 权威 | 所需证据 |
|---|---|---|
| LOCAL_OPERATOR_CHECK | 本地执行者 | 精确 HEAD、命令、退出码、版本和输出 |
| CI_EXACT_HEAD | 仓库 CI | 工作流、检查、Run、精确 HEAD 和结论 |
| INDEPENDENT_REVIEW | 独立审查者/会话 | Session Evidence、精确 HEAD、范围、发现和结论 |
| OWNER_ACCEPTANCE | 指定 C Owner/授权者 | 明确决定、精确 HEAD、接受范围和条件 |

缺失层级仍然是缺失。CI 不能替代独立审查；审查不能替代 Owner 验收。

### 1.1 精确 Head 原则

每项结果仅适用于实际测试的精确 40 字符提交 SHA。HEAD 变化会使此前结论对新 HEAD 失效。分支名称、缩写 SHA 和历史 Run 不能替代精确 SHA。

### 1.2 结果词汇

- `NOT YET MEASURED`：没有合格执行证据；不是 PASS、FAIL 或豁免。
- `HISTORICAL_ONLY`：较早状态，必须附 as-of 时间和历史对象。
- `NOT VERIFIED`：可能存在执行，但尚未独立检查证据。
- `PASS`/`FAIL`：仅适用于已检查且绑定指定范围和 HEAD 的结果。

证据记录标明检查项、执行者、仓库、精确 HEAD、时间、结果和证据位置。

## 2. 验证清单

所有判据默认 `BLOCKING`。当前执行状态为 `NOT YET MEASURED`。

| ID | 判据 | 必需检查 | Owner | 失败处置 |
|---|---|---|---|---|
| VP-01 | 变更路径范围 | 比较完整 base-to-HEAD 路径与授权路径 | 执行者；审查者核验 | 删除或单独授权范围外变更 |
| VP-02 | 中英对等 | 稳定条款 ID 集合精确相等 | 执行者；审查者核验 | 恢复一一对应 |
| VP-03 | 纯 Markdown | 检查完整文件是否含禁止 HTML/UI 组件 | 执行者；CI | 删除禁止标记 |
| VP-04 | 标识符/SHA | 解析每个声明的 40 字符 SHA；不得编造 ID | 执行者；审查者 | 修正/删除无依据值 |
| VP-05 | 历史值 | 较早值标记 `HISTORICAL_ONLY` 并附时间和对象 | 执行者；审查者 | 修正时间分类 |
| VP-06 | 未测量值 | 未测量指标/结果标记 `NOT YET MEASURED` | 执行者；审查者 | 修正状态或提供精确 HEAD 证据 |
| VP-07 | 六项必需检查和 Session Evidence | 收集六项精确 HEAD 上下文及同 HEAD 独立 Session Evidence | CI；执行者；审查者 | 缺失、待定、跳过、失败或 HEAD 不匹配时停止 |
| VP-08 | 本地证据绑定 | 命令、退出码、时间和输出绑定精确 HEAD | 执行者 | 重跑过期检查 |
| VP-09 | CI 证据绑定 | 记录仓库、工作流、检查、Run、精确 HEAD 和结论 | CI；执行者 | 重跑/等待精确 HEAD 检查 |
| VP-10 | 独立审查 | 独立会话检查实际内容和 diff；记录精确 HEAD 和结论 | 审查者 | 取得新的独立精确 HEAD 审查 |
| VP-11 | C Owner 验收 | 针对精确 HEAD 和接受范围作出明确 C 决定 | C Owner/授权者 | 保持验收待定 |
| VP-12 | PR 可合并性 | 读取实时 PR base/head、草稿、冲突、检查和审查 | 执行者/平台 | 不得声称已具备合并条件 |
| VP-13 | 失败处置 | 记录结果、证据、处置和负责 Owner | 相关检查 Owner；审查者 | 未解决 BLOCKING 阻止推进 |
| VP-14 | C 权威边界 | 确保 C 验证不定义 I 审计或 G Applied/发布验收 | C Owner；审查者 | 修正边界并取得相关 Owner 决定 |

## 3. 必需检查记录

六项必需上下文分别记录精确名称、结论、Run 引用、测试 HEAD 和完成状态。缺失、待定、跳过、取消或失败都不是完整 PASS。

Session Evidence 必须独立标明相同仓库和精确 HEAD、审查范围、发现及结论。

## 4. 失败和推进规则

1. `BLOCKING` 失败停止推进。
2. `ADVISORY` 必须保持可见并指定处置 Owner。
3. `NOT_APPLICABLE` 必须有理由，并由负责的契约/门禁 Owner 批准。
4. `NOT YET MEASURED` 不是 PASS，不能满足阻塞判据。
5. 新 HEAD、base、必需检查配置或审查范围变化都要求重新评估。

## 5. 非声明

本文不能证明执行完成、生产安全、性能、Provider 批准、存储适用性、I 审计验收或 G Applied/发布验收。

C 验证仅覆盖 C 自有工件和证据绑定。I 和 G 保留各自验收权威。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §1 四层逐项长说明 | 压缩为层级表 |
| VP-01–14 逐项处置长段 | 保留判据、Owner 和处置 |
| §3 六项检查重复操作步骤 | 合并为记录要求 |
| §4 失败案例展开 | 合并为推进规则 |
