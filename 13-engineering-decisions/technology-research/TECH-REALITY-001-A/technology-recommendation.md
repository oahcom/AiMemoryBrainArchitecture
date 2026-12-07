
# Technology Recommendation / 技术路线建议

- Task: `TECH-REALITY-001-A`
- Repository baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Normative reference: `13-engineering-decisions/architecture-freeze-v3-contract.md`
- Status: **CONDITIONAL TECHNICAL RECOMMENDATION — NOT A PRODUCTION STACK APPROVAL**
- Language: English and Chinese

## 1. Decision boundary / 决策边界

This document recommends investigation and implementation routes within the approved V3 architecture.

It does not approve a production database, external workflow engine, broker, vector database, deployment topology or third-party security service.

V3 is the binding architecture reference. A recommendation must not replace or weaken its approved constraints.

The most important distinction is:

- Architecture decisions establish what the implementation must satisfy.
- Technology decisions select mechanisms that satisfy those constraints.
- Implementation evidence establishes whether the mechanisms actually work.
- Production approval requires the applicable Owner, operational and acceptance evidence.

本文件建议的是 V3 已批准架构范围内的研究和实现路线。

本文件不批准生产数据库、外部 Workflow Engine、Broker、向量数据库、部署拓扑或第三方安全服务。

V3 是具有约束力的架构依据。技术建议不得替换或削弱其已批准约束。

最重要的区别是：

- 架构决策规定实现必须满足什么。
- 技术决策选择满足这些约束的机制。
- 实现证据证明这些机制是否真正有效。
- 生产批准需要适用的 Owner、运维和验收证据。

## 2. Phase 1 binding technology boundary / Phase 1 强制技术边界

### 2.1 Storage

Phase 1 uses one physical SQLite file named `brain.sqlite`.

Canonical data, D Fence, accepted events, `compile_outbox` and admission ledger share that physical file.

All writes use one `SqliteUnitOfWork` coordination mechanism and a single coordinated write transaction. Independent write transactions must not be presented as participating in the same atomic operation.

SQLite WAL is appropriate only within its actual physical and concurrency limits. It must not be represented as cross-file atomicity, distributed transaction capability or a multi-host consensus mechanism.

The approved physical layout does not prove that the implementation has passed concurrency, rollback, crash recovery, backup or production readiness tests.

Phase 1 使用一个物理 SQLite 文件 `brain.sqlite`。

Canonical Data、D Fence、Accepted Events、`compile_outbox` 和 Admission Ledger 共用该物理文件。

所有写入使用一个 `SqliteUnitOfWork` 协调机制和一个统一协调的写事务。不得将独立写事务描述为参与同一个原子操作。

SQLite WAL 只能在其真实物理和并发限制内使用。不得将其描述为跨文件原子性、分布式事务能力或多主机共识机制。

已批准的物理布局不代表实现已经通过并发、回滚、崩溃恢复、备份或生产就绪测试。

### 2.2 Forget and physical guarantees

Use the V3 T1/T2 model:

- T1: online atomic suppression and invalidation.
- T2: asynchronous physical cleanup.

T1 must not wait for T2.

Plaintext SQLite has a maximum physical guarantee claim of L3. L4 requires validated encryption and key destruction.

The exact T1/T2 numeric SLA values remain uncalibrated. Backup and snapshot cleanup must not be described as complete unless their actual scope and evidence support that statement.

使用 V3 T1/T2 模型：

- T1：在线原子抑制和失效。
- T2：异步物理清理。

T1 不得等待 T2。

明文 SQLite 的最高物理保证声明为 L3。L4 需要经过验证的加密和密钥销毁。

T1/T2 具体数值 SLA 尚未校准。除非真实范围和证据支持，否则不得声称备份和快照已经完成清理。

### 2.3 Cache and context

`CachePolicy::Balanced` is the approved default.

Do not invent or hard-code production cache thresholds, `ThinkingWindow.k`, projection thresholds, provider thresholds or statistical bounds as validated values. These remain subject to the approved calibration process.

`CachePolicy::Balanced` 是批准的默认策略。

不得将生产缓存阈值、`ThinkingWindow.k`、Projection Thresholds、Provider Thresholds 或统计边界编造成已验证数值。这些参数仍须按照批准的校准流程处理。

