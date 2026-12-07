# Agent Integration Conflict Register

Evidence layer: EVIDENCE; unresolved records remain OPEN.
Purpose: Record cross-owner conflicts without deciding another Owner's contract.

V3 reference:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. Status rules

- `OPEN`: no attributable Owner decision resolves the matter.
- `RESOLVED_BY_OWNER`: requires a directly relevant Owner decision reference.
- `DEFERRED`: requires an explicit Owner deferral.
- `NOT_A_CONFLICT`: apparent conflict concerns distinct semantic dimensions; independent decisions remain open where applicable.

C MUST NOT infer Owner approval from proposals, tests, branches, PRs, traces or author statements. This register authorizes no write, lifecycle transition, trust elevation or production deployment.

## 2. Conflict records

### CF-01 — Provider authenticity versus factual status

- Claims: H may establish Provider origin/integrity; B owns domain meaning and epistemic classification. C treats output as candidate data.
- Status: `NOT_A_CONFLICT`.
- Adjudicating Owners: B for factual meaning; H for origin/evidence scope.
- Required evidence: H authenticity contract, B-approved Claim semantics and tests preventing automatic promotion.
- Failure: authenticated hallucination becomes canonical fact.
- Boundary: origin evidence does not prove truth.

### CF-02 — Authorization Evidence

- Claims: I owns authorization decisions and evidence; C/Agent may construct requests and carry references only.
- Status: `OPEN`.
- Adjudicating Owner: I.
- Required evidence: I-approved producer/schema, issuer and decision identity, subject/action/resource/scope, policy/currentness/revocation rules and negative tests.
- Failure: forged or stale authorization enables a protected action.
- Boundary: C may carry opaque I-issued references; MUST NOT issue, synthesize or upgrade evidence.

### CF-03 — Tool side effects and audit ownership

- Claims: C records invocation/Attempt observations; I owns authorization/audit; Tool Runtime owns execution facts; D owns Brain-operation state.
- Status: `OPEN`.
- Adjudicating Owners: I; accountable Tool Runtime Owner; D for Brain effects.
- Required evidence: event ownership map, ToolInvocation/Attempt binding, idempotency and side-effect contract, audit rules, timeout/duplicate/late-result tests.
- Failure: duplicate external effect or unsupported local success claim.
- Boundary: C records `UNKNOWN`/`IN_DOUBT`; it cannot replace Tool execution or I audit evidence.

### CF-04 — Forget and Agent caching

- Claims: D owns Forget/fences; C and Storage may cache only under compatible invalidation/revalidation rules.
- Status: `OPEN`.
- Adjudicating Owners: D, Storage, I within I policy scope.
- Required evidence: D Forget/fence semantics, Storage cache invalidation/recovery contract, I global/physical-erasure policy and stale/late-data tests.
- Failure: stale cached content is reused after Forget, or logical suppression is misreported as physical erasure.
- Boundary: cache reuse across an uncertain Forget boundary is unsafe.

### CF-05 — Trace versus audit evidence

- Claims: C/Observability uses traces for correlation; I owns audit admissibility, integrity, access, retention and export policy.
- Status: `OPEN`.
- Adjudicating Owners: I; C/Observability for instrumentation only.
- Required evidence: I audit requirements, trace/log schema and redaction/sampling rules, trace-to-audit mapping and loss tests.
- Failure: ephemeral trace is presented as immutable authorization/audit proof.
- Boundary: TraceId/SpanId cannot replace RequestId, OperationId, idempotency or Principal identity.

### CF-06 — Phase 1 read-only versus Phase 2 writes

- Claims: Phase 1 BMCP is read-only; C may prepare future interfaces but preparation is not write admission.
- Status: `OPEN`.
- Adjudicating Owners: B/H jointly for BMCP; I for authorization; D for lifecycle/commit admission.
- Required evidence: explicit Phase 1 read-only contract, separate Phase 2 admission, I authorization, D lifecycle rules and negative Phase 1 tests.
- Failure: read connectivity is mistaken for write permission.
- Boundary: C cannot decide write eligibility.

## 3. Status summary

| ID | Status | Adjudicating Owner |
|---|---|---|
| CF-01 | NOT_A_CONFLICT | B; H within origin evidence |
| CF-02 | OPEN | I |
| CF-03 | OPEN | I; Tool Runtime Owner; D for Brain effects |
| CF-04 | OPEN | D; Storage; I within policy scope |
| CF-05 | OPEN | I; C/Observability within instrumentation |
| CF-06 | OPEN | B/H; I and D within their respective authority |

No `RESOLVED_BY_OWNER` or `DEFERRED` decision is recorded in this version. OPEN dependencies require fail-closed handling; do not choose a default claim.

## 4. Evidence and non-claims

Owner decisions require exact repository paths and decision identifiers. Stale or superseded decisions reopen affected records. Draft PRs, candidate schemas, local tests and CI results do not establish cross-owner approval, production deployment or runtime execution.

If a source or runtime observation has not been inspected, use `NOT VERIFIED` or `NOT YET MEASURED`.

This register cannot prove authorization, audit admissibility, Forget completion, Tool execution, Canonical Commit or production readiness.

## 完整中文版本

## Agent 集成冲突登记

证据层：EVIDENCE；未决记录保持 OPEN。
目的：登记跨 Owner 冲突，不替其他 Owner 作出契约决定。

V3 参考：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. 状态规则

- `OPEN`：没有可归属的 Owner 决定解决该事项。
- `RESOLVED_BY_OWNER`：必须引用直接相关的 Owner 决定。
- `DEFERRED`：必须有明确的 Owner 延期决定。
- `NOT_A_CONFLICT`：表面冲突涉及不同语义维度；适用的独立决定仍可保持开放。

