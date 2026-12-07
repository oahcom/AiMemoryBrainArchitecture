# Agent Integration Technology Assessment

Evidence layer: EVIDENCE.
Technology decisions are C-side research dispositions, not production or cross-owner approvals.

V3 reference:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. Scope and evidence grades

This assessment covers C integration patterns, Agent frameworks, Provider adapters and supporting technology only.

Grades:
- `ADOPT`: bounded practice within C authority.
- `TRIAL`: reversible experiment; not production approval.
- `HOLD`: evidence or authority prerequisite missing.
- `REJECT`: unsuitable for the stated C-side use only.

Evidence:
- `OFFICIAL_DOC_VERIFIED`: cited official documentation supports the stated limited capability.
- `REPOSITORY_OBSERVED`: repository contains the stated candidate or contract; this does not prove implementation or approval.
- `NOT_VERIFIED`: evidence is missing, incomplete, stale or insufficient.

`NOT_VERIFIED` cannot support `ADOPT`. Unmeasured behavior remains `NOT YET MEASURED`.

## 2. Assessment register

| ID | Option | Grade | Evidence status | Decision Owner / boundary | Limitation |
|---|---|---|---|---|---|
| TA-01 | Modular C integration layer | TRIAL | REPOSITORY_OBSERVED | C for integration; A for topology | Exact implementation, benchmark and production deployment NOT YET MEASURED |
| TA-02 | Direct Provider SDK calls from each Agent | HOLD | REPOSITORY_OBSERVED | C for shared integration boundary; H for Provider facts | No comparative cross-Agent evidence; NOT YET MEASURED |
| TA-03 | Central Agent/Provider Gateway | HOLD | REPOSITORY_OBSERVED | A for topology; C for integration | Client count, throughput, availability and failure-domain analysis NOT YET MEASURED |
| TA-04 | Distributed Agent/Provider/Tool services | HOLD | REPOSITORY_OBSERVED | A for deployment topology; C supplies requirements | No workload/isolation evidence justifying service separation; NOT YET MEASURED |
| TA-05 | Provider-specific adapters and capability registry | TRIAL | REPOSITORY_OBSERVED | C for adapter design; H/Provider Owner for Provider behavior | Provider cancellation, retry, idempotency and failover NOT YET MEASURED |
| TA-06 | Sole universal normalized Provider interface | REJECT | REPOSITORY_OBSERVED | C for integration abstraction; H for Provider semantics | Rejects erasure of native differences, not common types preserving them |
| TA-07 | Hermes, LangGraph, PydanticAI, OpenAI Agents SDK, AutoGen | HOLD | NOT_VERIFIED | C for runtime integration; A for architecture | Exact package/version/license and comparative conformance incomplete |
| TA-08 | Rust/Tokio C runtime stack | HOLD | REPOSITORY_OBSERVED | A for language/topology direction; C for C-runtime proposal | C prototype, SDK compatibility and workload benchmark NOT YET MEASURED |
| TA-09 | Explicit Attempt state machine and Provider-specific retry | ADOPT | REPOSITORY_OBSERVED | C for orchestration; H/Provider/I/D/Storage retain their own retry authority | Runtime and end-to-end recovery conformance NOT YET MEASURED |
| TA-10 | Streaming, serialization and telemetry support | TRIAL | OFFICIAL_DOC_VERIFIED; REPOSITORY_OBSERVED | C for integration; I for privacy/audit; H for Provider wire semantics | SDK versions, stream recovery, cancellation, redaction and production privacy NOT YET MEASURED |

## 3. Grade summary

| Grade | Count | Scope |
|---|---:|---|
| ADOPT | 1 | C-side Attempt identity, bounded retry and reconciliation |
| TRIAL | 3 | Modular layer; Provider-specific adapters/capabilities; streaming/serialization/telemetry |
| HOLD | 5 | Direct Provider calls, central Gateway, distributed services, framework selection, Rust/Tokio selection |
| REJECT | 1 | Sole normalized interface that erases Provider-native semantics |

These grades do not approve another Owner's technology. ADOPT does not approve Provider idempotency, H protocol, I authorization, D lifecycle, B/Storage persistence or G Applied. TRIAL is not production authorization.

## 4. Explicitly unselected by C

- Provider vendors, models, accounts and production routing: H/relevant system Owners.
- Domain schemas, canonical Memory and storage engine: B/Storage.
- Authentication, Principal registry, cryptographic keys, delegation and authorization: I.
- Forget, lifecycle, revocation fences and physical erasure: D/relevant Storage authority.
- ContextVersion, Applied predicate, evidence and delivery: G.
- System deployment topology: A.

## 5. Non-claims

No Provider, framework, database, protocol version, production security profile or deployment topology is approved.

No comparative performance benchmark, production failure test or end-to-end result is claimed. A passing local test or documentation page does not prove production readiness, licensing suitability, security approval or cross-owner acceptance.

## 完整中文版本

## Agent 集成技术评估

证据层：EVIDENCE。
技术决定是 C 侧研究处置，不是生产或跨 Owner 批准。

V3 参考：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. 范围和证据等级

本文仅评估 C 集成模式、Agent Framework、Provider Adapter 和辅助技术。

