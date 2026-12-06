# Agent Integration Validation Plan

**Document role:** C-side validation plan for TECH-REALITY-001-C. This document defines validation evidence and gates; it does not claim that validation has been executed or passed.

**Execution status:** All checks in this plan are **NOT YET MEASURED** unless a result is recorded against an exact 40-character commit head. A plan, checklist, or successful run on another head is not a validation result for the current head.

## 1. Validation layers

The four layers are cumulative and non-substitutable. Each layer answers a different question.

| Layer | Who executes | Required evidence | Can it replace the preceding layer? |
|---|---|---|---|
| `LOCAL_OPERATOR_CHECK` | The operator working in the checkout intended for submission | Exact local HEAD, command lines, exit codes, tool versions, and machine-readable or retained output | No. It is the first layer and does not establish CI, independent review, or Owner acceptance. |
| `CI_EXACT_HEAD` | The repository CI system, with results read by the operator or reviewer | Repository, workflow, check name, run URL or immutable run reference, exact tested HEAD, conclusion, and completion status | No. Local success cannot substitute for CI success; CI success cannot substitute for independent review. |
| `INDEPENDENT_REVIEW` | A reviewer in a separate session, not merely the author re-reading their own work | `Session Evidence` identifying the reviewed repository and exact 40-character HEAD, review scope, findings, and explicit conclusion | No. CI success cannot substitute for independent review; independent review cannot substitute for Owner acceptance. |
| `OWNER_ACCEPTANCE` | The designated C Owner or explicitly delegated C acceptance authority | Recorded acceptance decision, accepting authority, exact repository and HEAD, scope accepted, and outstanding conditions | No. It is the final C-side acceptance layer and cannot be inferred from any preceding layer. |

**Non-substitution rule:** Local checks passing do not mean CI passed. CI passing does not mean independent review passed. Independent review passing does not mean the Owner accepted the change. The four layers cannot replace one another in either direction. A missing layer remains missing; it must not be inferred from another layer's result.

### 1.1 Exact-head principle

Every validation conclusion applies only to the exact 40-character commit HEAD on which the relevant check actually ran. Record the full SHA, not an abbreviated prefix, branch name, PR title, or moving reference. The SHA must contain exactly 40 hexadecimal characters and must resolve to the intended repository commit.

If HEAD changes for any reason, including a rebase, merge, amend, cherry-pick, generated-file update, or additional commit, all prior conclusions are stale for the new HEAD. Re-run the affected checks and re-establish all four layers required for the new submission state. Do not copy, inherit, or present a result from an earlier HEAD as a result for the new HEAD.

A result without a resolvable exact HEAD is not an exact-head result. Record it as unavailable; do not repair it by guessing.

### 1.2 Evidence and result vocabulary

- `PASS`: the stated criterion was executed and satisfied on the recorded exact HEAD.
- `FAIL`: the stated criterion was executed and not satisfied on the recorded exact HEAD.
- `NOT YET MEASURED`: no qualifying execution evidence exists. This is not PASS, FAIL, or an implicit waiver.
- `HISTORICAL_ONLY`: evidence describes an earlier state and is not evidence of the current HEAD. Every such value must include an `as-of` date/time and its historical subject.
- `NOT_APPLICABLE`: a checklist item is genuinely outside the current change's applicability. The record must state the concrete reason and supporting evidence. It cannot be used to bypass a required gate.

Every evidence record should identify the check, executor, repository, exact HEAD, execution time, result, and evidence location. Where a check did not run, use `NOT YET MEASURED`; do not invent a run identifier, SHA, PR number, or result.

## 2. Validation checklist

For every item below, record the requested fields. Unless the evidence proves otherwise, its current result is `NOT YET MEASURED`. The default level is `BLOCKING`; an item may be classified otherwise only as specified in its row.

