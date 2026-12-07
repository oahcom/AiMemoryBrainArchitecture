# Agent Integration Boundary

Evidence layer: C-side integration boundary proposal.
Status: EVIDENCE; implementation conformance remains NOT YET MEASURED.

## 1. Purpose and authority

C defines the integration boundary among Agent execution, Models, Providers, Tools and Brain operations. It owns integration observations and correlation, not downstream domain or execution authority.

The V3 contract is controlling:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

C is an interface boundary, not an implementation or deployment boundary. Agent, Model, Provider, Tool, Process, Session, Request, Attempt, Operation and Principal remain distinct.

## 2. Owner authority

| Concern | Decision Owner | C may do | C cannot prove |
|---|---|---|---|
| Architecture and topology | A | Supply integration constraints | Approved topology |
| Domain meaning and typed references | B | Carry candidate data and references | Domain truth |
| Provider execution and inference authenticity | H | Correlate handoff and returned evidence | Inference completion or authenticity |
| Identity, delegation and authorization | I | Carry I-issued evidence references | Principal authority or authorization |
| Lifecycle and Forget | D | Invoke governed operations | Forget completion or fence clearance |
| Canonical Commit and durability | B / Storage | Submit through authorized Brain path | Durable Commit or visibility |
| ContextVersion and Applied | G | Supply final-request evidence | G Applied |
| Derived memory | E | Submit eligible candidates | Derived-memory production |
| Retrieval and activation | F | Request governed retrieval | Retrieval authority or freshness |
| Tool side effects | Tool Runtime Owner; I for authorization | Coordinate and correlate observations | Authorization or authoritative execution |
| BMCP schema and wire contract | H | Consume accepted contracts | H schema acceptance |

A dependency never transfers the dependency Owner's authority to C.

## 3. Mandatory semantic distinctions

1. `HANDOFF_ACCEPTED` ≠ `Inference Completed`.
2. `Inference Completed` ≠ `Output Received`.
3. `Output Received` ≠ `Validated`.
4. `Validated` ≠ `Brain Commit`.
5. `Brain Commit` ≠ `G Applied`.
6. `Verified Read` ≠ `Content Trusted`.
7. `Tool Success` ≠ `Provider Outcome`.
8. `Tool Success` ≠ `Brain Commit`.
9. HTTP success ≠ domain acceptance or canonical Commit.
10. Trace, Correlation, Request, Attempt, Operation, Session and Principal identifiers are not interchangeable.

## 4. C integration requirements

1. State-changing Brain requests MUST use the authoritative Principal, Scope, authorization, idempotency and lifecycle boundaries.
2. Agent, Provider and Tool identifiers MUST be treated as references or claims, never credentials.
3. Canonical writes MUST use the authorized Brain path and applicable D/Storage controls.
4. C MUST preserve Request and Attempt identity and applicable idempotency scope.
5. Late and duplicate results MUST remain separate observations; conflicts require reconciliation.
6. Tool side effects MUST have separate authorization, operation identity and execution evidence. Cancellation is not rollback.
7. Final-request evidence MUST bind the actual immutable post-transformation request and actual submit boundary when required. It does not decide G Applied.
8. Stale Context or Memory references MUST NOT be reused after authoritative Forget or revocation invalidation.
9. Telemetry MUST minimize sensitive content and MUST NOT replace immutable audit, authorization, Commit or Applied evidence.
10. Unavailable authoritative results MUST remain uncertain. Unmeasured results use `NOT YET MEASURED`.

## 5. Non-claims

This document cannot prove H authenticity, I authorization, D Forget enforcement, B domain correctness, Storage durability, Tool side-effect completion or G Applied.

It does not select a framework, Provider SDK, language, process topology, repository layout or deployment model. C-local tests prove only their tested C-local scope. Cross-owner and end-to-end claims require the corresponding Owner evidence.

## 完整中文版本

## Agent 集成边界

证据层：C 侧集成边界提案。
状态：EVIDENCE；实现符合性仍为 NOT YET MEASURED。

## 1. 目的与权威