### 2.4 Time and protocol

Phase 1 uses minimal time semantics. Complete `valid-time` / `system-time` bitemporal queries remain Phase 2.

Phase 1 BMCP is read-only. BMCP write operations and multi-Agent Principal Registry remain Phase 2.

Phase 1 使用最小时间语义。完整 `valid-time` / `system-time` 双时态查询保留至 Phase 2。

Phase 1 BMCP 只读。BMCP 写操作和多 Agent Principal Registry 保留至 Phase 2。

## 3. Recommended implementation route / 建议实现路线

The following is an engineering sequence, not a declaration that the work has been completed.

### Stage 1 — Prove the canonical transaction path

- Implement and exercise the single `brain.sqlite` layout.
- Ensure all correctness-critical writes use the shared `SqliteUnitOfWork`.
- Verify that nested or independent write transactions cannot silently bypass coordination.
- Exercise rollback, process crash and recovery behavior.
- Verify canonical and D Fence authority ownership.

**Exit evidence:** reproducible tests showing the actual transaction boundary and authoritative recovery behavior.

第一阶段：证明 Canonical Transaction 路径。

- 实现并验证单一 `brain.sqlite` 布局。
- 确保所有正确性关键写入使用共享 `SqliteUnitOfWork`。
- 验证嵌套或独立写事务不能静默绕过协调机制。
- 实测回滚、进程崩溃和恢复行为。
- 验证 Canonical 与 D Fence 权威归属。

**退出证据：** 可复现测试证明真实事务边界和权威恢复行为。

### Stage 2 — Prove authority, evidence and Forget

- Verify D Fence issuance and storage projection ordering.
- Verify private evidence construction and cross-evidence binding.
- Verify `VerifiedReadAuthority` rejection of invalid, stale or mismatched evidence.
- Verify T1 suppression independently of T2 physical cleanup.
- Verify backup, snapshot and restore handling against Forget and revocation state.

**Exit evidence:** negative tests, race tests, recovery tests and explicit physical guarantee classification.

第二阶段：证明 Authority、Evidence 和 Forget。

- 验证 D Fence 签发与 Storage 投影顺序。
- 验证 Evidence 私有构造和跨 Evidence 绑定。
- 验证 `VerifiedReadAuthority` 拒绝无效、过期或不匹配的 Evidence。
- 验证 T1 抑制独立于 T2 物理清理。
- 验证 Backup、Snapshot 和 Restore 对 Forget 及 Revocation 状态的处理。

**退出证据：** 负向测试、竞争测试、恢复测试及明确的物理保证等级分类。

### Stage 3 — Establish retrieval baseline

Begin with structured SQL and the retrieval mechanisms permitted by the implementation profile.

FTS5 may be evaluated as a local lexical mechanism. Tantivy and other search systems are candidates only where measured requirements justify them.

Vector retrieval is a derived projection, not a canonical authority or access-control boundary.

Add a vector engine only after a labeled dataset demonstrates a measurable benefit and the Forget, authorization and rebuild behavior are specified.

**Exit evidence:** a reproducible evaluation dataset, relevance measurements, authorization tests and stale-index/Forget tests.

第三阶段：建立检索基线。

首先采用结构化 SQL 及实现配置允许的检索机制。

可以评估 FTS5 作为本地词法检索机制。只有实测需求证明有必要时，才考虑 Tantivy 或其他搜索系统。

向量检索属于派生投影，不是 Canonical Authority 或访问控制边界。

只有在标注数据集证明存在可测量收益，并且 Forget、授权和重建行为已经明确后，才引入向量引擎。

**退出证据：** 可复现评估数据集、相关性测量、授权测试和过期索引/Forget 测试。

### Stage 4 — Prove protocol and security integration

- Verify Phase 1 read-only BMCP behavior.
- Verify authenticated caller identity and authorization boundaries.
- Verify final-request Applied evidence and the exact consumer contracts.
- Preserve I-owned identity, revocation and key lifecycle responsibilities.
- Do not interpret schema or candidate CI success as production security approval.

**Exit evidence:** exact-version conformance, negative tests, replay/revocation tests and independent review.

第四阶段：证明协议和安全集成。