| ID | Validation object | Acceptance criterion | Level | Executor | Consequence of failure |
|---|---|---|---|---|---|
| `TR1C-VP-01` | Changed-path scope | Compare the complete base-to-HEAD changed-path list with the explicitly permitted directories for this task. Every changed, added, renamed, deleted, or generated file must be accounted for. No out-of-scope path is allowed without an explicit recorded authorization. | `BLOCKING` | Local operator; CI or reviewer independently verifies the diff | Stop progression. Remove or separately authorize out-of-scope changes, then rerun path validation on the resulting HEAD. |
| `TR1C-VP-02` | English/Chinese parity | Extract all stable validation identifiers from both language sections and compare the two sets for exact equality. Every identifier must occur in the corresponding clause in both sections. Keyword counts, approximate counts, or visual similarity are not substitutes for set equality. | `BLOCKING` | Local operator; independent reviewer checks the comparison result | Stop progression. Restore one-to-one clause and identifier correspondence, then rerun parity validation. |
| `TR1C-VP-03` | Pure Markdown | Parse or inspect the complete file and confirm it contains Markdown only. No HTML elements, HTML layout components, embedded UI components, or disguised HTML fragments are permitted. Fenced code examples are allowed only when they are literal Markdown content and do not introduce HTML components. | `BLOCKING` | Local operator; CI markdown/content check | Stop progression. Remove prohibited markup and rerun the check. |
| `TR1C-VP-04` | Fabricated identifiers and SHA values | Search for commit-like 40-character hexadecimal strings and parse each against the intended repository. Every asserted commit SHA must resolve to the stated repository and intended historical or current commit. Unresolvable, malformed, guessed, or context-free identifiers must be removed or explicitly marked unavailable rather than asserted as fact. Do not invent run IDs or PR numbers. | `BLOCKING` | Local operator; independent reviewer verifies any asserted identifiers | Stop progression. Correct or remove unsupported identifiers and rerun the scan. |
| `TR1C-VP-05` | Historical-value classification | Every value describing an earlier branch, run, check, count, decision, or repository state must be explicitly marked `HISTORICAL_ONLY` and carry an `as-of` date/time. The record must identify what the historical value describes and must not imply it describes the current HEAD. | `BLOCKING` | Local operator; independent reviewer checks temporal claims | Stop progression. Add the historical classification and `as-of` information, or remove the unsupported historical claim. |
| `TR1C-VP-06` | Unmeasured values | Any metric, benchmark, execution result, latency, test count, pass rate, or operational behavior that has not actually been measured must be marked `NOT YET MEASURED`. A proposed test, expected outcome, published claim, estimate, or historical result must not be represented as a current measurement. | `BLOCKING` | Local operator; independent reviewer checks measurement claims | Stop progression. Correct the status or supply qualifying evidence for the exact HEAD. |
| `TR1C-VP-07` | Six required checks and `Session Evidence` | On the exact submitted HEAD, record all six required check contexts as reported by the repository's applicable required-check configuration. For each, preserve the exact check name, status/conclusion, tested HEAD, and evidence reference. The aggregate conclusion must account for all six: no missing, pending, skipped, cancelled, or failed check may be represented as a complete pass. Attach `Session Evidence` for the independent review and verify that it names the same repository and exact 40-character HEAD. | `BLOCKING` | CI executes the checks; operator captures results; independent reviewer verifies `Session Evidence` | Stop progression if any required check is absent, incomplete, unsuccessful, or bound to another HEAD, or if independent-review evidence does not identify the same exact HEAD. |
| `TR1C-VP-08` | Exact-head binding of local evidence | Every local command result used as evidence must be bound to the full HEAD present when that command ran. Retain the command, exit code, execution time, and output. A later checkout or changed HEAD invalidates the result for the new HEAD. | `BLOCKING` | Local operator | Stop progression. Re-run the affected local checks at the current exact HEAD and replace stale evidence. |
| `TR1C-VP-09` | Exact-head binding of CI evidence | CI evidence must identify the repository, workflow, check, run reference, exact tested HEAD, and final conclusion. A successful run on a base commit, an earlier PR head, or a different branch head does not establish success for the submitted HEAD. | `BLOCKING` | CI system; operator verifies the result | Stop progression. Run or await the required checks for the exact submitted HEAD; do not reuse results from another HEAD. |
| `TR1C-VP-10` | Independent-review evidence | A separate review session must inspect the actual submitted content and diff, not only this plan or the author's summary. `Session Evidence` must record the repository, exact 40-character HEAD, review scope, reviewer/session reference, findings, and an explicit conclusion. A session reference without proof of the reviewed HEAD is insufficient. | `BLOCKING` | Independent reviewer; operator records the evidence reference without altering the review conclusion | Stop progression if review is absent, not independent, incomplete, or bound to a different HEAD. Resolve blocking findings and obtain a new exact-head review. |
| `TR1C-VP-11` | C Owner acceptance | The designated C Owner or explicitly delegated C acceptance authority must record an explicit decision against the exact submitted HEAD, including the accepted scope and any conditions. Silence, a green CI badge, a reviewer recommendation, or a draft decision is not acceptance. This check concerns C-owned deliverables only. | `BLOCKING` | Designated C Owner or delegated C acceptance authority | Do not mark the C package accepted or complete. Obtain an explicit decision or record the remaining acceptance as pending. |
| `TR1C-VP-12` | PR mergeability | Read the live PR state for the exact submitted HEAD. Record whether the PR is open, whether it is a draft, the current base and head, mergeability/conflict state, and required-check/review status. Do not infer mergeability from local Git status or a prior PR snapshot. | `BLOCKING` | Operator reads the repository's PR state; repository platform supplies mergeability data | Do not describe the PR as mergeable or ready to merge. Resolve conflicts, draft state, missing checks, or other reported blockers and revalidate the new exact HEAD. |
| `TR1C-VP-13` | Failure classification and disposition | Every failed or incomplete checklist item must have its actual result, evidence, disposition, and accountable follow-up Owner recorded. `BLOCKING` failure prevents progression. `ADVISORY` failure must be recorded with a named disposition Owner and an explicit resolution or acceptance note. `NOT_APPLICABLE` must state why the item does not apply and cite the evidence supporting that determination; it cannot waive a required check or layer. | `BLOCKING` | Operator records; the relevant check Owner adjudicates; independent reviewer verifies completeness | Stop progression for any unresolved `BLOCKING` failure. An `ADVISORY` failure without a disposition Owner is incomplete. Reject unsupported `NOT_APPLICABLE` classifications. |
| `TR1C-VP-14` | C-side authority boundary | Confirm that this validation plan checks C-owned integration artifacts, evidence binding, and C acceptance only. It must not define or imply I's audit-authority acceptance criteria or G's release/Applied acceptance criteria. Where I or G evidence is referenced, identify it as an externally owned dependency and require the relevant Owner's own decision. | `BLOCKING` | C Owner; independent reviewer checks boundary wording | Stop progression if the plan assigns I or G authority to C, or invents acceptance criteria on their behalf. Correct the boundary and obtain the relevant Owner decision through that Owner's process. |