C 定义 Agent 执行、Model、Provider、Tool 与 Brain 操作之间的集成边界。C 拥有集成观察和关联职责，不拥有下游领域或执行权威。

V3 契约为控制性依据：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

C 是接口边界，不是实现或部署边界。Agent、Model、Provider、Tool、Process、Session、Request、Attempt、Operation 和 Principal 必须保持区分。

## 2. Owner 权威

| 事项 | 决策 Owner | C 可以做什么 | C 不能证明什么 |
|---|---|---|---|
| 架构和拓扑 | A | 提供集成约束 | 拓扑已获批准 |
| 领域含义和类型化引用 | B | 携带候选数据和引用 | 领域真实性 |
| Provider 执行和推理真实性 | H | 关联 Handoff 和返回证据 | 推理完成或真实性 |
| 身份、委派和授权 | I | 携带 I 签发的证据引用 | Principal 权限或授权 |
| 生命周期和 Forget | D | 调用受治理操作 | Forget 完成或 Fence 清除 |
| Canonical Commit 和持久性 | B / Storage | 通过授权 Brain 路径提交 | 持久 Commit 或可见性 |
| ContextVersion 和 Applied | G | 提供最终请求证据 | G Applied |
| 派生记忆 | E | 提交符合条件的候选项 | 派生记忆生产 |
| 检索和激活 | F | 请求受治理检索 | 检索权威或新鲜度 |
| Tool 副作用 | Tool Runtime Owner；授权由 I 决定 | 协调和关联观察 | 授权或权威执行 |
| BMCP Schema 和 Wire 契约 | H | 消费已接受契约 | H Schema 已接受 |

依赖关系不会转移被依赖 Owner 的权威。

## 3. 必须保留的语义区分

1. `HANDOFF_ACCEPTED` 不等于 `Inference Completed`。
2. `Inference Completed` 不等于 `Output Received`。
3. `Output Received` 不等于 `Validated`。
4. `Validated` 不等于 `Brain Commit`。
5. `Brain Commit` 不等于 `G Applied`。
6. `Verified Read` 不等于 `Content Trusted`。
7. `Tool Success` 不等于 `Provider Outcome`。
8. `Tool Success` 不等于 `Brain Commit`。
9. HTTP 成功不等于领域接受或规范 Commit。
10. Trace、Correlation、Request、Attempt、Operation、Session 和 Principal 标识不可互换。

## 4. C 集成要求

1. 改变状态的 Brain 请求 MUST 遵循权威 Principal、Scope、授权、幂等和生命周期边界。
2. Agent、Provider 和 Tool 标识符 MUST 被视为引用或声明，不得视为凭据。
3. Canonical Write MUST 使用授权 Brain 路径及适用的 D/Storage 控制。
4. C MUST 保留 Request、Attempt 身份及适用幂等作用域。
5. 迟到和重复结果 MUST 保留为独立观察；冲突必须对账。
6. Tool 副作用 MUST 具有独立授权、Operation 身份和执行证据。取消不等于回滚。
7. 适用时，最终请求证据 MUST 绑定实际不可变的转换后请求及真实提交边界；该证据不能决定 G Applied。
8. 权威 Forget 或撤权失效后 MUST NOT 复用过期 Context 或 Memory 引用。
9. 遥测 MUST 最小化敏感内容，MUST NOT 替代不可变审计、授权、Commit 或 Applied 证据。
10. 权威结果不可用时 MUST 保留不确定性。未测量结果使用 `NOT YET MEASURED`。

## 5. 不能证明什么

本文不能证明 H 真实性、I 授权、D Forget 强制执行、B 领域正确性、Storage 持久性、Tool 副作用完成或 G Applied。

本文不选择 Framework、Provider SDK、语言、进程拓扑、仓库布局或部署模型。C 本地测试只证明其实际测试的 C 本地范围。跨 Owner 和端到端声明必须具有对应 Owner 证据。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §2.1–2.4 | 职责展开合并至 Owner 表 |
| §4.1–4.2 | 依赖和消费者清单重复 |
| §6 | 违规案例已由权威边界及语义区分覆盖 |
| §8 | 实现和验收非声明合并至 §5 |