- 验证 Phase 1 只读 BMCP 行为。
- 验证调用方认证身份和授权边界。
- 验证最终请求 Applied Evidence 及精确消费者契约。
- 保留 I 对身份、撤销和密钥生命周期的责任。
- 不得将 Schema 或候选 CI 成功解释为生产安全批准。

**退出证据：** 精确版本一致性、负向测试、Replay/Revocation 测试和独立审查。

### Stage 5 — Calibrate and qualify operations

- Calibrate OD-02 T1/T2 SLA values.
- Calibrate OD-03 runtime and cache parameters.
- Establish actual workload profiles from Owner-approved inputs.
- Test backup, restore, upgrades and operational recovery.
- Record actual resource consumption and retrieval performance.
- Obtain independent assessment of the evidence.

**Exit evidence:** approved calibration results, reproducible benchmarks, operational procedures and acceptance records.

第五阶段：校准并验证运维资格。

- 校准 OD-02 T1/T2 SLA 数值。
- 校准 OD-03 运行时和缓存参数。
- 根据 Owner 批准的输入建立真实工作负载档位。
- 测试备份、恢复、升级和运维恢复。
- 记录真实资源消耗和检索性能。
- 对证据取得独立评估。

**退出证据：** 批准的校准结果、可复现 Benchmark、运维流程和验收记录。

## 4. Conditional component guidance / 条件性组件建议

| Component area | Current recommendation | Condition |
|---|---|---|
| Rust runtime | Preserve the existing Rust architecture direction | Runtime library selection remains subject to actual dependency and implementation review |
| SQLite | Required Phase 1 physical substrate under V3 | Must prove single-UoW implementation and recovery |
| PostgreSQL | Not a Phase 1 replacement option in this research | Any departure requires explicit architecture re-approval |
| FTS5 | Reasonable local lexical candidate | Verify query behavior, ranking and Forget invalidation |
| Tantivy | Conditional lexical candidate | Require evidence of a material need |
| pgvector / Qdrant / LanceDB | Conditional derived-index candidates | Select no more than justified by measured retrieval results |
| Moka | Optional bounded in-process cache mechanism | Preserve authoritative re-check and invalidation |
| Redis | Not a default dependency | Require measured cross-process cache need |
| SQL outbox / work table | Preferred first investigation for durable handoff | Verify idempotency, leases, recovery and canonical transaction boundaries |
| Temporal / Restate | Conditional workflow candidates | Must not become canonical or Forget authority |
| NATS / Kafka / Redpanda | Conditional messaging candidates | Require independent consumer, replay or scaling evidence |
| Cedar / OpenFGA / SpiceDB / OPA | Candidate policy mechanisms | I owns security decision; host identity and revocation remain mandatory |
| OpenTelemetry | Optional observability integration | Redact protected content and preserve audit separation |
| Kubernetes | Not a default Phase 1 requirement | Require demonstrated multi-node operational need |

| 组件领域 | 当前建议 | 条件 |
|---|---|---|
| Rust Runtime | 保留现有 Rust 架构方向 | Runtime Library 仍须接受实际依赖和实现审查 |
| SQLite | V3 要求的 Phase 1 物理基础 | 必须证明单一 UoW 实现和恢复行为 |
| PostgreSQL | 本研究不允许作为 Phase 1 替代选项 | 任何偏离都需要明确架构重新批准 |
| FTS5 | 合理的本地词法候选 | 验证查询、排序和 Forget 失效 |
| Tantivy | 条件性词法候选 | 需要证明存在实质需求 |
| pgvector / Qdrant / LanceDB | 条件性派生索引候选 | 根据实测检索结果选择，避免无必要重复 |
| Moka | 可选的有界进程内缓存机制 | 保留权威复查和失效机制 |
| Redis | 不作为默认依赖 | 必须证明跨进程缓存需求 |
| SQL Outbox / Work Table | 持久化交接的优先研究方向 | 验证幂等、Lease、恢复和 Canonical Transaction 边界 |
| Temporal / Restate | 条件性 Workflow 候选 | 不得成为 Canonical 或 Forget 权威 |
| NATS / Kafka / Redpanda | 条件性消息候选 | 需要独立 Consumer、Replay 或扩展证据 |
| Cedar / OpenFGA / SpiceDB / OPA | 候选策略机制 | I 拥有安全决策权；Host Identity 和 Revocation 仍为必要条件 |
| OpenTelemetry | 可选可观测性集成 | 必须脱敏受保护内容并保持审计分离 |
| Kubernetes | 不是 Phase 1 默认要求 | 必须证明存在多节点运维需求 |