## 3. Six-check and Session Evidence record

The six required check names must be copied exactly from the applicable repository configuration and CI results. This plan intentionally does not invent check names, run identifiers, or current results.

For each of the six checks, retain:

- Exact configured check name and workflow/source.
- Repository identity and full 40-character tested HEAD.
- Run reference or other immutable evidence location.
- Final status and conclusion as reported by the platform.
- Completion time and any skipped, cancelled, or missing state.

The aggregate CI conclusion is `PASS` only when all six required checks have completed successfully on the same exact submitted HEAD. A missing result is not a pass. A successful result on another HEAD is historical evidence only.

`Session Evidence` must independently identify the same repository and exact HEAD reviewed. It must include the reviewer's scope, findings, and explicit conclusion. CI evidence and `Session Evidence` are separate records: neither can stand in for the other.

## 4. Failure handling and progression gate

1. A `BLOCKING` failure means **do not progress** to the next delivery stage. Correct the defect, produce a new exact-head evidence record, and rerun every affected check. If HEAD changes, apply the exact-head principle to all affected layers.
2. An `ADVISORY` failure must remain visible in the evidence record. Name the disposition Owner, explain the risk, and record the resolution or explicit disposition. An advisory result must not be silently converted to PASS.
3. A `NOT_APPLICABLE` result must include a concrete reason and supporting evidence. It is a statement about applicability, not a way to skip a required layer, required check, or unresolved blocker.
4. `NOT YET MEASURED` remains unverified. It cannot be reported as PASS, and it cannot satisfy a blocking criterion.
5. A new commit, changed base, changed required-check configuration, or changed review scope requires reassessment. Do not carry forward a conclusion whose evidence no longer describes the submitted state.

