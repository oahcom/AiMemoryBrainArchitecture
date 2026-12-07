# Agent Integration Decision Record

Evidence layer: EVIDENCE; decisions remain proposals unless attributable Owner approval exists.
This register is not an architecture constitution, implementation specification or approval record.

V3 reference:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. Decision rules

Statuses: `PROPOSED`, `ACCEPTED`, `DEFERRED`.

`ACCEPTED` requires an attributable decision by the named Owner. A proposal, historical `DECIDED` label, test, schema, PR or assistant statement is not approval. Unmeasured results remain `NOT YET MEASURED`.

## 2. Decision register

### DR-01 — Agent Runtime outside Brain domain
- Record: `TR1C-DR-001`
- Decision: Agent Runtime is an execution client, not canonical Memory, Brain domain or Context authority.
- Status: `PROPOSED`.
- Decision Owner: A for architecture; C for integration boundary; domain Owners retain their authority.
- Basis/effect: Existing responsibility split. A/C and relevant domain Owners must confirm placement and no authority transfer.

### DR-02 — Generated output remains candidate data
- Record: `TR1C-DR-002`
- Decision: Generation or Provider response MUST NOT promote content to verified truth, Verified Claim or Canonical Memory.
- Status: `PROPOSED`.
- Decision Owner: B for meaning/epistemic classification; C for integration handling; H for inference authenticity/protocol evidence.
- Basis/effect: V3 separates generation, receipt, validation and canonical operations. B/C confirmation and H evidence semantics remain required.

### DR-03 — Preserve Provider Handoff outcomes
- Record: `TR1C-DR-003`
- Decision: Retain `HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN` and `IN_DOUBT`; do not collapse ambiguous outcomes.
- Status: `PROPOSED`.
- Decision Owner: C for integration outcome; H for protocol/ACK; I for trust/authorization; A for system integration acceptance.
- Basis/effect: Historical C model only. Exact cross-owner mapping and acceptance remain required. Timeout or lost ACK does not prove non-invocation.

### DR-04 — Explicit Provider capabilities and adapters
- Record: `TR1C-DR-004`
- Decision: Candidate shape is a narrow normalized C port, Provider-specific adapters and explicit capability declarations.
- Status: `PROPOSED`.
- Decision Owner: C for integration design; A for architecture acceptance; Provider Owners for Provider-specific facts.
- Basis/effect: Capability registry and native extensions are candidates. Prototype and conformance evidence are required.

### DR-05 — Modular integration before distributed services
- Record: `TR1C-DR-005`
- Decision: Modular logical integration in local-first deployment is a candidate; optional isolated inference process may be evaluated. No distributed topology is approved.
- Status: `DEFERRED`.
- Decision Owner: A for topology/deployment; C supplies integration requirements.
- Basis/effect: A must decide after transaction, operational, isolation and implementation evidence review.

### DR-06 — Trace context for correlation, not audit authority
- Record: `TR1C-DR-006`
- Decision: W3C trace context may correlate observations; it MUST NOT be authorization evidence, immutable audit proof or Canonical Operation proof.
- Status: `PROPOSED`.
- Decision Owner: C for telemetry; I for audit, authorization and privacy governance.
- Basis/effect: I approval of privacy, redaction, sampling, retention and audit boundaries is required.

### DR-07 — Preserve actor and identity distinctions
- Record: `TR1C-DR-007`
- Decision: Agent, Model, Provider, Tool, Session and Principal are distinct. Agent labels/payload IDs MUST NOT establish authenticated Principal or delegation.
- Status: `PROPOSED`.
- Decision Owner: B for typed domain meaning; I for identity/delegation/authorization; C for integration preservation.
- Basis/effect: B typed references and I identity rules must be confirmed and preserved.

### DR-08 — No substitute for V3 or Owner approval
- Record: `TR1C-DR-008`
- Decision: This register cannot amend, supersede or independently reinterpret V3 or another Owner's contract.
- Status: `PROPOSED`.
- Decision Owner: affected Owner for substance; A for architecture reconciliation; C maintains this register.
- Basis/effect: Canonical changes require the applicable Owner-controlled decision/version process.

## 3. OPEN matters

1. C/H Provider Outcome and wire-envelope/ACK/authenticity mapping — H and C.
2. C/I trust registration, cryptographic profile and authorization evidence — I.
3. Agent, Principal, Session and Scope typed references/cardinalities — B and I.
4. Tool permissions, delegation, tenant isolation and privacy — I.
5. Lifecycle and Forget enforcement — D.
6. Durable Canonical Commit and visibility — B/Storage.
7. Applied predicate and authoritative evidence — G.
8. Deployment topology and system integration boundary — A.
9. Provider API/SDK version and license pins — H/relevant Provider Owner.
10. Runtime repository and accountable engineering ownership — A/C as applicable.

These remain OPEN until the relevant Owner records an attributable decision. Proposals and tests do not close them.

## 4. Non-claims

V3 remains authoritative. C may define integration requirements and preserve evidence; it cannot take over H authenticity, B meaning, I authorization, D lifecycle/Forget, Storage Commit/visibility or G Applied.

A decision entry is not approval evidence. This file cannot prove Owner acceptance, implementation, production readiness or runtime behavior.

## 完整中文版本

## Agent 集成决策记录

证据层：EVIDENCE；除非存在可归属的 Owner 批准，决策仍为提案。
本登记不是架构宪章、实现规范或批准记录。

V3 参考：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. 决策规则

状态：`PROPOSED`、`ACCEPTED`、`DEFERRED`。