C MUST NOT 根据提案、测试、分支、PR、Trace 或作者声明推断 Owner 已批准。本登记不授权写入、生命周期转换、信任提升或生产部署。

## 2. 冲突记录

### CF-01 — Provider 真实性与事实状态

- 主张：H 可以证明 Provider 来源/完整性；B 负责领域含义和认识论分类。C 将输出视为候选数据。
- 状态：`NOT_A_CONFLICT`。
- 裁决 Owner：B 负责事实含义；H 负责来源证据范围。
- 所需证据：H 真实性契约、B 批准的 Claim 语义及防止自动提升的测试。
- 失败模式：经过认证的幻觉被提升为规范事实。
- 边界：来源证据不证明内容为真。

### CF-02 — Authorization Evidence

- 主张：I 拥有授权决定和证据；C/Agent 只能构造请求和携带引用。
- 状态：`OPEN`。
- 裁决 Owner：I。
- 所需证据：I 批准的生产者/Schema、签发者和决定身份、主体/操作/资源/Scope、策略/时效/撤销规则及负向测试。
- 失败模式：伪造或过期授权允许受保护操作。
- 边界：C 可以携带不透明的 I 签发引用；MUST NOT 签发、合成或升级证据。

### CF-03 — Tool 副作用和审计归属

- 主张：C 记录调用/Attempt 观察；I 拥有授权/审计；Tool Runtime 拥有执行事实；D 拥有 Brain 操作状态。
- 状态：`OPEN`。
- 裁决 Owner：I；负责的 Tool Runtime Owner；Brain 副作用由 D 负责。
- 所需证据：事件归属图、ToolInvocation/Attempt 绑定、幂等和副作用契约、审计规则、超时/重复/迟到结果测试。
- 失败模式：外部副作用重复，或无依据的本地成功声明。
- 边界：C 记录 `UNKNOWN`/`IN_DOUBT`；不能替代 Tool 执行或 I 审计证据。

### CF-04 — Forget 和 Agent 缓存

- 主张：D 拥有 Forget/Fence；C 和 Storage 只能在兼容失效/重新验证规则下缓存。
- 状态：`OPEN`。
- 裁决 Owner：D、Storage，以及 I 权限范围内的 I。
- 所需证据：D Forget/Fence 语义、Storage 缓存失效/恢复契约、I 全局/物理擦除策略及迟到数据测试。
- 失败模式：Forget 后复用陈旧缓存，或将逻辑抑制误报为物理擦除。
- 边界：Forget 状态不确定时不得安全地复用缓存。

### CF-05 — Trace 与审计证据

- 主张：C/Observability 使用 Trace 关联；I 拥有审计可采信性、完整性、访问、保留和导出策略。
- 状态：`OPEN`。
- 裁决 Owner：I；C/Observability 仅负责 Instrumentation。
- 所需证据：I 审计要求、Trace/日志 Schema 和脱敏/采样规则、Trace-to-Audit 映射及丢失测试。
- 失败模式：临时 Trace 被当作不可变授权/审计证明。
- 边界：TraceId/SpanId 不能替代 RequestId、OperationId、幂等键或 Principal 身份。

### CF-06 — Phase 1 只读与 Phase 2 写入

- 主张：Phase 1 BMCP 只读；C 可以准备未来接口，但准备不等于写入准入。
- 状态：`OPEN`。
- 裁决 Owner：B/H 联合负责 BMCP；I 负责授权；D 负责生命周期/Commit 准入。
- 所需证据：明确的 Phase 1 只读契约、独立 Phase 2 准入、I 授权、D 生命周期规则和 Phase 1 负向测试。
- 失败模式：将只读连接误认为写入许可。
- 边界：C 无权决定写入资格。

## 3. 状态摘要

| ID | 状态 | 裁决 Owner |
|---|---|---|
| CF-01 | NOT_A_CONFLICT | B；H 负责来源证据 |
| CF-02 | OPEN | I |
| CF-03 | OPEN | I；Tool Runtime Owner；Brain 副作用由 D 负责 |
| CF-04 | OPEN | D；Storage；I 在策略范围内负责 |
| CF-05 | OPEN | I；C/Observability 仅负责 Instrumentation |
| CF-06 | OPEN | B/H；I 和 D 各自负责其权威范围 |

本版本没有 `RESOLVED_BY_OWNER` 或 `DEFERRED` 决定。依赖 OPEN 项必须 Fail Closed，不得自行选择默认主张。

## 4. 证据与非声明

Owner 决定必须引用精确仓库路径和决策标识。过期或被替代的决定会使相关记录重新开放。Draft PR、候选 Schema、本地测试和 CI 结果不能证明跨 Owner 批准、生产部署或 Runtime 执行。

未检查的来源或 Runtime 观察使用 `NOT VERIFIED` 或 `NOT YET MEASURED`。

本文不能证明授权、审计可采信性、Forget 完成、Tool 执行、Canonical Commit 或生产就绪。

## Removed clauses

| 原条款 | 删除理由 |
|---|---|
| CF-01 证据清单展开 | 合并为裁决所需证据摘要 |
| CF-02 证据清单展开 | 合并为裁决所需证据摘要 |
| CF-03 证据清单展开 | 合并为裁决所需证据摘要 |
| CF-04 证据清单展开 | 合并为裁决所需证据摘要 |
| CF-05 证据清单展开 | 合并为裁决所需证据摘要 |
| CF-06 证据清单展开 | 合并为裁决所需证据摘要 |