The C-side progression record must show the result of each layer separately: `LOCAL_OPERATOR_CHECK`, `CI_EXACT_HEAD`, `INDEPENDENT_REVIEW`, and `OWNER_ACCEPTANCE`. The overall state is not complete while any required layer is absent or any blocking item remains unresolved.

## 5. Scope and non-claims

This plan validates the integrity, consistency, evidence, and C-side acceptance of the Agent Integration research deliverable. It is not a production security certification, a benchmark report, a provider approval, a storage selection, or proof of end-to-end Brain behavior.

C does not define I's audit authority, identity, authorization, trust, or audit acceptance criteria. C does not define G's release decision, Applied predicate, or release acceptance criteria. Any such conclusion must come from the corresponding authority and must be referenced as an external dependency, not inferred from C-side validation.

---

## 完整中文版本

# Agent 集成验证计划

**文档角色：** TECH-REALITY-001-C 的 C 侧验证计划。本文定义验证证据和 Gate，不声称验证已经执行或通过。

**执行状态：** 除非有结果绑定到精确的 40 字符提交 Head，否则本计划中的所有检查均为 **NOT YET MEASURED**。计划、检查清单，或在其他 Head 上成功的运行，都不是当前 Head 的验证结果。

## 1. 验证分层

四个层级是累积关系，彼此不可替代。每一层回答不同的问题。

| 层级 | 执行者 | 必需证据 | 能否替代前一层？ |
|---|---|---|---|
| `LOCAL_OPERATOR_CHECK` | 在预定提交的工作副本中操作的执行者 | 精确本地 HEAD、命令行、退出码、工具版本，以及机器可读或留存的输出 | 不能。这是第一层，不能证明 CI、独立审查或 Owner 验收。 |
| `CI_EXACT_HEAD` | 仓库 CI 系统执行，由执行者或审查者读取结果 | 仓库、工作流、检查名称、运行 URL 或不可变运行引用、精确测试 HEAD、结论和完成状态 | 不能。本地通过不能替代 CI 通过；CI 通过不能替代独立审查。 |
| `INDEPENDENT_REVIEW` | 在独立会话中工作的审查者，而不是作者简单重读自己的工作 | `Session Evidence`，标明被审查仓库和精确 40 字符 HEAD、审查范围、发现项和明确结论 | 不能。CI 通过不能替代独立审查；独立审查不能替代 Owner 验收。 |
| `OWNER_ACCEPTANCE` | 指定的 C Owner 或明确授权的 C 验收权威 | 已记录的验收决定、验收权威、精确仓库和 HEAD、接受范围及未决条件 | 不能。这是 C 侧最终验收层，不能从任何前置层推断得出。 |

**不可替代规则：** 本地检查通过不代表 CI 通过。CI 通过不代表独立审查通过。独立审查通过不代表 Owner 已验收。四个层级在任何方向上都不能互相替代。某一层缺失就仍然是缺失；不得从另一层的结果推断该层已经完成。

### 1.1 精确 Head 原则

每一项验证结论只对相关检查实际运行时所在的精确 40 字符提交 HEAD 成立。必须记录完整 SHA，不得只记录缩写前缀、分支名称、PR 标题或会移动的引用。SHA 必须恰好包含 40 个十六进制字符，并且能够解析到预期仓库中的目标提交。