## 5. Workload and topology qualification / 工作负载与拓扑资格

The historical Profile S/M/L model remains a research classification, not an approved capacity plan.

No profile may be used to infer production QPS, P95, concurrency, retention, storage size, RPO, RTO or availability targets without explicit inputs.

The V3 Phase 1 single-file SQLite and single-UoW requirements apply regardless of whether a historical workload profile is called small, medium or large.

A workload that exceeds the approved Phase 1 physical envelope is an architecture escalation trigger, not permission to silently substitute PostgreSQL, multiple databases or distributed services.

Any future physical topology change must address:

- Canonical transaction authority.
- D Fence and Forget linearization.
- Evidence verification.
- Cross-process and cross-service failure.
- Backup and restore.
- Migration and compatibility.
- Explicit Owner approval.

历史 Profile S/M/L 模型仍然只是研究分类，不是已批准的容量计划。

没有明确输入，不得根据档位推导生产 QPS、P95、并发、保留期、存储容量、RPO、RTO 或可用性目标。

无论历史工作负载被称为小、中还是大，V3 Phase 1 单文件 SQLite 和单一 UoW 要求都适用。

超出已批准 Phase 1 物理边界的工作负载，是架构升级裁决的触发条件，不是静默替换 PostgreSQL、多数据库或分布式服务的授权。

未来任何物理拓扑变更都必须处理：

- Canonical Transaction Authority。
- D Fence 和 Forget 线性化。
- Evidence 验证。
- 跨进程和跨服务失效。
- Backup 和 Restore。
- Migration 和兼容性。
- 明确 Owner 批准。

## 6. Explicit non-claims / 明确不作出的声明

This recommendation does not claim:

1. That a production database or deployment topology has been approved beyond the V3 Phase 1 constraint.
2. That SQLite implementation has passed all required transaction and recovery tests.
3. That PostgreSQL prepared-XID engine evidence proves Brain end-to-end conformance.
4. That a vector database or external workflow engine is required.
5. That any workload profile has been measured or approved.
6. That Forget L4 has been implemented.
7. That all BMCP, Applied, security or recovery gates have passed.
8. That the research has independently approved its own conclusions.

本建议不声称：

1. V3 Phase 1 约束之外的生产数据库或部署拓扑已经批准。
2. SQLite 实现已经通过所有必要事务和恢复测试。
3. PostgreSQL Prepared-XID 引擎证据证明了 Brain 端到端符合性。
4. 必须采用向量数据库或外部 Workflow Engine。
5. 任何工作负载档位已经测量或批准。
6. Forget L4 已经实现。
7. 所有 BMCP、Applied、安全或恢复门禁已经通过。
8. 本研究已经独立批准自己的结论。

## 7. Final recommendation / 最终建议

Use the V3 Phase 1 single-file SQLite architecture as the mandatory implementation target.

Prioritize proof of the single `SqliteUnitOfWork`, D Fence authority, Evidence verification, T1/T2 Forget and recovery behavior before adding independent infrastructure.

Keep search, vector retrieval, workflow engines, brokers, distributed caches and multi-node deployment conditional on reproducible evidence.

Do not turn historical technology candidates into architecture decisions. Do not turn an approved architecture into a claim of completed implementation.

**Overall research verdict: NOT YET PROVEN.**

将 V3 Phase 1 单文件 SQLite 架构作为必须兑现的实现目标。

在引入独立基础设施之前，优先证明单一 `SqliteUnitOfWork`、D Fence 权威、Evidence 验证、T1/T2 Forget 和恢复行为。

搜索、向量检索、Workflow Engine、Broker、分布式缓存和多节点部署必须以可复现证据为条件。

不得将历史技术候选升级为架构决策，也不得将架构批准误写为实现完成。

**总体研究结论：NOT YET PROVEN（尚未证明）。**