`ACCEPTED` 必须有指定 Owner 可归属的决定。提案、历史 `DECIDED` 标签、测试、Schema、PR 或助手声明均不是批准。未测量结果仍为 `NOT YET MEASURED`。

## 2. 决策登记

### DR-01 — Agent Runtime 位于 Brain 领域之外
- 记录：`TR1C-DR-001`
- 决定：Agent Runtime 是执行客户端，不是规范 Memory、Brain 领域或 Context 权威。
- 状态：`PROPOSED`。
- 决策 Owner：A 负责架构；C 负责集成边界；领域 Owner 保留各自权威。
- 依据/生效条件：现有职责划分。A/C 和相关领域 Owner 必须确认部署位置及不转移权威。

### DR-02 — 生成输出仍为候选数据
- 记录：`TR1C-DR-002`
- 决定：生成或 Provider 响应 MUST NOT 将内容提升为已验证事实、Verified Claim 或 Canonical Memory。
- 状态：`PROPOSED`。
- 决策 Owner：B 负责含义/认识论分类；C 负责集成处理；H 负责推理真实性/协议证据。
- 依据/生效条件：V3 区分生成、接收、验证和规范操作。仍需 B/C 确认及 H 证据语义。

### DR-03 — 保留 Provider Handoff 结果
- 记录：`TR1C-DR-003`
- 决定：保留 `HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN` 和 `IN_DOUBT`，不得合并歧义结果。
- 状态：`PROPOSED`。
- 决策 Owner：C 负责集成结果；H 负责协议/ACK；I 负责信任/授权；A 负责系统集成接受。
- 依据/生效条件：仅为历史 C 模型。仍需精确跨 Owner 映射和接受。Timeout 或丢失 ACK 不证明未调用。

### DR-04 — 明确 Provider 能力和 Adapter
- 记录：`TR1C-DR-004`
- 决定：候选形态为窄化的 C 标准接口、Provider 专属 Adapter 和显式能力声明。
- 状态：`PROPOSED`。
- 决策 Owner：C 负责集成设计；A 负责架构接受；Provider Owner 负责 Provider 专属事实。
- 依据/生效条件：能力 Registry 和原生扩展仍是候选。需要原型和符合性证据。

### DR-05 — 分布式服务之前保持模块化
- 记录：`TR1C-DR-005`
- 决定：本地优先部署中的模块化逻辑集成是候选；可单独评估隔离推理进程。未批准分布式拓扑。
- 状态：`DEFERRED`。
- 决策 Owner：A 负责拓扑/部署；C 提供集成要求。
- 依据/生效条件：A 必须审查事务、运维、隔离和实现证据后作出决定。

### DR-06 — Trace 用于关联，不拥有审计权威
- 记录：`TR1C-DR-006`
- 决定：W3C Trace Context 可以关联观察；MUST NOT 作为授权证据、不可变审计证明或 Canonical Operation 证明。
- 状态：`PROPOSED`。
- 决策 Owner：C 负责遥测；I 负责审计、授权和隐私治理。
- 依据/生效条件：需要 I 批准隐私、脱敏、采样、保留和审计边界。

### DR-07 — 保留执行主体和身份区分
- 记录：`TR1C-DR-007`
- 决定：Agent、Model、Provider、Tool、Session 和 Principal 各不相同。Agent 标签/载荷 ID MUST NOT 建立已认证 Principal 或委派权限。
- 状态：`PROPOSED`。
- 决策 Owner：B 负责类型化领域含义；I 负责身份/委派/授权；C 负责集成侧保留。
- 依据/生效条件：必须确认 B 类型化引用和 I 身份规则并予以保留。

### DR-08 — 不替代 V3 或 Owner 批准
- 记录：`TR1C-DR-008`
- 决定：本登记不能修改、取代或独立解释 V3 或其他 Owner 契约。
- 状态：`PROPOSED`。
- 决策 Owner：受影响事项由相关 Owner 负责；A 负责架构协调；C 维护登记。
- 依据/生效条件：规范变更必须通过适用 Owner 控制的决策/版本流程。

## 3. OPEN 事项

1. C/H Provider Outcome、Wire Envelope、ACK 和真实性映射 — H、C。
2. C/I 信任登记、密码配置和授权证据 — I。
3. Agent、Principal、Session 和 Scope 类型引用/基数 — B、I。
4. Tool 权限、委派、租户隔离和隐私 — I。
5. 生命周期和 Forget 强制执行 — D。
6. 持久 Canonical Commit 和可见性 — B/Storage。
7. Applied Predicate 和权威证据 — G。
8. 部署拓扑和系统集成边界 — A。
9. Provider API/SDK 版本和许可证固定 — H/相关 Provider Owner。
10. Runtime 仓库和可问责工程 Owner — 适用的 A/C。

这些事项在相关 Owner 记录可归属决定之前保持 OPEN。提案和测试不能关闭它们。

## 4. 非声明

V3 仍然具有权威。C 可以定义集成要求并保留证据；不能接管 H 真实性、B 含义、I 授权、D 生命周期/Forget、Storage Commit/可见性或 G Applied。

决策条目不是批准证据。本文不能证明 Owner 接受、实现完成、生产就绪或 Runtime 行为。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §1 决策字段逐项解释 | 合并至状态规则 |
| DR-01–08 历史依据展开 | 保留决策及 Owner，删除重复历史叙述 |
| §4 五步冲突处置 | V3 引用和 Owner 控制规则已覆盖 |