如果 HEAD 因任何原因发生变化，包括 rebase、merge、amend、cherry-pick、生成文件更新或新增提交，则此前所有结论对新 HEAD 均已过期。必须针对新 HEAD 重跑受影响的检查，并重新建立新提交状态所需的全部四层证据。不得复制、继承或将旧 HEAD 的结果表述为新 HEAD 的结果。

无法解析到精确 HEAD 的结果不属于精确 Head 结果。应记录为不可用，不得猜测补全。

### 1.2 证据与结果词汇

- `PASS`：已执行所述判据，并在记录的精确 HEAD 上满足要求。
- `FAIL`：已执行所述判据，但在记录的精确 HEAD 上未满足要求。
- `NOT YET MEASURED`：不存在符合要求的执行证据。这既不是 PASS，也不是 FAIL，更不代表隐式豁免。
- `HISTORICAL_ONLY`：证据描述较早的状态，不是当前 HEAD 的证据。每个此类值都必须包含 `as-of` 日期/时间及其历史对象。
- `NOT_APPLICABLE`：检查项确实不适用于当前变更。记录必须说明具体原因和支持证据。不得用它绕过必需 Gate。

每条证据记录都应标明检查项、执行者、仓库、精确 HEAD、执行时间、结果和证据位置。检查未运行时，使用 `NOT YET MEASURED`；不得编造运行标识、SHA、PR 编号或结果。

## 2. 验证清单

对以下每一项记录所要求的字段。除非证据证明情况不同，否则当前结果均为 `NOT YET MEASURED`。默认级别为 `BLOCKING`；只有表格明确规定时才可归为其他级别。