等级：
- `ADOPT`：C 权威范围内的有限实践。
- `TRIAL`：可逆实验，不是生产批准。
- `HOLD`：缺少证据或权威前置条件。
- `REJECT`：仅表示不适合声明的 C 侧用途。

证据：
- `OFFICIAL_DOC_VERIFIED`：引用的官方文档支持所述有限能力。
- `REPOSITORY_OBSERVED`：仓库包含所述候选或契约，不证明实现或批准。
- `NOT_VERIFIED`：证据缺失、不完整、过期或不足。

`NOT_VERIFIED` 不能支持 `ADOPT`。未测量行为仍为 `NOT YET MEASURED`。

## 2. 评估清单

| ID | 选项 | 等级 | 证据状态 | 决策 Owner/边界 | 限制 |
|---|---|---|---|---|---|
| TA-01 | 模块化 C 集成层 | TRIAL | REPOSITORY_OBSERVED | C 负责集成；A 负责拓扑 | 精确实现、基准和生产部署 NOT YET MEASURED |
| TA-02 | 每个 Agent 直接调用 Provider SDK | HOLD | REPOSITORY_OBSERVED | C 负责共享集成边界；H 负责 Provider 事实 | 缺少跨 Agent 比较证据；NOT YET MEASURED |
| TA-03 | 中央 Agent/Provider Gateway | HOLD | REPOSITORY_OBSERVED | A 负责拓扑；C 负责集成 | 客户端数量、吞吐、可用性和故障域分析 NOT YET MEASURED |
| TA-04 | 分布式 Agent/Provider/Tool 服务 | HOLD | REPOSITORY_OBSERVED | A 负责部署拓扑；C 提供要求 | 缺少支持服务拆分的负载/隔离证据；NOT YET MEASURED |
| TA-05 | Provider 专属 Adapter 和能力 Registry | TRIAL | REPOSITORY_OBSERVED | C 负责 Adapter 设计；H/Provider Owner 负责 Provider 行为 | Provider 取消、重试、幂等和故障转移 NOT YET MEASURED |
| TA-06 | 唯一通用标准化 Provider 接口 | REJECT | REPOSITORY_OBSERVED | C 负责集成抽象；H 负责 Provider 语义 | 拒绝抹去原生差异，不拒绝保留差异的通用类型 |
| TA-07 | Hermes、LangGraph、PydanticAI、OpenAI Agents SDK、AutoGen | HOLD | NOT_VERIFIED | C 负责 Runtime 集成；A 负责架构 | 精确包版本/许可证和比较符合性不完整 |
| TA-08 | Rust/Tokio C Runtime 技术栈 | HOLD | REPOSITORY_OBSERVED | A 负责语言/拓扑方向；C 负责 C Runtime 提案 | C 原型、SDK 兼容性和负载基准 NOT YET MEASURED |
| TA-09 | 显式 Attempt 状态机和 Provider 专属重试 | ADOPT | REPOSITORY_OBSERVED | C 负责编排；H/Provider/I/D/Storage 保留各自重试权威 | Runtime 和端到端恢复符合性 NOT YET MEASURED |
| TA-10 | Streaming、Serialization 和 Telemetry 支持 | TRIAL | OFFICIAL_DOC_VERIFIED；REPOSITORY_OBSERVED | C 负责集成；I 负责隐私/审计；H 负责 Provider Wire 语义 | SDK 版本、Stream 恢复、取消、脱敏和生产隐私 NOT YET MEASURED |

## 3. 等级摘要

| 等级 | 数量 | 范围 |
|---|---:|---|
| ADOPT | 1 | C 侧 Attempt 身份、有限重试和对账 |
| TRIAL | 3 | 模块化层；Provider 专属 Adapter/能力；Streaming/Serialization/Telemetry |
| HOLD | 5 | 直接 Provider 调用、中央 Gateway、分布式服务、Framework 选择、Rust/Tokio 选择 |
| REJECT | 1 | 抹去 Provider 原生语义的唯一标准化接口 |

这些等级不批准其他 Owner 的技术。ADOPT 不批准 Provider 幂等、H 协议、I 授权、D 生命周期、B/Storage 持久化或 G Applied。TRIAL 不授权生产部署。

## 4. C 不选择的事项

- Provider 厂商、模型、账户和生产路由：H/相关系统 Owner。
- 领域 Schema、规范 Memory 和存储引擎：B/Storage。
- 认证、Principal Registry、密码密钥、委派和授权：I。
- Forget、生命周期、撤权 Fence 和物理擦除：D/相关 Storage 权威。
- ContextVersion、Applied Predicate、证据和 Delivery：G。
- 系统部署拓扑：A。

## 5. 非声明

本文未批准任何 Provider、Framework、数据库、协议版本、生产安全配置或部署拓扑。

本文不声称已完成比较性性能基准、生产故障测试或端到端结果。本地测试通过或存在文档页面不能证明生产就绪、许可证适用性、安全批准或跨 Owner 接受。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §2 评估维度逐项展开 | 已由每项评估结果体现 |
| TA-01–10 逐项成熟度/依赖/锁定分析 | 合并至等级、证据、Owner 和限制 |
| §4 重复等级解释 | 合并至等级摘要 |