| ID | 验证对象 | 验收判据 | 级别 | 执行者 | 失败后果 |
|---|---|---|---|---|---|
| `TR1C-VP-01` | 变更路径范围 | 对比完整的 base-to-HEAD 变更路径列表与本任务明确允许的目录。每个变更、新增、重命名、删除或生成文件都必须有归属说明。未经明确记录授权，不允许出现范围外路径。 | `BLOCKING` | 本地执行者；CI 或审查者独立核验 diff | 停止推进。移除或单独授权范围外变更，然后在最终 HEAD 上重新运行路径验证。 |
| `TR1C-VP-02` | 中英双语对等 | 提取两个语言章节中的全部稳定验证编号，并对比两个集合是否完全相等。每个编号都必须在两个语言章节的对应条款中出现。关键词数量、近似计数或视觉相似不能替代集合相等。 | `BLOCKING` | 本地执行者；独立审查者核验对比结果 | 停止推进。恢复条款和编号的一一对应，然后重新运行双语对等验证。 |
| `TR1C-VP-03` | 纯 Markdown | 解析或检查完整文件，确认内容仅为 Markdown。不得包含 HTML 元素、HTML 布局组件、嵌入式 UI 组件或伪装的 HTML 片段。围栏代码示例仅在作为字面 Markdown 内容且不引入 HTML 组件时允许。 | `BLOCKING` | 本地执行者；CI Markdown/内容检查 | 停止推进。删除禁止的标记并重新运行检查。 |
| `TR1C-VP-04` | 编造标识和 SHA 值 | 搜索类似提交标识的 40 位十六进制字符串，并逐一针对预期仓库解析。每个被断言的提交 SHA 都必须解析到所述仓库及预期历史或当前提交。无法解析、格式错误、猜测得出或缺乏上下文的标识必须删除，或明确标为不可用，不得作为事实断言。不得编造运行 ID 或 PR 编号。 | `BLOCKING` | 本地执行者；独立审查者核验所有断言的标识 | 停止推进。修正或删除无证据支持的标识，并重新运行扫描。 |
| `TR1C-VP-05` | 历史值分类 | 每个描述早期分支、运行、检查、计数、决定或仓库状态的值，都必须明确标记为 `HISTORICAL_ONLY`，并附带 `as-of` 日期/时间。记录必须说明该历史值描述的对象，不得暗示其描述当前 HEAD。 | `BLOCKING` | 本地执行者；独立审查者检查时间性声明 | 停止推进。补充历史分类和 `as-of` 信息，或删除缺乏支持的历史声明。 |
| `TR1C-VP-06` | 未实测值 | 任何尚未实际测量的指标、基准、执行结果、延迟、测试数量、通过率或运行行为，都必须标记为 `NOT YET MEASURED`。拟议测试、预期结果、公开声明、估算或历史结果不得表述为当前实测值。 | `BLOCKING` | 本地执行者；独立审查者检查测量声明 | 停止推进。修正状态，或提供绑定到精确 HEAD 的合格证据。 |
| `TR1C-VP-07` | 六项必需检查和 `Session Evidence` | 在精确提交 HEAD 上，记录适用仓库必需检查配置所报告的全部六项检查上下文。对每项保留精确检查名称、状态/结论、测试 HEAD 和证据引用。汇总结论必须覆盖全部六项：不得将缺失、待定、跳过、取消或失败的检查表述为完整通过。附上独立审查的 `Session Evidence`，并核实其中仓库和精确 40 字符 HEAD 与提交目标相同。 | `BLOCKING` | CI 执行检查；执行者收集结果；独立审查者核验 `Session Evidence` | 任何必需检查缺失、未完成、未成功、绑定到其他 HEAD，或独立审查证据未标明同一精确 HEAD 时，停止推进。 |
| `TR1C-VP-08` | 本地证据的精确 Head 绑定 | 每条用作证据的本地命令结果都必须绑定到命令运行时的完整 HEAD。保留命令、退出码、执行时间和输出。之后切换工作副本或 HEAD 变化时，该结果对新 HEAD 失效。 | `BLOCKING` | 本地执行者 | 停止推进。在当前精确 HEAD 上重跑受影响的本地检查，并替换过期证据。 |
| `TR1C-VP-09` | CI 证据的精确 Head 绑定 | CI 证据必须标明仓库、工作流、检查、运行引用、精确测试 HEAD 和最终结论。对 base commit、较早 PR head 或不同分支 head 的成功运行，不能证明提交 HEAD 已通过。 | `BLOCKING` | CI 系统；执行者核验结果 | 停止推进。针对精确提交 HEAD 运行或等待必需检查；不得复用其他 HEAD 的结果。 |
| `TR1C-VP-10` | 独立审查证据 | 独立审查会话必须检查实际提交内容和 diff，而不只是本计划或作者摘要。`Session Evidence` 必须记录仓库、精确 40 字符 HEAD、审查范围、审查者/会话引用、发现项和明确结论。仅有会话引用但不能证明被审查 HEAD 的证据不足。 | `BLOCKING` | 独立审查者；执行者记录证据引用，但不得修改审查结论 | 如果审查缺失、不独立、不完整或绑定到不同 HEAD，则停止推进。解决阻塞发现项，并针对精确 HEAD 重新审查。 |
| `TR1C-VP-11` | C Owner 验收 | 指定的 C Owner 或明确授权的 C 验收权威必须针对精确提交 HEAD 记录明确决定，包括接受范围和任何条件。沉默、绿色 CI 标记、审查者建议或草案决定都不构成验收。本项仅涉及 C 自有交付物。 | `BLOCKING` | 指定的 C Owner 或授权的 C 验收权威 | 不得将 C 包标记为已验收或完成。取得明确决定，或记录验收仍待处理。 |
| `TR1C-VP-12` | PR 可合并性 | 读取精确提交 HEAD 对应的实时 PR 状态。记录 PR 是否打开、是否为草稿、当前 base 和 head、可合并/冲突状态，以及必需检查/审查状态。不得根据本地 Git 状态或旧 PR 快照推断可合并性。 | `BLOCKING` | 执行者读取仓库 PR 状态；仓库平台提供可合并性数据 | 不得将 PR 描述为可合并或可进入合并阶段。解决冲突、草稿状态、缺失检查或其他报告的阻塞项，并对新的精确 HEAD 重新验证。 |
| `TR1C-VP-13` | 失败分类与处置 | 每个失败或未完成的检查项都必须记录实际结果、证据、处置和负责后续工作的 Owner。`BLOCKING` 失败阻止推进。`ADVISORY` 失败必须记录并指定处置 Owner，同时记录解决方案或明确处置说明。`NOT_APPLICABLE` 必须说明不适用的原因，并引用支持该判断的证据；不得用它豁免必需检查或层级。 | `BLOCKING` | 执行者记录；相关检查 Owner 裁定；独立审查者核验完整性 | 任何未解决的 `BLOCKING` 失败都必须停止推进。没有处置 Owner 的 `ADVISORY` 失败属于记录不完整。拒绝缺乏依据的 `NOT_APPLICABLE` 分类。 |
| `TR1C-VP-14` | C 侧权威边界 | 确认本验证计划只检查 C 自有的集成工件、证据绑定和 C 侧验收。不得定义或暗示 I 的审计权威验收标准，也不得定义或暗示 G 的发布/Applied 验收标准。引用 I 或 G 的证据时，必须标明其为外部 Owner 所有的依赖，并要求相关 Owner 自行作出决定。 | `BLOCKING` | C Owner；独立审查者检查边界措辞 | 如果计划将 I 或 G 的权威赋予 C，或代替其定义验收标准，则停止推进。修正边界，并通过相应 Owner 自己的流程取得决定。 |

## 3. 六项检查与 Session Evidence 记录

六项必需检查的名称必须从适用仓库配置和 CI 结果中原样复制。本计划有意不编造检查名称、运行标识或当前结果。

对六项检查中的每一项，保留：

- 配置中精确的检查名称及工作流/来源。
- 仓库身份和完整 40 字符测试 HEAD。
- 运行引用或其他不可变证据位置。
- 平台报告的最终状态和结论。
- 完成时间，以及任何跳过、取消或缺失状态。

只有六项必需检查全部在同一个精确提交 HEAD 上成功完成时，汇总 CI 结论才是 `PASS`。结果缺失不等于通过。其他 HEAD 上的成功结果仅属于历史证据。

`Session Evidence` 必须独立标明相同仓库和被审查的精确 HEAD。它必须包含审查者的范围、发现项和明确结论。CI 证据与 `Session Evidence` 是独立记录：两者均不能代替对方。

## 4. 失败处置与推进 Gate

1. `BLOCKING` 失败意味着**不得推进**到下一交付阶段。修复缺陷，针对新的精确 Head 生成证据记录，并重跑所有受影响的检查。如果 HEAD 发生变化，则对所有受影响层级应用精确 Head 原则。
2. `ADVISORY` 失败必须在证据记录中保持可见。指定处置 Owner，解释风险，并记录解决方案或明确处置。不得将 advisory 结果悄然转换为 PASS。
3. `NOT_APPLICABLE` 结果必须包含具体原因和支持证据。它是关于适用性的说明，不是跳过必需层级、必需检查或未解决阻塞项的方式。
4. `NOT YET MEASURED` 仍属于未经验证。不得报告为 PASS，也不能满足阻塞判据。
5. 新提交、base 变化、必需检查配置变化或审查范围变化都要求重新评估。不得沿用其证据已不再描述当前提交状态的结论。

C 侧推进记录必须分别显示每一层的结果：`LOCAL_OPERATOR_CHECK`、`CI_EXACT_HEAD`、`INDEPENDENT_REVIEW` 和 `OWNER_ACCEPTANCE`。只要任何必需层级缺失，或任何阻塞项仍未解决，整体状态就不能标记为完成。

## 5. 范围与非声明

本计划验证 Agent Integration 研究交付物的完整性、一致性、证据和 C 侧验收。它不是生产安全认证、基准测试报告、Provider 批准、存储选型，也不是 Brain 端到端行为的证明。

C 不定义 I 的审计权威、身份、授权、信任或审计验收标准。C 不定义 G 的发布决定、Applied 判据或发布验收标准。任何此类结论都必须来自相应权威，并作为外部依赖引用，不得从 C 侧验证中推断。
